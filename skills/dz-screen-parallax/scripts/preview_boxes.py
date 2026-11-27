"""Draw the plan's layer boxes over each screenshot, to check them before cutting layers.

Usage: python3 -I preview_boxes.py <project_dir> [shot_id ...]
Writes <project>/out/boxes/<shot>.jpg: rect = orange, text = cyan, keep = green, mask = red.
Look at every image; a box that clips a panel edge or swallows background shows up here.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

COLORS = {"rect": (255, 150, 30), "text": (40, 220, 255), "keep": (60, 230, 90), "mask": (255, 40, 40)}


def main(project: Path, only: list[str]) -> None:
    plan = json.loads((project / "plan.json").read_text(encoding="utf-8"))
    W = plan.get("width", 1920)
    out = project / "out" / "boxes"
    out.mkdir(parents=True, exist_ok=True)
    for sid, shot in plan.get("shots", {}).items():
        if only and sid not in only:
            continue
        img = Image.open(project / shot["src"]).convert("RGB")
        s = img.width / W
        img = img.resize((W, round(img.height / s)))
        d = ImageDraw.Draw(img)
        items = [(e["name"], e["box"], e.get("kind", "rect")) for e in shot.get("layers", [])]
        items += [("mask", b, "mask") for b in shot.get("mask", [])]
        for name, box, kind in items:
            c = COLORS.get(kind, (255, 0, 255))
            d.rectangle(box, outline=c, width=3)
            d.rectangle([box[0], box[1], box[0] + 9 * len(name) + 10, box[1] + 18], fill=c)
            d.text((box[0] + 5, box[1] + 3), name, fill=(0, 0, 0))
        path = out / f"{sid}.jpg"
        img.save(path, quality=85)
        print(path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2:])
