"""Read archived performance runs. Reject missed movement, bad settings and invalid presents."""
from datetime import datetime
import csv
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

from run import ROUTES
from stats import summarize

PHASES = {"still": (6, 16), "sweep": (16, 28), "run": (30, 38)}


def validate_log(log):
    expected = {"dlfg.enable": "False", "qualityDLSS": "3", "rayreconstruction.preset": "6",
                "graphicsPreset": "4", "dlssPreset": "2"}
    opts = dict(re.findall(r"info:\s+rtx\.(\S+) = (\S+)", log))
    if any(opts.get(k) != v for k, v in expected.items()):
        raise ValueError("Unexpected graphics settings")
    if re.findall(r"Buffer size:\s+(\S+)", log)[-1:] != ["3440x1417"]:
        raise ValueError("Unexpected output resolution")
    if re.findall(r"Present mode:\s+(\S+)", log)[-1:] != ["VK_PRESENT_MODE_FIFO_KHR"]:
        raise ValueError("Unexpected present mode")


def telemetry(folder):
    cpu = json.loads((folder / "cpu.json").read_text())
    offset = median(t - wall for t, wall, _ in cpu)
    with (folder / "gpu.csv").open() as stream:
        rows = list(csv.reader(stream))[1:]
    gpu = [(datetime.strptime(t, "%Y/%m/%d %H:%M:%S.%f").timestamp() + offset, int(load), int(mb))
           for t, load, watts, mhz, mb in rows]
    return cpu, gpu


def report(folder):
    scene = folder.name
    stage, day, x, y, z, *_ = ROUTES[scene]
    name, room, _, layer = stage.split(",")
    manifest = folder / "manifest.json"
    if manifest.exists():
        meta = json.loads(manifest.read_text())
        if (meta["stage"], *meta["view"]) != ROUTES[scene]:
            raise ValueError("Route changed since recording")
    validate_log((folder / "remix-dxvk.log").read_text(errors="replace"))
    cpu, gpu = telemetry(folder)
    with (folder / "frames.csv").open() as stream:
        frames = list(csv.DictReader(stream))
    start = float(frames[0]["qpc_s"])
    for phase, (a, b) in PHASES.items():
        rows = [r for r in frames if start+a <= float(r["qpc_s"]) < start+b]
        def col(key):
            return [float(r[key]) for r in rows]
        stamps = col("qpc_s")
        if len(stamps) < 2 or stamps[-1]-stamps[0] < b-a-.25:
            raise ValueError(f"{phase} incomplete")
        result = summarize([(t-s)*1000 for s,t in zip(stamps, stamps[1:])])
        if any(r["status"] != "0" or r["stage"] != name or r["room"] != room or r["layer"] != layer
               or r["dark"] != "0" or abs(float(r["day"])-day) > .1 for r in rows):
            raise ValueError(f"{phase} present, stage or environment mismatch")
        def span(prefix):
            return math.hypot(*(max(col(prefix+k))-min(col(prefix+k)) for k in ("x","z")))
        eye = span("")
        player = span("p")
        if phase == "still" and (eye > 20 or math.dist((x,y,z), [median(col(k)) for k in "xyz"]) > 3):
            raise ValueError("Wrong camera anchor")
        if (phase == "sweep" and eye < 120) or (phase == "run" and (player < 100 or eye < 100)):
            raise ValueError(f"{phase} missing movement")
        if min(col("draws")) <= 0 or col("tick")[-1] - col("tick")[0] < 25*(b-a):
            raise ValueError(f"{phase} incomplete scene or stalled simulation")
        if scene == "lake" and median(col("water")) < 1:
            raise ValueError("No water in lake sample")
        if scene == "camp" and median(col("particles")) < 1:
            raise ValueError("No particles in camp sample")
        cg = [(t,c) for t,_,c in cpu if start+a <= t < start+b]
        gg = [(load,mb) for t,load,mb in gpu if start+a <= t < start+b]
        if len(cg) < 2 or len(gg) < 2:
            raise ValueError("Insufficient telemetry")
        cores = (cg[-1][1]-cg[0][1]) / (cg[-1][0]-cg[0][0])
        yield dict(scene=scene, phase=phase, **result, gpu=median(load for load,_ in gg),
                   cpu_cores=cores, gpu_peak_mib=max(mb for _,mb in gg),
                   draws=median(col("draws")), particles=median(col("particles")),
                   water=median(col("water")), camera_span=eye, player_span=player)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        folder = Path(arg)
        data = list(report(folder))
        with (folder / "summary.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        for d in data:
            print(f"{folder} {d['phase']} {d['fps']:.1f} fps, low {d['low1']:.1f}, "
                  f"p95 {d['p95_ms']:.2f}, p99 {d['p99_ms']:.2f}, max {d['max_ms']:.2f} ms, "
                  f">16/33 {d['over16']}/{d['over33']}, GPU {d['gpu']}%, CPU {d['cpu_cores']:.2f} cores")
