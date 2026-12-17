"""Inventory Twilight room lights on a GameCube disc without launching the game."""
import argparse
import csv
import re
import struct
from pathlib import Path

from survey_terrain import files, members, u32


def read_tables(image, dll):
    source = Path(__file__).resolve().parents[1] / "projects/dusklight/src/d/d_kankyo_data.cpp"
    table = source.read_text(encoding="utf-8").split("l_darkworld_tbl[", 1)[1].split("};", 1)[0]
    stages = set(re.findall(r'\{"(\w+)", KY_DARKLV_', table))
    data = {}
    for path, arc in files(image, dll):
        stage, name = path.split("/")[-2:]
        if stage not in stages or not re.fullmatch(r"(STG|R\d\d)_00.arc", name):
            continue
        for _, label, blob in members(arc):
            if label not in ("stage.dzs", "room.dzr"):
                continue
            record = {}
            for raw, n, pos in struct.iter_unpack(">4sII", blob[4:4 + u32(blob, 0) * 12]):
                tag = raw.decode("ascii")
                fmt = {"LGT": ">7f4B", "EVL": ">15B", "Env": ">65B",
                       "Col": ">8Bf", "PAL": ">36B2f8B"}.get(tag[:3])
                if fmt:
                    record[tag] = list(struct.iter_unpack(fmt, blob[pos:pos + n * struct.calcsize(fmt)]))
            data.setdefault(stage, {})[name[:3]] = record
            break
    return data


def inventory(data, layer):
    for stage, rooms in sorted(data.items()):
        tables = rooms["STG"]
        for name, room in sorted(rooms.items()):
            if name == "STG":
                continue
            number = int(name[1:])
            # dKy_F_SP121Check excludes the Faron section of Hyrule Field.
            if stage == "F_SP121" and number not in (0, 2, 3, 4, 5, 7, 9, 10, 11, 12, 13, 14):
                continue
            evly = tables.get("EVLY", ())
            env = evly[number][layer] if number < len(evly) else 0
            suffix = format(env, "x")
            lights = room.get("LGT" + suffix, ())
            # First weather and time only. The game also interpolates and checks switches.
            try:
                select = tables["Env" + suffix][number][0]
                index = tables["Col" + suffix][select][0]
                palette = tables["PAL" + suffix][index]
            except (KeyError, IndexError):
                palette = None
            slots = lights[:6]
            yield dict(stage=stage, room=number, layer=layer, environment=env,
                       records=len(lights), slots=len(slots),
                       spots=sum(bool(v[7]) and 0 < v[6] <= 90 for v in slots),
                       switched=sum(v[10] != 255 for v in slots),
                       nonblack=sum(any(palette[i:i+3]) for i in range(15, 15 + 3*len(slots), 3))
                       if palette else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("dll", type=Path, help="Path to the build's nod.dll")
    parser.add_argument("output", type=Path, help="Local CSV file")
    parser.add_argument("--layer", type=int, choices=range(15), default=14)
    args = parser.parse_args()
    rows = list(inventory(read_tables(args.image, args.dll), args.layer))
    if not rows:
        parser.error("No Twilight rooms found")
    with args.output.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rooms in {len({r['stage'] for r in rows})} stages")


if __name__ == "__main__":
    main()
