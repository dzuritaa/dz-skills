"""Procedural smoke textures (fractal value noise): fog0.png, fog1.png, fog2.png.

Usage: python3 -I make_fog.py <out_dir>
White RGBA sheets; tint them in plan.json with a CSS filter. Skips files that exist.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def fbm(w, h, seed, octaves=6, base=4):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((max(2, n * h // w), n)).astype(np.float32)
        acc += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)) * amp
        tot += amp
        amp *= 0.55
    return acc / tot


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for i, (seed, lo, hi) in enumerate([(7, 0.45, 0.78), (21, 0.40, 0.72), (99, 0.30, 0.65)]):
        path = out / f"fog{i}.png"
        if path.exists():
            continue
        a = np.clip((fbm(2560, 1440, seed) - lo) / (hi - lo), 0, 1) ** 1.6
        rgba = np.dstack([np.full_like(a, 255), np.full_like(a, 248), np.full_like(a, 236), a * 255]).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(path, optimize=True)
        print("fog", i, round(float(a.mean()), 3))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
