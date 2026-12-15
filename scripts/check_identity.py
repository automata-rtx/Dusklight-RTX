"""Collect full Remix visible sets or compare them without trusting instance/draw order."""

import argparse
import json
import math
import secrets
import time
from collections import Counter, defaultdict
from pathlib import Path


def capture(args):
    import ctypes as ct
    from ctypes import wintypes as w

    if ct.sizeof(ct.c_void_p) != 8:
        raise ValueError("Full detail requires a 64-bit Python process")
    user = ct.WinDLL("user32", use_last_error=True)
    user.FindWindowExW.restype = w.HWND
    user.FindWindowExW.argtypes = (w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR)
    user.GetWindowThreadProcessId.argtypes = (w.HWND, ct.POINTER(w.DWORD))
    user.RegisterWindowMessageW.argtypes = (w.LPCWSTR,)
    user.PostMessageW.argtypes = (w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    message = user.RegisterWindowMessageW("UWM_REMIX_VISIBLE_SET_DUMP")
    if not message:
        raise ct.WinError(ct.get_last_error())
    args.output.mkdir(parents=True, exist_ok=False)
    deadline = time.monotonic() + args.timeout
    hwnd = None
    pid = w.DWORD()
    previous = -1
    for _ in range(args.count):
        request = secrets.randbits(32)
        posted = False
        while time.monotonic() < deadline:
            if not hwnd:
                hwnd = user.FindWindowExW(w.HWND(-3), None, "RemixVisibleSetDump", None)
                while hwnd:
                    user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
                    if pid.value == args.pid:
                        break
                    hwnd = user.FindWindowExW(w.HWND(-3), hwnd, "RemixVisibleSetDump", None)
            if hwnd and not posted:
                user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
                if pid.value != args.pid:
                    raise ValueError("Remix process exited")
                # Full detail, no image or in-view-only flags.
                if not user.PostMessageW(hwnd, message, (3 << 40) | request, 0):
                    raise ct.WinError(ct.get_last_error())
                posted = True
            time.sleep(0.04)
            if not posted:
                continue
            try:
                raw = args.source.read_bytes()
                data = json.loads(raw)
            except (FileNotFoundError, PermissionError, json.JSONDecodeError, UnicodeDecodeError):
                continue  # The exporter overwrites the same file in place.
            if data["requestId"] != request:
                continue
            validate(data)
            frame = data["frameId"]
            if frame <= previous:
                raise ValueError("Repeated or out-of-order frame")
            (args.output / f"snap-{frame:08d}.json").write_bytes(raw)
            previous = frame
            break
        else:
            raise ValueError("Timed out waiting for the requested ray-traced frame. Check PID, log path and exporter.")
        time.sleep(args.interval)


def validate(data):
    if data["schemaVersion"] != 1 or data["detailLevel"] != 2 or data["inViewOnly"]:
        raise ValueError("Expected full-detail, unfiltered Remix schema 1")
    if len(data["instances"]) != data["totalInstances"]:
        raise ValueError("Truncated visible set. Set rtx.visibleSetDump.maxInstances = 0 for the test.")
    if "Main" not in data["cameras"] or not data["instances"]:
        raise ValueError("Missing main scene")


def measure(folder, start, end):
    # For each probe hold the other inputs fixed. A changing component
    # cannot be part of its own matching key.
    tracks = {name: defaultdict(Counter) for name in ("mesh", "albedo")}
    ambiguous = {name: set() for name in tracks}
    meshes = set()
    textures = set()
    frames = set()
    for path in sorted(folder.glob("snap-*.json")):
        snapshot = json.loads(path.read_bytes())
        frame = snapshot["frameId"]
        if not start <= frame <= end:
            continue
        validate(snapshot)
        if frame in frames:
            raise ValueError(f"Duplicate frame {frame} in {folder}")
        frames.add(frame)
        seen = {name: set() for name in tracks}
        for record in snapshot["instances"]:
            x = record["instance"]
            if x["frames"]["lastUpdated"] != frame or x["flags"]["createdByRenderer"]:
                continue
            if x["replacement"]["replaced"]:
                raise ValueError("Disable replacement packs for baseline comparisons")
            g, h = x["geometry"], x["hashInfo"]
            mesh, tex = h["meshHash"], g["albedoTextureHash"]
            meshes.add(mesh)
            if int(tex, 16):
                textures.add(tex)
            shape = (g["vertexCount"], g["indexCount"], h["indexHash"], h["texcoordHash"])
            # Unreplaced D3D9 DrawCallState::getHash XORs the geometry rule
            # with materialData.getHash(). Holding meshHash fixed would drop
            # texture swaps that also change the replacement key.
            geometry = f"{int(mesh, 16) ^ int(h['materialHash'], 16):016x}"
            for name, anchor, value in (("mesh", tex, mesh), ("albedo", geometry, tex)):
                key = (*shape, anchor)
                if key in seen[name]:
                    ambiguous[name].add(key)
                seen[name].add(key)
                tracks[name][key][value] += 1
    if len(frames) < 3:
        raise ValueError(f"Need at least three distinct scene frames in {folder}")
    result = {}
    report = dict(folder=str(folder), samples=len(frames), first=min(frames), last=max(frames),
                  mesh_keys=len(meshes), nonzero_albedos=len(textures))
    for name, table in tracks.items():
        eligible = {k: set(v) for k, v in table.items()
                    if k not in ambiguous[name] and sum(v.values()) >= math.ceil(0.7 * len(frames))}
        if not eligible:
            raise ValueError(f"No comparable {name} groups in {folder}")
        drift = {k: v for k, v in eligible.items() if len(v) > 1}
        result[name] = eligible
        report[name] = dict(comparable=len(eligible), changed=len(drift), ambiguous=len(ambiguous[name]),
                            examples=[dict(signature=k, keys=len(drift[k])) for k in sorted(drift, reverse=True)[:8]])
    return report, result


def check(args):
    reports, groups = zip(*(measure(p, args.start, args.end) for p in args.runs))
    output = {"runs": reports}
    failed = False
    for name in ("mesh", "albedo"):
        tables = [g[name] for g in groups]
        common = set.intersection(*(set(t) for t in tables))
        if len(common) < args.min_shared:
            raise ValueError(f"Only {len(common)} shared {name} signatures, need {args.min_shared}")
        stable = [k for k in common if all(len(t[k]) == 1 for t in tables)]
        shifted = [k for k in stable if any(t[k] != tables[0][k] for t in tables)]
        output[name] = dict(shared=len(common), stable_within_each=len(stable),
                            changed_between_runs=len(shifted), examples=sorted(shifted, reverse=True)[:8])
        limit = getattr(args, "max_" + name + "_changes")
        if limit is not None:
            failed |= bool(shifted) or any(r[name]["changed"] > limit for r in reports)
    print(json.dumps(output, indent=2))
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("capture", help="Request only JSON from a running Windows game")
    collect.add_argument("pid", type=int)
    collect.add_argument("source", type=Path, help="Path to the runtime's remix-visible-set.json")
    collect.add_argument("output", type=Path, help="New directory for this launch")
    collect.add_argument("--count", type=int, default=20)
    collect.add_argument("--interval", type=float, default=0.15)
    collect.add_argument("--timeout", type=float, default=60)
    compare = commands.add_parser("check", help="Compare one or more runs of the same scene")
    compare.add_argument("runs", type=Path, nargs="+")
    compare.add_argument("--start", type=int, default=0)
    compare.add_argument("--end", type=int, default=2**32 - 1)
    compare.add_argument("--min-shared", type=int, default=1,
                         help="Required comparison coverage per probe across all runs")
    compare.add_argument("--max-mesh-changes", type=int)
    compare.add_argument("--max-albedo-changes", type=int)
    args = parser.parse_args()
    try:
        if args.command == "check":
            if args.min_shared < 1:
                parser.error("Require at least one shared signature")
            return check(args)
        if args.count < 3 or args.interval < 0 or args.timeout <= 0:
            parser.error("Require count >= 3, nonnegative interval and positive timeout")
        capture(args)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
