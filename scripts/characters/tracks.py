"""List continuous visible actor intervals in a Dusklight pose recording."""
import argparse
import json
from pathlib import Path


def intervals(path):
    spans = {}
    with path.open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            key = row["epoch"], row["actor_id"]
            tick = row["tick"]
            runs = spans.setdefault(key, [])
            if runs and tick == runs[-1][1] + 1:
                runs[-1][1] = tick
            else:
                runs.append([tick, tick])
    for (epoch, actor), runs in sorted(spans.items()):
        for start, end in runs:
            yield epoch, actor, start, end, end - start + 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("poses", type=Path)
    parser.add_argument("--minimum", type=int, default=30)
    args = parser.parse_args()
    print("epoch actor first_tick last_tick frames")
    for row in intervals(args.poses):
        if row[-1] >= args.minimum:
            print(*row)
