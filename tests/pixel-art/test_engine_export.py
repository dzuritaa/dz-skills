"""Engine export: Godot 4 / Unity 6 resources generated from an exported sheet.json.

Engine runs are opt-in by availability: Godot tests need `godot` 4.x on PATH; rendering checks
also need DZ_ENGINE_RENDER=1 (a display and GPU); Unity tests need DZ_UNITY=<editor binary>.
"""
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills" / "dz-pixel-art" / "scripts" / "engine_export.py"
ENGINE = Path(__file__).resolve().parent / "engine"
ARTIFACTS = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPT.parent))
from engine_export import export  # noqa: E402


def png(width, height):
    """A transparent RGBA PNG written with the standard library."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + b"\x00" * 4 * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def write_sheet(folder, count=4, columns=2, size=(8, 6), pad=1, tags=(), usage="sprite",
                durations=None, pivots=None):
    """Atlas laid out like pixel_art.export_asset: pad around and between equal cells."""
    w, h = size
    rows = -(-count // columns)
    width, height = columns * w + (columns + 1) * pad, rows * h + (rows + 1) * pad
    frames = []
    for i in range(count):
        x, y = pad + (i % columns) * (w + pad), pad + (i // columns) * (h + pad)
        frames.append({"filename": f"f{i}", "frame": {"x": x, "y": y, "w": w, "h": h},
                       "duration": (durations or [100 + 10 * i for i in range(count)])[i],
                       "pivot": (pivots or [[w // 2, h - 1]] * count)[i], "rotated": False, "trimmed": False,
                       "sourceSize": {"w": w, "h": h}, "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}})
    manifest = {"frames": frames, "meta": {"app": "dz-pixel-art", "version": 2, "image": "sheet.png",
                                           "size": {"w": width, "h": height}, "frameTags": list(tags),
                                           "usage": usage, "palette": ["#000000"], "future_field": True}}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "sheet.png").write_bytes(png(width, height))
    (folder / "sheet.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder / "sheet.json"


def tag(name, start, end, direction="forward", loop=True):
    return {"name": name, "from": start, "to": end, "direction": direction, "loop": loop}


def godot_animations(text):
    """{name: (loop, speed, [(duration, frame)])} parsed from a generated SpriteFrames .tres."""
    result = {}
    for frames, loop, name, speed in re.findall(
            r'\{\n"frames": \[(.*?)\],\n"loop": (true|false),\n"name": &"([^"]+)",\n"speed": ([\d.]+)\n\}', text, re.S):
        entries = re.findall(r'"duration": ([\d.]+),\n"texture": SubResource\("AtlasTexture_([^"]+)"\)', frames)
        result[name] = (loop == "true", float(speed), [(float(d), f) for d, f in entries])
    return result


def godot_regions(text):
    return {name: tuple(map(int, rect.split(", "))) for name, rect in re.findall(
        r'\[sub_resource type="AtlasTexture" id="AtlasTexture_([^"]+)"\]\natlas = ExtResource\("1_sheet"\)\n'
        r'region = Rect2\(([^)]*)\)', text)}


def run_cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


class EngineExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_godot_sprite_frames_expand_direction_keep_loop_and_exact_ms(self):
        manifest = write_sheet(self.root / "hero", tags=[
            tag("fwd", 0, 3), tag("rev", 1, 3, "reverse"), tag("pp", 0, 3, "pingpong", loop=False)])
        result = export(manifest, "godot")
        out = self.root / "hero" / "godot"
        text = (out / "hero.sprite_frames.tres").read_text()
        anims = godot_animations(text)
        self.assertEqual(set(anims), {"fwd", "rev", "pp"})
        self.assertEqual([f for _, f in anims["fwd"][2]], ["f0", "f1", "f2", "f3"])
        self.assertEqual([f for _, f in anims["rev"][2]], ["f3", "f2", "f1"])
        self.assertEqual([f for _, f in anims["pp"][2]], ["f0", "f1", "f2", "f3", "f2", "f1"])
        self.assertEqual((anims["fwd"][0], anims["pp"][0]), (True, False))
        for loop, speed, frames in anims.values():  # seconds = duration / speed
            self.assertEqual(speed, 1.0)
            self.assertTrue(all(round(d * 1000) == 100 + 10 * int(f[1:]) for d, f in frames))
        self.assertIn('"duration": 0.13,', text)
        self.assertEqual(godot_regions(text)["f3"], (10, 8, 8, 6))
        self.assertIn('path="sheet.png"', text)
        self.assertEqual((out / "sheet.png").read_bytes(), (self.root / "hero" / "sheet.png").read_bytes())
        self.assertEqual(result["animations"]["pp"], {"frames": 6, "loop": False})

    def test_untagged_sheet_plays_every_frame_once_as_default(self):
        export(write_sheet(self.root / "icons"), "godot")
        anims = godot_animations((self.root / "icons" / "godot" / "icons.sprite_frames.tres").read_text())
        self.assertEqual(list(anims), ["default"])
        self.assertEqual((anims["default"][0], len(anims["default"][2])), (False, 4))

    def test_godot_scene_puts_pivot_on_origin_with_nearest_filter(self):
        export(write_sheet(self.root / "slime", size=(32, 20), pivots=[[16, 19]] * 4), "godot")
        scene = (self.root / "slime" / "godot" / "slime.tscn").read_text()
        for line in ('[node name="slime" type="AnimatedSprite2D"]', "texture_filter = 1", "centered = false",
                     "offset = Vector2(-16, -19)", 'path="slime.sprite_frames.tres"'):
            self.assertIn(line, scene)

    def test_changing_pivots_are_reported(self):
        manifest = write_sheet(self.root / "a", count=2, pivots=[[4, 5], [5, 5]])
        self.assertEqual(export(manifest, "godot", dry_run=True)["warnings"][0][:24], "frames use 2 different p")
        self.assertEqual(export(write_sheet(self.root / "b"), "godot", dry_run=True)["warnings"], [])

    def test_godot_atlas_textures_per_frame(self):
        export(write_sheet(self.root / "items", count=3, columns=3), "godot", atlas_textures=True)
        text = (self.root / "items" / "godot" / "frames" / "f2.tres").read_text()
        self.assertIn('[gd_resource type="AtlasTexture" format=3]', text)
        self.assertIn('path="../sheet.png"', text)
        self.assertIn("region = Rect2(19, 1, 8, 6)", text)

    def test_godot_tileset_matches_grid_margin_and_separation(self):
        for pad in (0, 1, 2):
            with self.subTest(pad=pad):
                folder = self.root / f"tiles{pad}"
                result = export(write_sheet(folder, count=5, columns=3, size=(16, 16), pad=pad, usage="tile"), "godot")
                text = (folder / "godot" / f"tiles{pad}.tileset.tres").read_text()
                self.assertIn(f"margins = Vector2i({pad}, {pad})", text)
                self.assertIn(f"separation = Vector2i({pad}, {pad})", text)
                self.assertIn("texture_region_size = Vector2i(16, 16)", text)
                self.assertIn("tile_size = Vector2i(16, 16)", text)
                self.assertIn('1:1/0/custom_data_0 = "f4"', text)
                self.assertEqual(result["tiles"]["f4"], [1, 1])
                self.assertFalse((folder / "godot" / f"tiles{pad}.tscn").exists())

    def test_tiles_must_share_a_regular_grid(self):
        manifest = write_sheet(self.root / "t", count=3, columns=3, usage="tile")
        data = json.loads(manifest.read_text())
        data["frames"][2]["frame"]["x"] += 1
        manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "regular column grid"):
            export(manifest, "godot", dry_run=True)

    def test_unity_meta_uses_bottom_left_rects_and_normalized_pivots(self):
        manifest = write_sheet(self.root / "hero", size=(8, 6), pivots=[[2, 6], [4, 3], [0, 0], [8, 6]],
                               tags=[tag("idle", 0, 1)])
        result = export(manifest, "unity", ppu=16)
        meta = (self.root / "hero" / "unity" / "sheet.png.meta").read_text()
        self.assertRegex(meta, r"^fileFormatVersion: 2\nguid: [0-9a-f]{32}\n")
        for line in ("spriteMode: 2", "filterMode: 0", "textureCompression: 0", "enableMipMap: 0",
                     "spritePixelsToUnits: 16", "textureType: 8", "spriteMeshType: 0"):
            self.assertIn(line, meta)
        blocks = re.findall(r"name: (f\d)\n      rect:\n.*?x: (\d+)\n.*?y: (\d+)\n.*?pivot: \{x: ([\d.]+), y: ([\d.]+)\}",
                            meta, re.S)
        # atlas 19x15: f0 at top-left (1,1) -> Unity y = 15 - 1 - 6 = 8; f2 at (1,8) -> y = 1
        self.assertEqual(blocks[0], ("f0", "1", "8", "0.25", "0"))
        self.assertEqual(blocks[1], ("f1", "10", "8", "0.5", "0.5"))
        self.assertEqual(blocks[2], ("f2", "1", "1", "0", "1"))
        self.assertEqual(blocks[3], ("f3", "10", "1", "1", "0"))
        self.assertEqual(result["clips"], ["hero_idle"])
        guid = result["guid"]
        self.assertEqual(export(manifest, "unity", ppu=16, overwrite=True)["guid"], guid)  # references survive

    def test_unity_tiles_use_centre_pivots_and_no_clips(self):
        export(write_sheet(self.root / "t", usage="tile", tags=[tag("x", 0, 1)]), "unity", ppu=16)
        meta = (self.root / "t" / "unity" / "sheet.png.meta").read_text()
        self.assertEqual(meta.count("pivot: {x: 0.5, y: 0.5}"), 4)
        self.assertEqual(list((self.root / "t" / "unity").glob("*.anim")), [])

    def test_unity_clip_keys_hold_last_frame_and_loop_flag(self):
        manifest = write_sheet(self.root / "hero", durations=[100, 50, 1, 30],
                               tags=[tag("run", 0, 1), tag("hit", 1, 2, loop=False), tag("back", 0, 1, "reverse")])
        export(manifest, "unity", ppu=32)
        run = (self.root / "hero" / "unity" / "hero_run.anim").read_text()
        self.assertEqual(re.findall(r"- time: ([\d.]+)", run), ["0", "0.1", "0.149"])  # hold key ends at 150 ms
        self.assertIn("m_StopTime: 0.15\n", run)
        self.assertIn("m_LoopTime: 1\n", run)
        self.assertIn("m_SampleRate: 1000\n", run)
        self.assertIn("m_Name: hero_run\n", run)
        hit = (self.root / "hero" / "unity" / "hero_hit.anim").read_text()
        self.assertEqual(re.findall(r"- time: ([\d.]+)", hit), ["0", "0.05"])  # 1 ms last frame: no hold key
        self.assertIn("m_StopTime: 0.051\n", hit)
        self.assertIn("m_LoopTime: 0\n", hit)
        ids = dict(re.findall(r"^      (f\d): (\d+)$", (self.root / "hero" / "unity" / "sheet.png.meta").read_text(), re.M))
        back = (self.root / "hero" / "unity" / "hero_back.anim").read_text()
        self.assertEqual(re.findall(r"- time: ([\d.]+)", back), ["0", "0.05", "0.149"])
        self.assertEqual(re.findall(r"value: \{fileID: (\d+)", back), [ids["f1"], ids["f0"], ids["f0"]])

    def test_engine_specific_options_are_checked(self):
        manifest = write_sheet(self.root / "a")
        for kwargs, message in [({"engine": "unity"}, "requires --ppu"), ({"engine": "unity", "ppu": 0}, "--ppu"),
                                ({"engine": "godot", "ppu": 16}, "unity only"),
                                ({"engine": "unity", "ppu": 16, "atlas_textures": True}, "godot only"),
                                ({"engine": "godot", "name": "bad name"}, "portable")]:
            with self.subTest(kwargs=kwargs):
                with self.assertRaisesRegex(ValueError, message):
                    export(manifest, dry_run=True, **kwargs)

    def test_cli_reports_engine_option_mistakes_as_usage_errors(self):
        manifest = write_sheet(self.root / "a")
        for arguments, message in [(("unity", manifest), "requires --ppu"),
                                   (("godot", manifest, "--ppu", "16"), "unity only"),
                                   (("unity", manifest, "--ppu", "16", "--atlas-textures"), "godot only")]:
            with self.subTest(arguments=arguments[0]):
                result = run_cli(*arguments)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)

    def test_output_next_to_sheet_does_not_copy_the_atlas(self):
        manifest = write_sheet(self.root / "a")
        result = export(manifest, "godot", out=self.root / "a")
        self.assertEqual(sorted(Path(p).name for p in result["artifacts"]), ["a.sprite_frames.tres", "a.tscn"])

    def test_dry_run_overwrite_and_unsafe_targets(self):
        manifest = write_sheet(self.root / "a")
        out = self.root / "a" / "godot"
        planned = run_cli("godot", manifest, "--dry-run")
        self.assertEqual(planned.returncode, 0, planned.stderr)
        self.assertEqual(len(json.loads(planned.stdout)["artifacts"]), 3)
        self.assertFalse(out.exists())
        self.assertEqual(run_cli("godot", manifest).returncode, 0)
        again = run_cli("godot", manifest)
        self.assertEqual(again.returncode, 1)
        self.assertIn("use --overwrite", again.stderr)
        unrelated = out / "notes.txt"
        unrelated.write_text("keep")
        self.assertEqual(run_cli("godot", manifest, "--overwrite").returncode, 0)
        self.assertEqual(unrelated.read_text(), "keep")
        (self.root / "file").write_text("x")
        self.assertIn("not a directory", run_cli("godot", manifest, "--out", self.root / "file").stderr)
        if hasattr(os, "symlink"):
            outside = self.root / "outside"
            outside.mkdir()
            try:
                (out / "a.tscn").unlink()
                (out / "a.tscn").symlink_to(outside / "victim")
                (self.root / "b").mkdir()
                (self.root / "b" / "frames").symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest("symlinks unavailable")
            linked = run_cli("godot", manifest, "--overwrite")
            self.assertEqual(linked.returncode, 1)
            self.assertIn("symlink", linked.stderr)
            nested = run_cli("godot", manifest, "--out", self.root / "b", "--atlas-textures")
            self.assertEqual(nested.returncode, 1)
            self.assertIn("not a plain directory", nested.stderr)
            self.assertEqual(list(outside.iterdir()), [])

    def test_malformed_manifests_fail_cleanly(self):
        def change(path, value):
            def apply(data):
                target = data
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
            return apply
        cases = {
            "frames missing": change(["frames"], None),
            "no frames": change(["frames"], []),
            "image escapes": change(["meta", "image"], "../sheet.png"),
            "image missing": change(["meta", "image"], "other.png"),
            "size mismatch": change(["meta", "size"], {"w": 1, "h": 1}),
            "usage": change(["meta", "usage"], "background"),
            "rotated": change(["frames", 0, "rotated"], True),
            "zero duration": change(["frames", 0, "duration"], 0),
            "float x": change(["frames", 0, "frame", "x"], 1.0),
            "outside atlas": change(["frames", 0, "frame", "w"], 99),
            "pivot outside": change(["frames", 0, "pivot"], [9, 0]),
            "duplicate name": change(["frames", 1, "filename"], "F0"),
            "unsafe name": change(["frames", 0, "filename"], "../x"),
            "tag range": change(["meta", "frameTags"], [tag("a", 2, 9)]),
            "tag direction": change(["meta", "frameTags"], [tag("a", 0, 1, "sideways")]),
            "tag loop": change(["meta", "frameTags"], [dict(tag("a", 0, 1), loop=1)]),
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                manifest = write_sheet(self.root / label.replace(" ", "_"))
                data = json.loads(manifest.read_text())
                mutate(data)
                manifest.write_text(json.dumps(data))
                result = run_cli("godot", manifest, "--dry-run")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)
                self.assertTrue(result.stderr.startswith("Error exporting"))
        broken = self.root / "broken.json"
        broken.write_text("{not json")
        self.assertEqual(run_cli("godot", broken).returncode, 1)
        self.assertEqual(run_cli("unreal", broken).returncode, 2)

    def test_reads_a_current_pixel_art_export(self):
        from pixel_art import Sprite, export_asset  # the real exporter, not a hand-made fixture
        sprite = Sprite(8, 8, palette=["#181425", "#63c74d"], max_colors=2, pivot=(4, 7))
        sprite.new_frame("idle_0", 80).rect(2, 2, 5, 6, "#63c74d")
        sprite.new_frame("idle_1", 120, copy=True).pixel(4, 3, "#181425")
        sprite.tag("idle", 0, 1, direction="pingpong")
        export_asset(sprite.project, self.root / "blob", scale=2)
        result = export(self.root / "blob" / "sheet.json", "godot")
        self.assertEqual(result["animations"], {"idle": {"frames": 2, "loop": True}})
        self.assertEqual(result["node"]["offset"], [-4, -7])
        self.assertEqual(export(self.root / "blob" / "sheet.json", "unity", ppu=8)["clips"], ["blob_idle"])


def engine_assets(root):
    """Review artifacts plus two variants: reverse/pingpong tags, and an untagged icon sheet."""
    sources = root / "src"
    for name in ("character", "attack", "slime", "tiles"):
        shutil.copytree(ARTIFACTS / name, sources / name, ignore=lambda d, files: [
            f for f in files if f not in ("sheet.json", "sheet.png")])
    for name, base, change in [
            ("slimedirs", "slime", lambda meta: meta.update(frameTags=[
                tag("bob_rev", 0, 3, "reverse"), tag("bob_pp", 0, 3, "pingpong", False), tag("pp_loop", 1, 3, "pingpong")])),
            ("icons", "tiles", lambda meta: meta.update(usage="sprite"))]:
        (sources / name).mkdir()
        data = json.loads((ARTIFACTS / base / "sheet.json").read_text())
        change(data["meta"])
        (sources / name / "sheet.json").write_text(json.dumps(data))
        shutil.copy(ARTIFACTS / base / "sheet.png", sources / name / "sheet.png")
    return sorted(sources.iterdir())


GODOT = shutil.which("godot")


def godot_version():
    try:
        return subprocess.run([GODOT, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


@unittest.skipUnless(GODOT and godot_version().startswith("4."), "Godot 4 binary 'godot' not on PATH")
class GodotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.project = Path(cls.temp.name) / "project"
        for source in engine_assets(Path(cls.temp.name)):
            export(source / "sheet.json", "godot", out=cls.project / "art" / source.name, atlas_textures=True)
            shutil.copy(source / "sheet.json", cls.project / "art" / source.name / "sheet.json")
        for script in ("godot_check.gd", "godot_render.gd"):
            shutil.copy(ENGINE / script, cls.project / script)
        (cls.project / "project.godot").write_text(  # pixel-art game display settings, no global filter
            'config_version=5\n\n[application]\n\nconfig/name="dz-pixel-art engine check"\n'
            'config/features=PackedStringArray("4.7", "Forward Plus")\n\n[display]\n\n'
            "window/size/viewport_width=1280\nwindow/size/viewport_height=720\n"
            'window/stretch/mode="canvas_items"\nwindow/stretch/aspect="expand"\n')
        imported = cls.godot("--headless", "--import")
        assert imported.returncode == 0, imported.stdout + imported.stderr

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def godot(cls, *args):
        return subprocess.run([GODOT, "--path", str(cls.project), *args], capture_output=True, text=True, timeout=300)

    def report(self, run):
        lines = [line for line in run.stdout.splitlines() if line.startswith("{")]
        self.assertTrue(lines, run.stdout + run.stderr)
        report = json.loads(lines[-1])
        self.assertEqual(report["failures"], [])
        self.assertTrue(report["ok"] and run.returncode == 0)
        return report

    def test_resources_import_and_play_with_exact_timing(self):
        report = self.report(self.godot("--headless", "--fixed-fps", "1000", "-s", "res://godot_check.gd"))
        self.assertGreater(report["checks"], 300)

    @unittest.skipUnless(os.environ.get("DZ_ENGINE_RENDER") == "1", "set DZ_ENGINE_RENDER=1 with a display and GPU")
    def test_rendered_pixels_match_the_atlas(self):
        report = self.report(self.godot("--rendering-driver", "vulkan", "--resolution", "1280x720",
                                         "-s", "res://godot_render.gd"))
        self.assertTrue(report["exact_compare"], report)


UNITY = os.environ.get("DZ_UNITY")


@unittest.skipUnless(UNITY and Path(UNITY).is_file(), "set DZ_UNITY to a Unity 6 editor binary")
class UnityTests(unittest.TestCase):
    def test_import_slices_clips_and_pixels(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            created = subprocess.run([UNITY, "-batchmode", "-nographics", "-quit", "-createProject", str(project),
                                      "-logFile", str(Path(temp) / "create.log")], capture_output=True, timeout=1200)
            self.assertEqual(created.returncode, 0, "Unity could not create a project (license?)")
            for source in engine_assets(Path(temp)):
                export(source / "sheet.json", "unity", out=project / "Assets" / "Art" / source.name, ppu=16)
                shutil.copy(source / "sheet.json", project / "Assets" / "Art" / source.name / "sheet.json")
            (project / "Assets" / "Editor").mkdir()
            shutil.copy(ENGINE / "UnityCheck.cs", project / "Assets" / "Editor" / "UnityCheck.cs")
            result = Path(temp) / "result.json"
            graphics = [] if os.environ.get("DZ_ENGINE_RENDER") == "1" else ["-nographics"]
            subprocess.run([UNITY, "-batchmode", *graphics, "-quit", "-projectPath", str(project),
                            "-executeMethod", "UnityCheck.Run", "-dzResult", str(result), "-dzPpu", "16",
                            "-logFile", str(Path(temp) / "check.log")], capture_output=True, timeout=1200)
            self.assertTrue(result.exists(), (Path(temp) / "check.log").read_text(errors="replace")[-3000:])
            report = json.loads(result.read_text())
            self.assertEqual(report["failures"], [])
            self.assertEqual(report["rendered"], not graphics)


if __name__ == "__main__":
    unittest.main()
