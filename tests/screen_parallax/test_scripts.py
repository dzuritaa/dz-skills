"""Tests for the dz-screen-parallax scripts (no Node needed except the opt-in render test).

Run: python3 -m unittest discover -s tests/screen_parallax -p 'test_*.py' -v
Set DZ_SP_RENDER=1 to also typecheck and render the demo project (needs the shared runtime).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "dz-screen-parallax"
sys.path.insert(0, str(SKILL / "scripts"))

import check_plan  # noqa: E402
import contact  # noqa: E402
import make_layers  # noqa: E402


def write_plan(d: Path, plan: dict) -> None:
    (d / "plan.json").write_text(json.dumps(plan), encoding="utf-8")


def synthetic_shot(path: Path, scale: int) -> None:
    """Dark grey background, a red panel at (100,100)-(500,300) and white text-ish bar at (100,400)-(400,440)."""
    s = scale
    im = Image.new("RGB", (1920 * s, 1080 * s), (40, 40, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([100 * s, 100 * s, 500 * s - 1, 300 * s - 1], fill=(220, 30, 30))
    d.rectangle([120 * s, 410 * s, 380 * s - 1, 430 * s - 1], fill=(250, 250, 250))
    d.rectangle([1800 * s, 1050 * s, 1920 * s - 1, 1080 * s - 1], fill=(0, 255, 0))
    im.save(path)


class MakeLayersTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "shots").mkdir()
        synthetic_shot(self.d / "shots" / "a.png", 2)
        write_plan(self.d, {
            "width": 1920, "height": 1080,
            "shots": {"a": {"src": "shots/a.png", "mask": [[1800, 1050, 1920, 1080]], "layers": [
                {"name": "panel", "box": [100, 100, 500, 300], "kind": "rect", "radius": 10},
                {"name": "label", "box": [100, 400, 400, 440], "kind": "text"},
                {"name": "copy", "box": [100, 100, 200, 150], "kind": "keep"},
            ]}},
            "scenes": [],
        })
        self.m = make_layers.build(self.d)
        self.out = self.d / "public" / "layers"

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_manifest_in_composition_pixels(self):
        self.assertEqual(self.m["scale"]["a"], 2)
        panel = self.m["layers"]["a"][0]
        self.assertEqual((panel["x"], panel["y"], panel["w"], panel["h"]), (100, 100, 400, 200))
        self.assertEqual(panel["file"], "layers/a_panel.png")
        self.assertEqual(self.m["bg"]["a"], "layers/a_bg.png")

    def test_layers_keep_shot_resolution_and_round_corners(self):
        im = Image.open(self.out / "a_panel.png")
        self.assertEqual(im.size, (800, 400))
        a = np.asarray(im)[..., 3]
        self.assertEqual(a[0, 0], 0)  # rounded corner is transparent
        self.assertEqual(a[200, 400], 255)

    def test_backdrop_fills_rect_text_and_mask(self):
        bg = np.asarray(Image.open(self.out / "a_bg.png")).astype(int)
        self.assertLess(abs(bg[400, 600] - [40, 40, 40]).max(), 12)  # panel centre filled with grey
        self.assertLess(abs(bg[840, 500] - [40, 40, 40]).max(), 12)  # text area filled
        self.assertLess(abs(bg[2130, 3700] - [40, 40, 40]).max(), 12)  # watermark masked

    def test_text_key_and_keep(self):
        t = np.asarray(Image.open(self.out / "a_label.png"))[..., 3]
        self.assertEqual(t[40, 100], 255)  # bright bar opaque
        self.assertEqual(t[2, 2], 0)  # grey background transparent
        keep = np.asarray(Image.open(self.out / "a_copy.png"))
        self.assertTrue((keep[..., 3] == 255).all())

    def test_aspect_mismatch_is_rejected(self):
        Image.new("RGB", (1000, 1000)).save(self.d / "shots" / "sq.png")
        write_plan(self.d, {"shots": {"sq": {"src": "shots/sq.png", "layers": []}}, "scenes": []})
        with self.assertRaises(SystemExit):
            make_layers.build(self.d)


class CheckPlanTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "shots").mkdir()
        synthetic_shot(self.d / "shots" / "a.png", 1)
        self.plan = {
            "shots": {"a": {"src": "shots/a.png", "layers": [{"name": "panel", "box": [100, 100, 500, 300]}]}},
            "scenes": [
                {"name": "one", "dur": 100, "camera": {"x": [[0, 0], [100, {"focus": [300, 200, 100]}]], "z": [[0, 500], [60, 40, "out"]]},
                 "elements": [{"type": "backdrop", "shot": "a", "z": -300}, {"type": "layer", "shot": "a", "name": "panel", "z": 120, "opacity": [[0, 0], [20, 1]]}],
                 "overlays": [{"type": "caption", "text": "Hi", "start": 10, "end": 90}]},
                {"name": "two", "dur": 80, "overlap": 20, "enter": {"type": "smoke"}, "elements": [{"type": "dust"}]},
            ],
        }

    def tearDown(self):
        shutil.rmtree(self.d)

    def errors(self):
        write_plan(self.d, self.plan)
        c = check_plan.Checker(self.d)
        return c.run(), c.errors

    def test_valid_plan_and_timeline(self):
        tl, errs = self.errors()
        self.assertEqual(errs, [])
        self.assertEqual([(s["from"], s["to"]) for s in tl], [(0, 100), (80, 160)])

    def test_catches_common_mistakes(self):
        sc = self.plan["scenes"][0]
        sc["elements"][1]["opacity"] = [[20, 1], [10, 0]]  # frames go backwards
        sc["elements"].append({"type": "layer", "shot": "a", "name": "nope", "z": 0})
        sc["elements"].append({"type": "sparkles", "z": 0})
        sc["elements"].append({"type": "fog", "z": 0, "opacity": {"focus": [1, 2, 3]}})  # focus only in camera x/y
        sc["overlays"][0]["end"] = 400
        sc["camera"]["z"].append([90, 1, "bounce"])
        self.plan["scenes"][1]["overlap"] = 100
        self.plan["shots"]["a"]["layers"][0]["kind"] = "blob"
        _, errs = self.errors()
        text = "\n".join(errs)
        for needle in ("frames must increase", "'nope' is not in shots.a", "unknown element type", "expected a number,", "caption needs", "unknown ease", "overlap 100", "unknown kind"):
            self.assertIn(needle, text)

    def test_missing_files(self):
        self.plan["fonts"] = [{"family": "X", "file": "fonts/missing.ttf"}]
        self.plan["shots"]["a"]["src"] = "shots/missing.png"
        _, errs = self.errors()
        self.assertTrue(any("public/fonts/missing.ttf" in e for e in errs))
        self.assertTrue(any("shots/missing.png" in e for e in errs))

    def test_demo_plan_is_valid(self):
        plan = json.loads((SKILL / "template" / "plan.demo.json").read_text(encoding="utf-8"))
        plan["shots"]["demo"]["src"] = "shots/a.png"
        self.plan = plan
        _, errs = self.errors()
        self.assertEqual(errs, [])


class ContactTest(unittest.TestCase):
    def test_frames_cover_each_scene_once(self):
        picks = contact.frames_for([{"name": "a", "from": 0, "to": 100}, {"name": "b", "from": 80, "to": 180}])
        frames = [f for f, _ in picks]
        self.assertEqual(frames, sorted(set(frames)))
        self.assertEqual(len(picks), 6)

    def test_out_flag_is_not_a_positional(self):
        script = str(SKILL / "scripts" / "contact.py")
        ok_shape = subprocess.run([sys.executable, "-I", script, "proj", "missing.mp4", "--out", "x.jpg"], capture_output=True, text=True)
        self.assertNotIn("Usage:", ok_shape.stdout)  # got past argument parsing
        bad = subprocess.run([sys.executable, "-I", script, "proj", "--out"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


class NewProjectTest(unittest.TestCase):
    def test_demo_project_layout(self):
        d = Path(tempfile.mkdtemp()) / "p"
        try:
            r = subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "new_project.py"), str(d), "--demo", "--no-install"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for rel in ("plan.json", "package.json", "src/Plan.tsx", "src/engine.tsx", "tools/make_layers.py", "tools/check_plan.py", "shots/demo.png", "public/layers/layers.json"):
                self.assertTrue((d / rel).exists(), rel)
            self.assertFalse((d / "plan.demo.json").exists())
            again = subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "new_project.py"), str(d)], capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)  # refuses a non-empty folder
        finally:
            shutil.rmtree(d.parent)


@unittest.skipUnless(os.environ.get("DZ_SP_RENDER") == "1", "set DZ_SP_RENDER=1 to render the demo")
class RenderDemoTest(unittest.TestCase):
    def test_demo_renders(self):
        d = Path(tempfile.mkdtemp()) / "p"
        try:
            py = [sys.executable, "-I"]
            subprocess.run(py + [str(SKILL / "scripts" / "new_project.py"), str(d), "--demo"], check=True)
            subprocess.run(py + ["tools/make_layers.py", "."], cwd=d, check=True)
            subprocess.run(py + ["tools/make_fog.py", "public/layers"], cwd=d, check=True)
            subprocess.run(py + ["tools/check_plan.py", "."], cwd=d, check=True)
            npx = shutil.which("npx")
            subprocess.run([npx, "tsc", "--noEmit"], cwd=d, check=True)
            subprocess.run([npx, "remotion", "render", "Video", "out/draft.mp4", "--scale=0.25", "--frames=0-59"], cwd=d, check=True)
            self.assertGreater((d / "out" / "draft.mp4").stat().st_size, 10_000)
        finally:
            shutil.rmtree(d.parent)


if __name__ == "__main__":
    unittest.main()
