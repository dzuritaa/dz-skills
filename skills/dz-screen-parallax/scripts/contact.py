"""Contact sheet of a rendered video: frames at every scene's start, middle and end and at
every transition, labelled with scene and frame. Look at it before calling a render done.

Usage: python3 -I contact.py <project_dir> <video.mp4> [--out out/contact.jpg]
Needs ffmpeg on PATH. Frames are taken in plan time, so a --scale=0.5 draft works too.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_plan import Checker  # noqa: E402


def frames_for(timeline: list[dict]) -> list[tuple[int, str]]:
    picks = []
    for s in timeline:
        a, b = s["from"], s["to"] - 1
        picks += [(a + 3, f"{s['name']} start"), ((a + b) // 2, f"{s['name']} mid"), (b - 3, f"{s['name']} end")]
    seen, out = set(), []
    for f, label in sorted(picks):
        if f not in seen and f >= 0:
            seen.add(f)
            out.append((f, label))
    return out


def main() -> int:
    args = sys.argv[1:]
    dest = None
    if "--out" in args:
        i = args.index("--out")
        if i + 1 >= len(args):
            print(__doc__)
            return 2
        dest = Path(args[i + 1])
        del args[i : i + 2]
    if len(args) != 2 or any(a.startswith("--") for a in args):
        print(__doc__)
        return 2
    project, video = Path(args[0]), Path(args[1])
    dest = dest or project / "out" / "contact.jpg"
    c = Checker(project)
    tl = c.run()
    fps = c.plan.get("fps", 30)
    picks = frames_for(tl)
    tiles = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (f, label) in enumerate(picks):
            p = Path(tmp) / f"{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{f / fps:.3f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=480:-2", str(p)], check=True)
            if p.exists():
                im = Image.open(p).convert("RGB")
                d = ImageDraw.Draw(im)
                d.rectangle([0, 0, im.width, 18], fill=(0, 0, 0))
                d.text((5, 3), f"{f}  {label}", fill=(255, 255, 255))
                tiles.append(im)
    if not tiles:
        print("no frames extracted")
        return 1
    cols = 4
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, quality=85)
    print(dest, f"{len(tiles)} frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
