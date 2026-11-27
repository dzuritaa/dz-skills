"""Draw a synthetic app screenshot (dark dashboard with panels and a title) for demos and tests.

Usage: python3 -I demo_shot.py <out.png> [--scale 2]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main(out: Path, s: int) -> None:
    W, H = 1920 * s, 1080 * s
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4 * s):  # vertical gradient
        t = y / H
        d.rectangle([0, y, W, y + 4 * s], fill=(int(18 + 20 * t), int(22 + 14 * t), int(40 + 30 * t)))
    for i in range(0, W, 80 * s):  # grid
        d.line([i, 0, i, H], fill=(40, 46, 70), width=s)
    for j in range(0, H, 80 * s):
        d.line([0, j, W, j], fill=(40, 46, 70), width=s)
    d.rectangle([0, 0, W, 72 * s], fill=(28, 30, 48))
    d.text((32 * s, 20 * s), "DEMO STUDIO", font=font(30 * s), fill=(235, 200, 120))
    d.text((120 * s, 330 * s), "Ship it", font=font(150 * s), fill=(245, 240, 230))
    d.text((124 * s, 520 * s), "a parallax demo", font=font(52 * s), fill=(200, 205, 230))
    cards = [(1180, 160, 1800, 420, (70, 120, 220)), (1180, 460, 1800, 720, (200, 110, 80)), (1180, 760, 1800, 960, (90, 170, 120))]
    for x0, y0, x1, y1, c in cards:
        d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=18 * s, fill=(34, 38, 60), outline=c, width=4 * s)
        d.rectangle([(x0 + 30) * s, (y0 + 40) * s, (x0 + 330) * s, (y0 + 70) * s], fill=c)
        for k in range(3):
            d.rectangle([(x0 + 30) * s, (y0 + 100 + k * 40) * s, (x1 - 60 - k * 90) * s, (y0 + 116 + k * 40) * s], fill=(80, 86, 110))
    img.save(out)
    print(out, img.size)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    sc = int(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 1
    main(Path(args[0]), sc)
