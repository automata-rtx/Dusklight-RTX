"""Run in a dedicated build.py output folder. The source profile supplies only the disc path."""
import argparse
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import time

# Stage, time (degrees), eye, target, lateral excursion, pan (degrees).
ROUTES = {
    "lake": ("F_SP115,0,0,0", 180, -99300,-17970,47500, -96000,-18900,44400, 170, 32),
    "camp": ("F_SP118,1,1,0", 330, 4440,441,-2840, 4785,347,-3177, 90, -12),
    "faron": ("F_SP108,0,3,0", 180, -15750,420,1150, -15760,150,-200, 135, 32),
    "field": ("F_SP121,0,8,0", 180, 13950,1783,19343, 13950,1590,18100, 180, 36),
}


def run(label, route, disc):
    dest = Path(label) / route
    dest.mkdir(parents=True)
    stage, *view = ROUTES[route]
    config = {"backend.isoPath": disc, "backend.skipPreLaunchUI": True,
              "backend.wasPresetChosen": True, "audio.masterVolume": 0,
              "game.enableDiscordPresence": False, "game.pauseOnFocusLost": False,
              "game.enableFrameInterpolation": 2, "game.autoSave": False,
              "game.infiniteHearts": route == "camp",
              "video.lastWindowWidth": 3440, "video.lastWindowHeight": 1417,
              "video.enableFullscreen": False, "video.rememberWindowSize": True,
              "video.enableVsync": False}
    (dest / "config.json").write_text(json.dumps(config))
    hashes = {}
    for filename in ("rtx.conf", "user.conf", "d3d9.dll", "dusklight.exe"):
        with open(filename, "rb") as stream:
            hashes[filename] = hashlib.file_digest(stream, "sha256").hexdigest()
    (dest / "manifest.json").write_text(json.dumps(
        {"stage": stage, "view": view, "sha256": hashes, "logical_cpus": os.cpu_count()}, indent=2))
    env = {k:v for k,v in os.environ.items()
           if not k.upper().startswith(("RTX_", "DXVK_", "AURORA_", "DUSKLIGHT_"))}
    env["DUSK_PERF_ROUTE"] = ",".join(map(str, view))
    cmd = [str(Path("dusklight.exe").resolve()), "--backend", "d3d9", "--dvd", disc,
           "--user-dir", str(dest.resolve()), "--stage", stage, "--console"]
    log = Path("rtx-remix/logs/remix-dxvk.log")
    ready = Path("ready.flag")
    frames = Path("frames.csv")
    if frames.exists() or ready.exists() or Path("stages.csv").exists():
        raise RuntimeError("Inspect leftover frames or ready marker before running")
    if log.exists():
        raise RuntimeError("Check the benchmark folder for an interrupted or concurrent run")
    print("Starting", dest, flush=True)
    with (dest / "console.log").open("wb") as console, (dest / "gpu.csv").open("wb") as gpu:
        monitor = sp.Popen(["nvidia-smi", "--query-gpu=timestamp,utilization.gpu,power.draw,clocks.gr,memory.used",
                            "--format=csv,nounits", "-lms", "500"], stdout=gpu, stderr=sp.STDOUT,
                           creationflags=sp.CREATE_NO_WINDOW)
        samples = []
        begin = time.perf_counter()
        try:
            proc = sp.Popen(cmd, stdout=console, stderr=sp.STDOUT, env=env, creationflags=sp.CREATE_NO_WINDOW)
            try:
                while proc.poll() is None:
                    now = time.perf_counter()
                    if now - begin > 125:
                        raise TimeoutError(dest)
                    times = (ct.c_ulonglong * 4)()
                    if ct.windll.kernel32.GetProcessTimes(ct.c_void_p(int(proc._handle)),
                            *(ct.byref(times, i*8) for i in range(4))):
                        samples.append([now, time.time(), (times[2]+times[3])/1e7])
                    if not ready.exists() and log.exists():
                        if any("Feature [SuperSamplingDenoising]" in l and "Applied: Yes" in l
                               for l in log.read_text(errors="replace").splitlines()):
                            ready.touch()
                    time.sleep(.25)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()
        finally:
            monitor.terminate()
            monitor.wait()
            ready.unlink(missing_ok=True)
            for f in (log, frames, Path("stages.csv")):
                if f.exists():
                    f.replace(dest / f.name)
            (dest / "cpu.json").write_text(json.dumps(samples))
    if not (dest / frames).exists() or proc.returncode:
        raise RuntimeError(f"Check {dest} for launch or termination errors ({proc.returncode})")
    print("Completed", dest, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("config", type=Path)
    p.add_argument("label")
    p.add_argument("routes", nargs="+", choices=list(ROUTES))
    args = p.parse_args()
    if not args.label.isalnum() or not (args.folder / "benchmark.marker").exists():
        p.error("use a new alphanumeric label and an isolated benchmark folder")
    disc = str(Path(json.loads(args.config.read_text())["backend.isoPath"]).resolve(strict=True))
    os.chdir(args.folder)
    for route in args.routes:
        run(args.label, route, disc)
