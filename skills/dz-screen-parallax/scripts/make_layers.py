"""Split screenshots into parallax layers as described by the "shots" section of plan.json.

Usage: python3 -I make_layers.py <project_dir>

For every shot it writes, under <project>/public/layers/:
  <shot>_bg.png       the screenshot with every lifted element filled in (push-pull inpaint)
  <shot>_<name>.png   each lifted element, at the screenshot's own resolution
and a manifest layers.json that the Remotion engine reads.

Boxes are [x0, y0, x1, y1] in composition pixels (plan.width x plan.height), whatever the
screenshot resolution: a 3840x2160 shot in a 1920x1080 plan is scaled by 2 automatically,
and its layers keep the extra detail for push-ins.

Element kinds:
  rect  opaque crop; its area is filled in the backdrop (panels, cards, dialogs).
        "radius": r rounds the crop's corners (r in composition px) for rounded panels.
  text  luminance-keyed crop: bright pixels become opaque (titles over a dark background);
        "invert": true keys dark text on a light background. Options: threshold, softness.
  keep  opaque crop that leaves the backdrop untouched (duplicate to highlight in place)
"mask": [[x0, y0, x1, y1], ...] on a shot fills those areas of the backdrop (watermarks).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def push_pull_fill(img: np.ndarray, known: np.ndarray) -> np.ndarray:
    """Fill unknown pixels with a multi-scale mask-weighted average (smooth, cheap inpaint)."""
    levels = []
    c = img * known[..., None]
    w = known.astype(np.float32)
    while w.min() <= 0 and min(w.shape) >= 2:
        levels.append((c, w))
        c = _down(c)
        w = _down(w[..., None])[..., 0]
    est = c / np.maximum(w[..., None], 1e-6)
    for c_l, w_l in reversed(levels):
        up = _up(est, w_l.shape)
        a = np.clip(w_l, 0, 1)[..., None]
        est = c_l / np.maximum(w_l[..., None], 1e-6) * a + up * (1 - a)
    return est


def _down(x: np.ndarray) -> np.ndarray:
    hh, ww = x.shape[0] // 2 * 2, x.shape[1] // 2 * 2
    x = x[:hh, :ww]
    return x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]


def _up(x: np.ndarray, shape) -> np.ndarray:
    chans = [np.asarray(Image.fromarray(x[..., i].astype(np.float32)).resize((shape[1], shape[0]), Image.BILINEAR)) for i in range(x.shape[2])]
    return np.stack(chans, -1)


def rounded_alpha(w: int, h: int, r: float) -> np.ndarray:
    """Opaque mask with antialiased rounded corners (drawn at 4x, then downsampled)."""
    if r <= 0:
        return np.full((h, w), 255, np.uint8)
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=r * 4, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS))


def _px(box, s, w, h):
    x0, y0, x1, y1 = (int(round(v * s)) for v in box)
    return max(0, x0), max(0, y0), min(w, x1), min(h, y1)


def build(project: Path) -> dict:
    plan = json.loads((project / "plan.json").read_text(encoding="utf-8"))
    W, H = plan.get("width", 1920), plan.get("height", 1080)
    out = project / "public" / "layers"
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"scale": {}, "layers": {}, "bg": {}}
    for shot_id, shot in plan.get("shots", {}).items():
        img = Image.open(project / shot["src"]).convert("RGB")
        sw, sh = img.size
        s = sw / W
        if abs(sh / H - s) > 0.01:
            raise SystemExit(f"{shot_id}: {sw}x{sh} does not match the plan's {W}x{H} aspect ratio; crop or resize the shot first")
        rgb = np.asarray(img).astype(np.float32)
        known = np.ones((sh, sw), np.float32)
        for box in shot.get("mask", []):
            x0, y0, x1, y1 = _px(box, s, sw, sh)
            known[y0:y1, x0:x1] = 0
        layers = []
        for el in shot.get("layers", []):
            name, kind = el["name"], el.get("kind", "rect")
            x0, y0, x1, y1 = _px(el["box"], s, sw, sh)
            if x1 <= x0 or y1 <= y0:
                raise SystemExit(f"{shot_id}/{name}: empty box {el['box']}")
            crop = rgb[y0:y1, x0:x1]
            if kind in ("rect", "keep"):
                alpha = rounded_alpha(crop.shape[1], crop.shape[0], el.get("radius", 0) * s)
                if kind == "rect":
                    known[y0:y1, x0:x1] = 0
            elif kind == "text":
                lum = crop @ np.array([0.299, 0.587, 0.114], np.float32)
                thr = el.get("threshold", 55 if not el.get("invert") else 170)
                soft = el.get("softness", 70)
                a = np.clip(((thr - lum) if el.get("invert") else (lum - thr)) / soft, 0, 1)
                alpha = (a * 255).astype(np.uint8)
                # widen the hole so anti-aliased glyph edges do not ghost in the backdrop
                grow = max(3, int(round(7 * s)) | 1)
                hole = Image.fromarray(((a > 0.02) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(grow))
                known[y0:y1, x0:x1] *= np.asarray(hole) == 0
            else:
                raise SystemExit(f"{shot_id}/{name}: unknown kind {kind!r} (rect, text, keep)")
            rgba = np.dstack([crop.astype(np.uint8), alpha])
            fname = f"{shot_id}_{name}.png"
            Image.fromarray(rgba, "RGBA").save(out / fname, optimize=True)
            # position in composition pixels, from the rounded pixel box
            layers.append({"name": name, "kind": kind, "x": x0 / s, "y": y0 / s, "w": (x1 - x0) / s, "h": (y1 - y0) / s, "file": f"layers/{fname}"})
        if known.min() < 1:
            filled = push_pull_fill(rgb, known)
            bg = rgb * known[..., None] + filled * (1 - known[..., None])
        else:
            bg = rgb
        Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).save(out / f"{shot_id}_bg.png", optimize=True)
        manifest["scale"][shot_id] = s
        manifest["layers"][shot_id] = layers
        manifest["bg"][shot_id] = f"layers/{shot_id}_bg.png"
        print(f"{shot_id}: {sw}x{sh} (x{s:g}) -> bg + {[l['name'] for l in layers]}")
    (out / "layers.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]))
