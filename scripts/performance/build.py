"""Relink an isolated Windows benchmark from the Release-like MSVC/Ninja build."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
CAMERA = """
    perf_route::camera(mEye, mCenter, mFovy);
    if (auto* hero = dComIfGp_getPlayer(0)) {
        perf_route::px = hero->current.pos.x;
        perf_route::py = hero->current.pos.y;
        perf_route::pz = hero->current.pos.z;
        perf_route::room = dComIfGp_roomControl_getStayNo();
        perf_route::layer = dComIfG_play_c::getLayerNo(perf_route::room);
        perf_route::twilight = dKy_darkworld_check();
        perf_route::clockTime = g_env_light.daytime;
        std::snprintf(perf_route::stage, sizeof(perf_route::stage), "%s", dComIfGp_getStartStageName());
        ++perf_route::ticks;
    }
"""
PAD = """
        if (i == 0) {
            const double t = perf_route::seconds - perf_route::run;
            // Give the native camera two seconds to settle. Reverse every two seconds.
            const float y = t < 0 ? 0.f : (int(t / 2) % 2 ? -1.f : 1.f);
            *interface = {};
            interface->mMainStickPosY = y;
            interface->mMainStickValue = std::abs(y);
            interface->mMainStickAngle = y < 0 ? -32768 : 0;
        }
"""
SPAWN = """
                    for (int i=0; i<3; ++i) dComIfGs_onDarkClearLV(i);
                    if (dusk::StageRequested.stage == "F_SP108") dComIfGs_onEventBit(0x4510);
                    dComIfGs_setTime(perf_route::route.time);
"""
VIEW = """
  DirectX::XMStoreFloat3(&perfEye, inverseView.r[3]);
  perf_route::current.x = perfEye.x;
  perf_route::current.y = perfEye.y;
  perf_route::current.z = perfEye.z;
  perf_route::current.draws = int(s_draws.size());
  perf_route::current.water = int(surfaces.size());
"""
PRESENT = "  const HRESULT hr = s_device->PresentEx(nullptr, nullptr, nullptr, nullptr, 0);"
PATCHES = {
    "src/d/d_s_logo.cpp": [("if (dusk::SaveRequested == 0) {\n                    dComIfGs_init();", "", SPAWN, 1)],
    "src/d/d_camera.cpp": [("    f32 water_height = getWaterSurfaceHeight(&mEye);", CAMERA, "", 2)],
    "src/d/d_kankyo.cpp": [("    dComIfGs_setTime(daytime);", "    daytime = perf_route::route.time;\n", "", 1)],
    "src/m_Do/m_Do_controller_pad.cpp": [("        pad++;\n        interface++;", PAD, "", 1)],
    "lib/d3d9/device.cpp": [
        ("#include <DirectXMath.h>", "", '\n#include "record.hpp"', 1),
        ("  auto nextSurface = surfaces.begin();", "  DirectX::XMFLOAT3 perfEye;" + VIEW, "", 1),
        ("      if (draw.particle) {", "", "\n        ++perf_route::current.particles;", 1),
        (PRESENT, "  LARGE_INTEGER stamp;\n  QueryPerformanceCounter(&stamp);\n",
         "\n  perf_route::record(stamp, hr, s_params.hDeviceWindow);", 1),
    ],
}


def build(b, out, cpu=False):
    patches_by_file = {name: list(items) for name, items in PATCHES.items()}
    if cpu:
        from cpu import instrument
        instrument(patches_by_file)
    if not (out / "benchmark.marker").exists():
        out.mkdir(parents=True, exist_ok=False)
        (out / "benchmark.marker").touch()
    if not shutil.which("link"):
        raise SystemExit("Run from an x64 Native Tools prompt")
    rsp = (b / "CMakeFiles/dusklight.rsp").read_text()
    commands = []
    entries = json.loads((b / "compile_commands.json").read_text())
    for suffix, patches in patches_by_file.items():
        entry, = [e for e in entries if Path(e["file"]).as_posix().endswith("/" + suffix)
                  and "tests.dir" not in e["command"]]
        path = Path(entry["file"])
        code = path.read_text(encoding="utf8")
        for anchor, before, after, count in patches:
            if code.count(anchor) != count:
                raise ValueError(f"Check {path} for changed hook {anchor}")
            code = code.replace(anchor, before + anchor + after)
        source = out / path.name
        extra = '#define DUSK_BENCH_CPU\n#include "cpu.hpp"\n' if cpu else ''
        source.write_text(extra + '#include "route.hpp"\n' + code, encoding="utf8")
        cmd = entry["command"]
        obj = re.search(r"/Fo(\S+)", cmd)[1]
        target = f'"{source}.obj"'
        rsp = rsp.replace(obj, target) if obj in rsp else target + "\n" + rsp
        cmd = cmd.replace("/Fo" + obj, "/Fo" + target).replace(str(path), str(source))
        commands.append(cmd.replace(" -c ", f' /I"{HERE}" /I"{path.parent}" -c '))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda c: subprocess.run(c, cwd=b, check=True), commands))
    (out / "bench.rsp").write_text(rsp)
    subprocess.run(["link", "/nologo", "@" + str(out / "bench.rsp"), "/out:" + str(out / "dusklight.exe"),
                    "/implib:" + str(out / "bench.lib"), "/pdb:" + str(out / "bench.pdb"), "/machine:x64",
                    "/debug", "/incremental:no", "/subsystem:windows", "/DEF:" + str(b / "dusklight_exports.def"),
                    "/FUNCTIONPADMIN", "/OPT:NOICF", "/MANIFEST:NO"], cwd=b, check=True)
    for f in [*b.glob("*.dll"), b / "crashpad_handler.exe", b / "rtx.conf", b / "user.conf"]:
        shutil.copy2(f, out)
    for name in ("usd", "res"):
        shutil.copytree(b / name, out / name, dirs_exist_ok=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    build(args.game.resolve(), args.out.resolve(), args.cpu)
