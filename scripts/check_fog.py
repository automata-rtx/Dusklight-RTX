"""Summarize Aurora's pre-replay GX fog trace. No renderer or disc needed."""

import argparse
import csv
import json
from collections import Counter
from itertools import groupby
from pathlib import Path


def audit(rows, materials=()):
    previous = 0
    for number, draws in groupby(rows, key=lambda row: int(row["frame"])):
        if number <= previous:
            raise ValueError("Frames must be in submission order")
        previous = number
        routes, modes, states, viewports, matches = Counter(), Counter(), {}, set(), Counter()
        for ordinal, row in enumerate(draws, 1):
            if None in row or None in row.values() or int(row["draw"]) != ordinal:
                raise ValueError(f"Malformed or missing draw in frame {number} at {ordinal}")
            route, index, mode = row["route"], int(row["index"]), int(row["mode"])
            if index < 0 or (index > 0) != (route in ("world", "murk")):
                raise ValueError(f"Inconsistent fog index at frame {number}, draw {ordinal}")
            routes[route] += 1
            modes[mode] += 1
            viewports.add(tuple(row[k] for k in ("targetWidth", "logicalX", "logicalWidth", "x", "width", "minZ", "maxZ")))
            if index:
                expected_water = 2 if route == "murk" else 0  # AURORA_WATER_MURK or NONE
                if (mode not in (2, 4, 5, 6, 7) or row["perspective"] != "true"
                        or row["sky"] != "false" or int(row["water"]) != expected_water):
                    raise ValueError(f"Invalid {route} candidate at frame {number}, draw {ordinal}")
                state = states.setdefault(index, dict(mode=mode, rgb=row["rgb"], draws=0))
                if state["mode"] != mode or state["rgb"] != row["rgb"]:
                    raise ValueError(f"Conflicting fog index {index} in frame {number}")
                state["draws"] += 1
            if row["material"] in materials:
                matches[row["material"], route, index, mode, row["rgb"]] += 1
        yield dict(frame=number, routes=routes, modes=modes, horizontal_depth_viewports=len(viewports),
                   world_states=states, materials=[
                       dict(material=m, route=r, index=i, mode=t, rgb=c, draws=n)
                       for (m, r, i, t, c), n in matches.items()])
    if previous == 0:
        raise ValueError("Trace contains no draws")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--material", action="append", default=[], help="Exact J3D name, repeatable")
    args = parser.parse_args()
    with args.trace.open(encoding="utf-8", errors="replace", newline="") as stream:
        for summary in audit(csv.DictReader(stream), args.material):
            print(json.dumps(summary))
