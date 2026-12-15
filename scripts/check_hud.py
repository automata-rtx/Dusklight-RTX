"""Review HUD ordering in a validated Remix draw trace. Menus and offscreen passes can raise valid signals."""

import argparse
import json
from itertools import groupby
from pathlib import Path


def textures(rows):
    # Bound stages may be unused. A shared nonzero hash is a lead, not proof of UI leakage.
    return {t["hash"] for row in rows for t in row["boundTextures"] if int(t["hash"], 16)}


def ui_textures(config):
    for line in config.splitlines():
        key, _, value = line.partition("#")[0].partition("=")
        if key.strip() == "rtx.uiTextures":
            return {int(item.strip(), 16) for item in value.split(",") if item.strip()}
    return set()


def audit(rows, expected_ui=frozenset()):
    for frame, group in groupby(rows, key=lambda row: row["frame"]):
        draws = list(group)
        triggers = [d for d in draws if d["disposition"] == "ui_trigger"]
        boundary = triggers[0]["draw"] if triggers else float("inf")
        scene = [d for d in draws if d["disposition"] == "converted"]
        before = [d for d in scene if d["draw"] < boundary]
        post = [d for d in draws if d["disposition"] == "post_injection"]
        review = dict(
            missing_trigger=not triggers,
            multiple_triggers=len(triggers) > 1,
            trigger_before_scene=bool(triggers) and not before,
            trigger_depth=[d["draw"] for d in triggers if d["zEnable"] or d["zWrite"]],
            late_conversion=[d["draw"] for d in scene if d["draw"] > boundary],
            post_depth=[d["draw"] for d in post if d["zEnable"] or d["zWrite"]],
            converted_ui=[d["draw"] for d in scene
                          if any(int(t["hash"], 16) in expected_ui for t in d["boundTextures"])],
            suppressed=[d["draw"] for d in triggers + post if not d["originalDraw"]],
            shared_textures=sorted(textures(before) & textures(triggers + post)),
        )
        yield dict(frame=frame, triggers=[d["draw"] for d in triggers],
                   last_scene_draw=before[-1]["draw"] if before else None,
                   post_injection=len(post), review={k: v for k, v in review.items() if v})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="JSONL checked with check_draw_diagnostics.py")
    parser.add_argument("--device", type=int, default=0)
    args = parser.parse_args()
    try:
        config = Path(__file__).resolve().parents[1] / "config" / "rtx.conf"
        with args.capture.open(encoding="utf-8") as lines:
            rows = (row for row in map(json.loads, lines) if row["device"] == args.device)
            results = list(audit(rows, ui_textures(config.read_text(encoding="utf-8"))))
        if not results:
            parser.error(f"No draws for device {args.device}")
        print(json.dumps(results, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
