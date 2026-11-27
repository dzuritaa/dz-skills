#!/usr/bin/env python3
"""Side-by-side comparison and color deltas for reference/render pairs.

Usage: compare.py --out all.jpg [--json color.json] [--height 540] [--grid 4]
                  ref1.png render1.png [ref2.png render2.png ...]

One row per pair, reference left, render right, each fitted into the same box
without stretching. Color deltas are render minus reference, per grid cell, in HSV
saturation and value (0..1). Negative saturation means greyer than the reference.
Exit codes: 0 done, 2 usage or input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    print("compare: Pillow is required (python3 -m pip install pillow)", file=sys.stderr)
    sys.exit(2)

GAP = 8
BG = (24, 24, 24)
ASPECT_TOLERANCE = 0.02


def load(path: str) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        base = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(base, img)
    return img.convert("RGB")


def fit(img: Image.Image, w: int, h: int) -> Image.Image:
    box = Image.new("RGB", (w, h), BG)
    thumb = img.copy()
    thumb.thumbnail((w, h), Image.LANCZOS)
    box.paste(thumb, ((w - thumb.width) // 2, (h - thumb.height) // 2))
    return box


def cells(img: Image.Image, size: tuple[int, int], grid: int) -> list[tuple[float, float]]:
    hsv = img.resize(size, Image.BILINEAR).convert("HSV")
    w, h = size
    px = hsv.load()
    out = []
    for gy in range(grid):
        for gx in range(grid):
            s_sum = v_sum = n = 0
            for y in range(gy * h // grid, (gy + 1) * h // grid):
                for x in range(gx * w // grid, (gx + 1) * w // grid):
                    _, s, v = px[x, y]
                    s_sum += s
                    v_sum += v
                    n += 1
            out.append((s_sum / n / 255.0, v_sum / n / 255.0))
    return out


def color_delta(ref: Image.Image, render: Image.Image, grid: int) -> dict:
    aspect = ref.width / ref.height
    w = 128
    h = max(grid, round(w / aspect))
    a = cells(ref, (w, h), grid)
    b = cells(render, (w, h), grid)
    result = {}
    for name, i in (("saturation", 0), ("brightness", 1)):
        deltas = [bb[i] - aa[i] for aa, bb in zip(a, b)]
        worst_idx = max(range(len(deltas)), key=lambda k: abs(deltas[k]))
        result[name] = {
            "mean": round(sum(deltas) / len(deltas), 4),
            "worst": round(deltas[worst_idx], 4),
            "worst_cell": [worst_idx % grid, worst_idx // grid],
        }
    ra = render.width / render.height
    result["aspect_ref"] = round(aspect, 4)
    result["aspect_render"] = round(ra, 4)
    result["aspect_mismatch"] = abs(ra - aspect) / aspect > ASPECT_TOLERANCE
    return result


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="reference/render side-by-side and color deltas")
    ap.add_argument("--out", required=True, help="output image (.jpg or .png)")
    ap.add_argument("--json", help="write measured color deltas to this file")
    ap.add_argument("--height", type=int, default=540, help="row height in pixels (min 64)")
    ap.add_argument("--grid", type=int, default=4, help="color grid size per side (2-16)")
    ap.add_argument("images", nargs="+", help="pairs: reference then render")
    args = ap.parse_args(argv)

    if len(args.images) < 2 or len(args.images) % 2:
        print("compare: give images in pairs, reference first, then render", file=sys.stderr)
        return 2
    if args.height < 64 or not 2 <= args.grid <= 16:
        print("compare: --height must be >= 64 and --grid between 2 and 16", file=sys.stderr)
        return 2
    for p in args.images:
        if not Path(p).is_file():
            print(f"compare: not a file: {p}", file=sys.stderr)
            return 2

    rows = []
    report = []
    for i in range(0, len(args.images), 2):
        ref_path, render_path = args.images[i], args.images[i + 1]
        try:
            ref, render = load(ref_path), load(render_path)
        except OSError as exc:
            print(f"compare: cannot read image: {exc}", file=sys.stderr)
            return 2
        h = args.height
        w = max(64, round(h * ref.width / ref.height))
        row = Image.new("RGB", (w * 2 + GAP, h), BG)
        row.paste(fit(ref, w, h), (0, 0))
        row.paste(fit(render, w, h), (w + GAP, 0))
        rows.append(row)
        delta = color_delta(ref, render, args.grid)
        delta.update({"reference": ref_path, "render": render_path})
        report.append(delta)

    width = max(r.width for r in rows)
    sheet = Image.new("RGB", (width, sum(r.height for r in rows) + GAP * (len(rows) - 1)), BG)
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + GAP
    # No labels on the sheet: critics get the images and the rubric only.
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() in (".jpg", ".jpeg"):
        sheet.save(out, quality=90)
    else:
        sheet.save(out)

    for d in report:
        flag = "  ASPECT MISMATCH" if d["aspect_mismatch"] else ""
        print(f"{d['render']}: saturation mean {d['saturation']['mean']:+.3f} worst {d['saturation']['worst']:+.3f}, "
              f"brightness mean {d['brightness']['mean']:+.3f} worst {d['brightness']['worst']:+.3f}{flag}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps({"measured": "compare.py", "pairs": report}, indent=2) + "\n",
                                   encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
