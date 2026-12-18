"""Summarize optional --cpu data. Time buckets use presentation-entry timestamps."""
import csv
from pathlib import Path
import statistics
import sys

from report import PHASES, report

STAGES = ("previous_present_ms", "events_ms", "sim_ms", "interp_ms", "actors_ms",
          "paint_ms", "drain_ms", "replay_ms", "overlay_ms")


def load(folder):
    with (folder / "frames.csv").open() as f:
        frames = list(csv.DictReader(f))
    with (folder / "stages.csv").open() as f:
        samples = list(csv.DictReader(f))
    if len(samples) != len(frames) - 1:
        raise ValueError("Unpaired frame and stage timestamps")
    origin = float(frames[0]["qpc_s"])
    for i, row in enumerate(samples, 1):
        last = frames[i-1]
        current = frames[i]
        t = float(current["qpc_s"])
        delta = (t - float(last["qpc_s"])) * 1000
        values = {k: float(v) for k, v in row.items() if k != "index"}
        if (int(row["index"]) != i or min(values.values()) < 0 or
                abs(delta - sum(values[k] for k in STAGES)) > .25):
            raise ValueError(f"Inconsistent timings at frame {i}")
        yield (float(last["qpc_s"]) - origin, t - origin,
               dict(frame_ms=delta, draws=int(current["draws"]), **values))


def summarize_stages(folder):
    # Reuse the route, movement and settings checks before trusting the timings.
    list(report(folder))
    samples = list(load(folder))
    windows = {**PHASES, **{str(i): (i, i+1) for i in range(30, 38)}}
    for label, (start, end) in windows.items():
        subset = [s for prev,t,s in samples if start <= prev and t < end]
        if not subset:
            raise ValueError(f"No samples in {label}")
        yield dict(window=label, intervals=len(subset),
                   **{k: round(statistics.fmean(s[k] for s in subset), 4) for k in subset[0]})


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        folder = Path(arg)
        data = list(summarize_stages(folder))
        with (folder / "stage_summary.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        print(folder, "mean ms per interval")
        print("window frame_ms", *STAGES)
        for row in data:
            print(row["window"], row["frame_ms"], *(row[k] for k in STAGES))
