"""Behavioral checks for editable sources and lossless game-asset delivery."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "dz-pixel-art" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from pixel_art import (ATLAS_VERSION, BITMAP_ALPHABET, Sprite, color_and_gray, export_asset, image_equal, mix, pixels,
                       render_named, render_project, review_layout, review_parameters, review_sheet, save_source,
                       scene, tile_map)
from validate_asset import validate


def sample():
    sprite = Sprite(8, 8, palette=["#181425", "#63c74d", "#ffffff"], max_colors=3, pivot=(4, 7))
    sprite.new_frame("idle_0", 80).rect(2, 2, 5, 6, "#63c74d")
    sprite.layer("face").pixel(4, 3, "#181425")
    sprite.new_frame("idle_1", 120, copy=True).pixel(4, 3, "#ffffff")
    sprite.tag("idle", 0, 1)
    return sprite


class PixelArtTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def export(self, sprite=None, **kwargs):
        target = self.root / "asset"
        export_asset((sprite or sample()).project, target, **kwargs)
        return target

    def test_lossless_layers_clear_and_intentional_thin_detail(self):
        sprite = Sprite(8, 8, max_colors=3)
        sprite.new_frame("antenna").rect(1, 4, 6, 6, "#63c74d")
        sprite.layer("detail").line(3, 0, 3, 3, "#ffffff").pixel(3, 0, None)
        image = render_project(sprite.project)[0]
        self.assertEqual(image.getpixel((3, 0))[3], 0)
        self.assertEqual(image.getpixel((3, 1)), (255, 255, 255, 255))
        self.assertEqual(image.getpixel((3, 3)), (255, 255, 255, 255))
        self.assertEqual(image.getpixel((3, 4)), (99, 199, 77, 255))

    def test_rejects_clipping_fractional_geometry_and_palette_violations(self):
        mutations = [lambda s: s.pixel(8, 0, "#ffffff"),
                     lambda s: s.pixel(-1, 0, "#ffffff"),
                     lambda s: s.pixel(1.5, 0, "#ffffff"),
                     lambda s: s.pixel(1, 1, "#ff0000")]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                sprite = sample()
                mutate(sprite)
                with self.assertRaises(ValueError):
                    render_project(sprite.project)

    def test_color_budget_is_across_the_whole_animation(self):
        sprite = Sprite(2, 2, max_colors=1)
        sprite.new_frame("a").pixel(0, 0, "#ffffff")
        sprite.new_frame("b").pixel(0, 0, "#000000")
        with self.assertRaisesRegex(ValueError, "budget"):
            render_project(sprite.project)

    def test_frame_copy_and_reselection_preserve_independent_layers(self):
        sprite = sample()
        sprite.frame(0).layer("face").pixel(4, 3, "#63c74d")
        images = render_project(sprite.project)
        self.assertEqual(images[0].getpixel((4, 3))[:3], (99, 199, 77))
        self.assertEqual(images[1].getpixel((4, 3))[:3], (255, 255, 255))
        with self.assertRaises(ValueError):
            sprite.frame(2)

    def test_binary_alpha_and_explicit_rgba(self):
        sprite = Sprite(2, 2)
        sprite.new_frame("a").pixel(0, 0, "#ff000080")
        with self.assertRaisesRegex(ValueError, "binary alpha"):
            render_project(sprite.project)
        sprite.project["alpha_mode"] = "rgba"
        self.assertEqual(render_project(sprite.project)[0].getpixel((0, 0))[3], 128)

    def test_import_preserves_native_pixels_and_source_replay(self):
        original = Image.new("RGBA", (8, 8))
        original.putpixel((2, 3), (255, 0, 0, 128))
        original.putpixel((6, 5), (0, 255, 0, 255))
        original.save(self.root / "original.png")
        sprite = Sprite(8, 8, alpha_mode="rgba")
        sprite.new_frame("imported").import_png(self.root / "original.png")
        source = self.root / "editable.json"
        save_source(sprite.project, source)
        self.assertTrue(image_equal(original, render_project(json.loads(source.read_text()))[0]))
        other = Sprite(4, 4)
        other.new_frame("wrong_size")
        with self.assertRaisesRegex(ValueError, "native cell"):
            other.import_png(self.root / "original.png")

    def test_export_is_reproducible(self):
        for name in ("a", "b"):
            export_asset(sample().project, self.root / name, gif=True, gif_tag="idle")
        first = {p.name: p.read_bytes() for p in (self.root / "a").iterdir()}
        second = {p.name: p.read_bytes() for p in (self.root / "b").iterdir()}
        self.assertEqual(first, second)
        self.assertTrue(validate(self.root / "a" / "sheet.json")["ok"])

    def test_dry_run_writes_nothing(self):
        result = export_asset(sample().project, self.root / "dry", gif=True, gif_tag="idle", dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertFalse((self.root / "dry").exists())

    def test_overwrite_requires_opt_in_and_preserves_unrelated_files(self):
        target = self.export()
        (target / "notes.txt").write_text("keep")
        with self.assertRaisesRegex(ValueError, "already exist"):
            export_asset(sample().project, target)
        export_asset(sample().project, target, overwrite=True)
        self.assertEqual((target / "notes.txt").read_text(), "keep")

    def test_invalid_gif_timing_leaves_no_partial_outputs(self):
        sprite = sample()
        sprite.project["frames"][0]["duration_ms"] = 83
        with self.assertRaisesRegex(ValueError, "multiples of 10"):
            self.export(sprite, gif=True)
        self.assertFalse((self.root / "asset").exists())
        target = self.export(sprite)
        self.assertTrue(validate(target / "sheet.json")["ok"])

    def test_gif_preserves_transparency_variable_timing_and_reverse(self):
        sprite = sample()
        sprite.project["tags"][0]["direction"] = "reverse"
        target = self.export(sprite, gif=True, gif_tag="idle")
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"], report)
        with Image.open(target / "animation.gif") as image:
            self.assertEqual(image.info["duration"], 120)
            self.assertEqual(image.convert("RGBA").getpixel((0, 0))[3], 0)
            self.assertEqual(image.convert("RGBA").getpixel((16, 12))[:3], (255, 255, 255))

    def test_gif_one_shot_pingpong_and_identical_frame_holds(self):
        sprite = sample()
        sprite.new_frame("hold", 80, copy=True)
        sprite.project["tags"] = []
        sprite.tag("attack", 0, 2, direction="pingpong", loop=False)
        target = self.export(sprite, gif=True, gif_tag="attack")
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"], report)
        with Image.open(target / "animation.gif") as gif:
            self.assertNotIn("loop", gif.info)

    def test_gif_rgba_requires_background_and_preserves_composite(self):
        sprite = Sprite(4, 4, alpha_mode="rgba")
        sprite.new_frame("glow", 100).pixel(1, 1, "#ff000080")
        with self.assertRaisesRegex(ValueError, "background"):
            self.export(sprite, gif=True)
        target = self.export(sprite, gif=True, gif_background="#000000")
        self.assertTrue(validate(target / "sheet.json")["ok"])

    def test_blank_gif_is_valid_and_wrong_encoded_timing_is_detected(self):
        sprite = Sprite(4, 4)
        sprite.new_frame("blank", 100)
        target = self.export(sprite, gif=True)
        self.assertTrue(validate(target / "sheet.json")["ok"])
        with Image.open(target / "animation.gif") as original:
            altered = original.copy()
        altered.save(target / "animation.gif", duration=200)
        report = validate(target / "sheet.json")
        self.assertFalse(report["ok"])
        self.assertIn("duration", report["errors"][0])

    def test_per_frame_pivot_is_preserved_and_flagged_for_review(self):
        sprite = sample()
        sprite.project["frames"][1]["pivot"] = [3, 7]
        target = self.export(sprite)
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"])
        flag = next(flag for flag in report["review_flags"] if flag["kind"] == "changing_pivots")
        self.assertEqual(flag["frames_by_pivot"], {"4,7": [0], "3,7": [1]})
        self.assertIn("pivots", flag["action"])

    def test_validator_catches_corrupted_atlas(self):
        target = self.export()
        with Image.open(target / "sheet.png") as source:
            corrupted = source.convert("RGBA")
        corrupted.putpixel((3, 3), (255, 0, 0, 255))
        corrupted.save(target / "sheet.png")
        report = validate(target / "sheet.json")
        self.assertFalse(report["ok"])
        self.assertIn("pixels differ", report["errors"][0])

    def test_validator_catches_bad_timing_pivot_bounds_and_overlap(self):
        target = self.export()
        original = json.loads((target / "sheet.json").read_text())
        mutations = [lambda d: d["frames"][0].update(duration=999),
                     lambda d: d["frames"][0].update(pivot=[3, 7]),
                     lambda d: d["frames"][0]["frame"].update(x=999),
                     lambda d: d["frames"][1].update(frame=copy.deepcopy(d["frames"][0]["frame"]))]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                broken = copy.deepcopy(original)
                mutate(broken)
                (target / "sheet.json").write_text(json.dumps(broken))
                self.assertFalse(validate(target / "sheet.json")["ok"])

    def test_validator_catches_pixel_outside_cells_and_wrong_display(self):
        target = self.export()
        with Image.open(target / "sheet.png") as opened:
            image = opened.convert("RGBA")
        image.putpixel((0, 0), (255, 255, 255, 255))
        image.save(target / "sheet.png")
        self.assertIn("outside declared", validate(target / "sheet.json")["errors"][0])
        export_asset(sample().project, target, overwrite=True)
        Image.new("RGBA", (32, 32)).save(target / "display.png")
        self.assertIn("enlargement", validate(target / "sheet.json")["errors"][0])

    def test_review_flags_do_not_erase_or_reject_intentional_sparks(self):
        sprite = sample()
        sprite.pixel(0, 0, "#ffffff")
        target = self.export(sprite)
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"], report)
        self.assertTrue(any(f["kind"] == "isolated_pixels" for f in report["review_flags"]))
        with Image.open(target / "sheet.png") as image:
            self.assertEqual(image.getpixel((10, 1)), (255, 255, 255, 255))

    def test_gif_repeat_count_must_match_declared_loop_policy(self):
        for loop, forged in ((False, 1), (True, 1), (False, 0)):
            with self.subTest(loop=loop, forged=forged):
                sprite = sample()
                sprite.project["tags"][0]["loop"] = loop
                target = self.export(sprite, gif=True, gif_tag="idle", overwrite=True)
                self.assertTrue(validate(target / "sheet.json")["ok"])
                with Image.open(target / "animation.gif") as gif:
                    frames = [gif.copy() for _ in range(gif.n_frames) if gif.seek(_) is None]
                frames[0].save(target / "animation.gif", save_all=True, append_images=frames[1:],
                               duration=[80, 120], loop=forged, disposal=2)
                report = validate(target / "sheet.json")
                self.assertFalse(report["ok"])
                self.assertIn("loop", report["errors"][0].lower())

    def test_stale_or_replaced_preview_is_rejected(self):
        target = self.export()
        Image.new("RGBA", (1, 1), (255, 0, 0, 255)).save(target / "preview.png")
        self.assertIn("preview.png", validate(target / "sheet.json")["errors"][0])
        stale = sample()
        stale.frame(1).pixel(2, 2, "#ffffff")
        export_asset(stale.project, self.root / "other")
        (self.root / "other" / "preview.png").replace(target / "preview.png")
        self.assertIn("stale", validate(target / "sheet.json")["errors"][0])

    def test_components_propagate_edits_flip_and_layer_offsets(self):
        sprite = Sprite(8, 8, max_colors=4)
        sprite.component("arm", 3, 2).rect(0, 0, 2, 0, "#ff0000").pixel(0, 1, "#00ff00")
        sprite.new_frame("a").layer("body").use("arm", 0, 0).use("arm", 5, 4, flip_x=True)
        sprite.new_frame("b", copy=True).layer("body").offset(0, 1)
        self.assertNotIn("main", [layer["name"] for layer in sprite.project["frames"][0]["layers"]])
        a, b = render_project(sprite.project)
        self.assertEqual(a.getpixel((0, 1)), (0, 255, 0, 255))
        self.assertEqual(a.getpixel((7, 5)), (0, 255, 0, 255))  # mirrored inside its own box
        self.assertEqual(b.getpixel((0, 2)), (0, 255, 0, 255))  # whole layer moved 1px down
        self.assertEqual(b.getpixel((0, 0))[3], 0)
        sprite.component("arm", 3, 2).pixel(1, 1, "#0000ff")  # one edit updates every use
        a, b = render_project(sprite.project)
        self.assertEqual(a.getpixel((6, 5)), (0, 0, 255, 255))
        self.assertEqual(b.getpixel((1, 2)), (0, 0, 255, 255))
        restored = json.loads(json.dumps(sprite.project))
        self.assertTrue(all(image_equal(x, y) for x, y in zip(render_project(restored), (a, b))))

    def test_transforms_and_components_never_crop_visible_pixels(self):
        def build(mutate):
            sprite = Sprite(8, 8, max_colors=4)
            sprite.component("dot", 4, 4).pixel(2, 2, "#ff0000")
            sprite.new_frame("a").layer("fx")
            mutate(sprite)
            return render_project(sprite.project)[0]
        image = build(lambda s: s.use("dot", -2, -2))  # empty margin may leave the cell
        self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
        cases = {"leave": lambda s: s.use("dot", -3, 0),
                 "leave ": lambda s: s.pixel(7, 7, "#ff0000").offset(1, 0),
                 "Unknown component": lambda s: s.use("missing"),
                 "cycle": lambda s: s.component("loop", 2, 2).use("loop").layer("fx").use("loop")}
        for message, mutate in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message.strip()):
                    build(mutate)

    def test_recolor_and_palette_errors_name_frame_and_layer(self):
        sprite = Sprite(4, 4, palette=["#ff0000", "#0000ff"], max_colors=2)
        sprite.new_frame("idle").layer("cape").rect(0, 0, 3, 0, "#ff0000").recolor("#ff0000", "#0000ff")
        self.assertEqual(render_project(sprite.project)[0].getpixel((3, 0)), (0, 0, 255, 255))
        sprite.layer("gem").pixel(1, 2, "#00ff00")
        with self.assertRaisesRegex(ValueError, "Frame idle, layer gem: colors outside"):
            render_project(sprite.project)

    def test_v1_sources_without_components_still_render(self):
        legacy = copy.deepcopy(sample().project)
        legacy["format"] = "dz-pixel-art/v1"
        legacy.pop("components")
        self.assertTrue(all(image_equal(x, y) for x, y in
                            zip(render_project(legacy), render_project(sample().project))))

    def test_baseline_shift_is_flagged_not_rejected(self):
        sprite = Sprite(8, 8, max_colors=2, pivot=(4, 7))
        sprite.component("blob", 4, 3).rect(0, 0, 3, 2, "#ff0000")
        sprite.new_frame("stand").layer("body").use("blob", 2, 4)
        sprite.new_frame("sink", copy=True).layer("body").offset(0, 1)
        sprite.tag("idle", 0, 1)
        report = validate(self.export(sprite) / "sheet.json")
        self.assertTrue(report["ok"], report)
        flag = next(f for f in report["review_flags"] if f["kind"] == "baseline_shift")
        self.assertEqual(flag["lowest_row_minus_pivot"], {0: 0, 1: 1})

    def test_documented_authoring_example_runs_and_validates(self):
        doc = (SCRIPTS.parent / "references" / "validation-and-export.md").read_text(encoding="utf-8")
        code = doc.split("```python\n", 1)[1].split("```", 1)[0]
        os.environ["SKILL_DIR"] = str(SCRIPTS.parent)
        previous = Path.cwd()
        try:
            os.chdir(self.root)
            for _ in range(2):  # the real documented iteration must be safe to run again
                exec(compile(code, "validation-and-export.md", "exec"), {})
        finally:
            os.chdir(previous)
        report = validate(self.root / "art" / "pixel" / "slime" / "sheet.json")
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["review_flags"], [])

    def test_several_gif_tags_and_review_sheet_are_exported_and_checked(self):
        sprite = sample()
        sprite.new_frame("hit", 60, copy=True).pixel(2, 2, "#ffffff")
        sprite.tag("hurt", 2, 2, loop=False)
        target = self.export(sprite, gif=True, gif_tag=["idle", "hurt"])
        meta = json.loads((target / "sheet.json").read_text())["meta"]
        self.assertEqual([g["file"] for g in meta["gifs"]], ["animation-idle.gif", "animation-hurt.gif"])
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"], report)
        self.assertTrue(report["checks"]["review_matches_frames"])
        with Image.open(target / "review.png") as review:
            self.assertGreater(review.width, 0)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            export_asset(sprite.project, self.root / "dup", gif=True, gif_tag=["idle", "idle"])
        stale = sample()
        stale.frame(0).pixel(3, 3, "#ffffff")
        export_asset(stale.project, self.root / "stale")
        (self.root / "stale" / "review.png").replace(target / "review.png")
        self.assertIn("review.png", validate(target / "sheet.json")["errors"][0])

    def test_disguised_or_animated_files_are_rejected(self):
        target = self.export(gif=True, gif_tag="idle")
        with Image.open(target / "animation.gif") as gif:
            frames = []
            for n in range(gif.n_frames):
                gif.seek(n)
                frames.append(gif.convert("RGBA"))
        frames[0].save(target / "animation.gif", format="PNG", save_all=True, append_images=frames[1:],
                       duration=[80, 120], loop=0)  # APNG renamed .gif
        self.assertIn("Expected a GIF", validate(target / "sheet.json")["errors"][0])
        export_asset(sample().project, target, gif=True, gif_tag="idle", overwrite=True)
        with Image.open(target / "preview.png") as preview:
            first = preview.convert("RGBA")
        first.save(target / "preview.png", save_all=True,
                   append_images=[Image.new("RGBA", first.size, (255, 0, 0, 255))])
        self.assertIn("single-image PNG", validate(target / "sheet.json")["errors"][0])

    def test_semi_alpha_composite_must_respect_palette_before_export(self):
        sprite = Sprite(4, 4, palette=["#ff0000", "#0000ff80"], max_colors=2, alpha_mode="rgba")
        sprite.new_frame("mix").layer("a").rect(0, 0, 3, 3, "#ff0000")
        sprite.layer("b").pixel(1, 1, "#0000ff80")
        with self.assertRaisesRegex(ValueError, "Compositing semi-transparent"):
            export_asset(sprite.project, self.root / "mix")
        self.assertFalse((self.root / "mix").exists())
        unconstrained = Sprite(4, 4, max_colors=3, alpha_mode="rgba")
        unconstrained.new_frame("mix").layer("a").rect(0, 0, 3, 3, "#ff0000")
        unconstrained.layer("b").pixel(1, 1, "#0000ff80")
        self.assertTrue(validate(self.export(unconstrained) / "sheet.json")["ok"])

    def test_reexport_removes_stale_gifs_and_validator_flags_strays(self):
        sprite = sample()
        target = self.export(sprite, gif=True, gif_tag="idle")
        with self.assertRaisesRegex(ValueError, "animation.gif"):
            export_asset(sprite.project, target, gif=False, overwrite=False)
        result = export_asset(sprite.project, target, gif=False, overwrite=True)
        self.assertEqual(result["removed_stale"], ["animation.gif"])
        self.assertFalse((target / "animation.gif").exists())
        (target / "animation-old.gif").write_bytes(b"GIF89a")
        report = validate(target / "sheet.json")
        self.assertTrue(report["ok"])
        self.assertTrue(any(f["kind"] == "unreferenced_outputs" for f in report["review_flags"]))

    def test_unused_components_are_validated_too(self):
        broken = {"unknown": {"size": [2, 2], "commands": [{"op": "use", "component": "nope", "xy": [0, 0]}]},
                  "cycle": {"size": [2, 2], "commands": [{"op": "use", "component": "cycle", "xy": [0, 0]}]},
                  "outside": {"size": [2, 2], "commands": [{"op": "pixel", "xy": [5, 0], "color": "#ffffff"}]}}
        for name, component in broken.items():
            with self.subTest(name=name):
                project = copy.deepcopy(sample().project)
                project["components"] = {name: component}
                with self.assertRaises(ValueError):
                    render_project(project)

    def test_tag_and_frame_names_cannot_escape_or_collide(self):
        for bad in ("../../escaped", "walk/run", "walk\\run", "walk:run", ".hidden", "", "a" * 65):
            with self.subTest(name=bad):
                sprite = sample()
                sprite.project["tags"].append({"name": bad, "from": 0, "to": 1, "direction": "forward", "loop": True})
                with self.assertRaisesRegex(ValueError, "name"):
                    export_asset(sprite.project, self.root / "out", gif=True, gif_tag=["idle", bad])
                self.assertFalse((self.root / "out").exists())
        clash = sample()
        clash.tag("IDLE", 0, 1)
        with self.assertRaisesRegex(ValueError, "ignoring case"):
            render_project(clash.project)
        frames = sample()
        frames.project["frames"][1]["name"] = "IDLE_0"
        with self.assertRaisesRegex(ValueError, "ignoring case"):
            render_project(frames.project)

    def test_manifest_gif_names_are_exporter_owned(self):
        target = self.export(gif=True, gif_tag="idle")
        data = json.loads((target / "sheet.json").read_text())
        data["meta"]["gifs"][0]["file"] = "sub/animation.gif"
        (target / "sheet.json").write_text(json.dumps(data))
        self.assertIn("Unexpected GIF file name", validate(target / "sheet.json")["errors"][0])

    def test_corrupt_gif_is_a_structured_error_not_a_crash(self):
        target = self.export(gif=True, gif_tag="idle")
        data = (target / "animation.gif").read_bytes()
        validator = [sys.executable, str(SCRIPTS / "validate_asset.py"), str(target / "sheet.json")]
        for cut in range(14, len(data), max(1, len(data) // 40)):
            (target / "animation.gif").write_bytes(data[:cut])
            report = validate(target / "sheet.json")
            self.assertFalse(report["ok"], cut)
        result = subprocess.run(validator, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["ok"])
        self.assertNotIn("Traceback", result.stderr)

    def test_animated_import_needs_explicit_frame_and_nesting_is_capped(self):
        path = self.root / "anim.png"
        Image.new("RGBA", (8, 8), (255, 0, 0, 255)).save(
            path, save_all=True, append_images=[Image.new("RGBA", (8, 8), (0, 0, 255, 255))])
        sprite = Sprite(8, 8, max_colors=2)
        sprite.new_frame("a")
        with self.assertRaisesRegex(ValueError, "frame="):
            sprite.import_png(path)
        sprite.import_png(path, frame=1)
        self.assertEqual(render_project(sprite.project)[0].getpixel((0, 0)), (0, 0, 255, 255))
        deep = Sprite(4, 4, max_colors=1)
        deep.component("c0", 1, 1).pixel(0, 0, "#ffffff")
        for i in range(1, 40):
            deep.component(f"c{i}", 1, 1).use(f"c{i - 1}")
        deep.new_frame("a").layer("x").use("c39")
        with self.assertRaisesRegex(ValueError, "deeper than"):
            render_project(deep.project)

    def test_exports_never_write_through_links_or_leave_partial_outputs(self):
        outside = self.root / "outside.png"
        outside.write_bytes(b"keep")
        target = self.export()
        (target / "master.png").unlink()
        os.link(outside, target / "master.png")  # hardlink: replaced, external file untouched
        export_asset(sample().project, target, overwrite=True)
        self.assertEqual(outside.read_bytes(), b"keep")
        self.assertTrue(validate(target / "sheet.json")["ok"])
        notes = target / "notes.txt"
        notes.write_text("mine")
        (target / "preview.png").unlink()
        (target / "preview.png").symlink_to(notes)
        before = {p.name: p.read_bytes() for p in target.iterdir() if p.is_file() and not p.is_symlink()}
        with self.assertRaisesRegex(ValueError, "symlink"):
            export_asset(sample().project, target, overwrite=True)
        (target / "preview.png").unlink()
        (target / "dangling.gif").symlink_to(self.root / "missing")
        (target / "sheet.json").unlink()
        (target / "sheet.json").mkdir()
        with self.assertRaisesRegex(ValueError, "not a regular file"):
            export_asset(sample().project, target, overwrite=True)
        after = {p.name: p.read_bytes() for p in target.iterdir() if p.is_file() and not p.is_symlink()}
        self.assertEqual({k: v for k, v in after.items() if k in before}, {k: v for k, v in before.items() if k in after})
        self.assertEqual(notes.read_text(), "mine")
        self.assertFalse(any(p.name.endswith(".tmp") for p in target.iterdir()))

    def test_validator_confines_every_file_and_strict_gif_metadata(self):
        target = self.export(gif=True, gif_tag="idle")
        external = self.root / "external.png"
        (target / "master.png").replace(external)
        (target / "master.png").symlink_to(external)
        self.assertIn("escapes", validate(target / "sheet.json")["errors"][0])
        (target / "master.png").unlink()
        external.replace(target / "master.png")
        original = json.loads((target / "sheet.json").read_text())
        for mutate in (lambda g: g[0].update(loop=1), lambda g: g[0].update(indices=[True, 1]),
                       lambda g: g.append(dict(g[0]))):
            data = copy.deepcopy(original)
            mutate(data["meta"]["gifs"])
            (target / "sheet.json").write_text(json.dumps(data))
            self.assertFalse(validate(target / "sheet.json")["ok"])
        (target / "sheet.json").write_text(json.dumps(original))
        (target / "ANIMATION-old.GIF").write_bytes(b"GIF89a")
        (target / "animation-walk").mkdir()
        report = validate(target / "sheet.json")
        flag = next(f for f in report["review_flags"] if f["kind"] == "unreferenced_outputs")
        self.assertEqual(sorted(flag["files"]), ["ANIMATION-old.GIF", "animation-walk/"])
        (target / "animationNotes.gif").write_bytes(b"not ours")
        export_asset(sample().project, target, overwrite=True)
        self.assertTrue((target / "animationNotes.gif").exists())
        self.assertFalse((target / "ANIMATION-old.GIF").exists())

    def test_save_source_never_writes_through_links(self):
        outside = self.root / "outside.json"
        outside.write_text("keep")
        linked = self.root / "hard.json"
        os.link(outside, linked)
        save_source(sample().project, linked)
        self.assertEqual(outside.read_text(), "keep")
        self.assertEqual(json.loads(linked.read_text())["format"], "dz-pixel-art/v2")
        for target in (self.root / "soft.json", self.root / "dangling.json"):
            target.symlink_to(outside if target.name == "soft.json" else self.root / "nowhere.json")
            with self.assertRaisesRegex(ValueError, "symlink"):
                save_source(sample().project, target)
        self.assertEqual(outside.read_text(), "keep")
        self.assertFalse((self.root / "nowhere.json").exists())

    def test_case_variant_gifs_are_flagged_and_replaced(self):
        target = self.export(gif=True, gif_tag="idle")
        variant = target / "ANIMATION.GIF"
        if variant.exists():
            self.skipTest("case-insensitive file system")
        variant.write_bytes(b"corrupt")
        if not (target / "animation.gif").exists() or variant.read_bytes() == (target / "animation.gif").read_bytes():
            self.skipTest("case-insensitive file system")
        report = validate(target / "sheet.json")
        self.assertIn("ANIMATION.GIF", next(f for f in report["review_flags"] if f["kind"] == "unreferenced_outputs")["files"])
        result = export_asset(sample().project, target, gif=True, gif_tag="idle", overwrite=True)
        self.assertEqual(result["removed_stale"], ["ANIMATION.GIF"])
        self.assertEqual(validate(target / "sheet.json")["review_flags"], [])

    def test_atlas_booleans_must_be_false_not_falsey(self):
        target = self.export()
        original = json.loads((target / "sheet.json").read_text())
        for key, value in (("rotated", ""), ("trimmed", []), ("rotated", 0)):
            data = copy.deepcopy(original)
            data["frames"][0][key] = value
            (target / "sheet.json").write_text(json.dumps(data))
            self.assertIn("must be false", validate(target / "sheet.json")["errors"][0])

    def test_review_labels_fit_small_sprites_and_long_tags(self):
        sprite = sample()
        sprite.project["tags"][0]["name"] = "a_very_long_tag_name_for_the_review_header"
        target = self.export(sprite, scale=1)
        with Image.open(target / "review.png") as review:
            header = "a_very_long_tag_name_for_the_review_header loop forward 2f 200ms"
            self.assertGreaterEqual(review.width, 8 + 8 * len(header))
            self.assertGreaterEqual(review.width, 8 + 2 * (8 * len("1:120") + 8))
            labels = review.convert("RGBA").crop((0, review.height - 22, review.width, review.height))
            marks = [(x, y) for y in range(labels.height) for x in range(labels.width)
                     if labels.getpixel((x, y)) == (192, 203, 220, 255)]
            self.assertTrue(marks)
            self.assertEqual(max(y for _, y in marks) - min(y for _, y in marks) + 1, 10)
            # Each font dot occupies a full 2x2 block, including on tiny sprites.
            for x, y in marks:
                self.assertEqual(labels.getpixel((x ^ 1, y ^ 1)), (192, 203, 220, 255))
        self.assertTrue(validate(target / "sheet.json")["ok"])

    def test_atlas_numbers_must_be_real_integers(self):
        target = self.export()
        original = json.loads((target / "sheet.json").read_text())
        mutations = [lambda d: d["meta"]["size"].update(w=float(d["meta"]["size"]["w"])),
                     lambda d: d["frames"][0]["sourceSize"].update(w=8.0),
                     lambda d: d["frames"][0]["spriteSourceSize"].update(x=False),
                     lambda d: d["meta"].update(max_colors=3.0),
                     lambda d: d["meta"].update(version=float(ATLAS_VERSION))]
        for mutate in mutations:
            data = copy.deepcopy(original)
            mutate(data)
            (target / "sheet.json").write_text(json.dumps(data))
            self.assertFalse(validate(target / "sheet.json")["ok"])

    def test_ragged_bitmaps_reject_api_and_handwritten_source_with_location(self):
        sprite = Sprite(8, 8)
        sprite.new_frame("idle").layer("body")
        with self.assertRaisesRegex(ValueError, "Frame idle, layer body: bitmap row 1: expected length 3, actual 2"):
            sprite.bitmap(0, 0, ["aaa", "aa"], {"a": "#ffffff"})
        self.assertEqual(sprite.project["frames"][0]["layers"][0]["commands"], [])
        sprite.component("hand", 4, 4)
        with self.assertRaisesRegex(ValueError, "component hand: bitmap row 1: expected length 2, actual 3"):
            sprite.bitmap(0, 0, "aa\naaa", {"a": "#ffffff"})
        project = sample().project
        project["frames"][0]["layers"][0]["commands"] = [
            {"op": "bitmap", "xy": [0, 0], "rows": ["aaa", "aa"], "legend": {"a": "#ffffff"}}]
        source = self.root / "source.json"
        source.write_text(json.dumps(project))
        result = subprocess.run([sys.executable, str(SCRIPTS / "pixel_art.py"), "render", str(source),
                                 "--out", str(self.root / "bad")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Frame idle_0, layer main: bitmap row 1: expected length 3, actual 2", result.stderr)
        self.assertFalse((self.root / "bad").exists())

    def test_import_region_as_editable_bitmap_into_layer_or_component(self):
        sheet = Image.new("RGBA", (12, 8), (0, 0, 255, 255))
        cell = Image.new("RGBA", (4, 3))
        cell.putpixel((1, 1), (23, 45, 67, 128))
        cell.putpixel((2, 1), (200, 150, 100, 1))
        sheet.paste(cell, (5, 2))
        path = self.root / "sheet.png"
        sheet.save(path)
        sprite = Sprite(4, 3, alpha_mode="rgba")
        sprite.new_frame("cell").import_png(path, box=(5, 2, 9, 5))
        command = sprite.project["frames"][0]["layers"][0]["commands"][0]
        self.assertEqual(command["op"], "bitmap")
        self.assertEqual(len(command["rows"]), 3)
        self.assertTrue(all(len(row) == 4 for row in command["rows"]))
        self.assertEqual(set(command["legend"].values()), {"#172d4380", "#c8966401"})
        self.assertEqual(sprite.last_import, {"encoding": "bitmap", "colors": 2, "commands": 1})
        self.assertEqual(render_project(sprite.project)[0].tobytes(), cell.tobytes())
        export = self.export(sprite)
        self.assertTrue(validate(export / "sheet.json")["ok"])
        part = Sprite(8, 8, alpha_mode="rgba")
        part.component("cell", 4, 3).import_png(path, box=[5, 2, 9, 5])
        part.new_frame("placed").layer("art").use("cell", 2, 3)
        image = render_project(part.project)[0]
        self.assertEqual(image.crop((2, 3, 6, 6)).tobytes(), cell.tobytes())
        for box in ((-1, 0, 3, 3), (5, 2, 13, 5), (5, 2, 5, 5), (5.0, 2, 9, 5), (5, 2, 9)):
            with self.subTest(box=box), self.assertRaisesRegex(ValueError, "import box"):
                sprite.import_png(path, box=box)

    def test_import_many_colors_falls_back_visibly_and_losslessly(self):
        count = len(BITMAP_ALPHABET) + 1
        image = Image.new("RGBA", (count, 1))
        image.putdata([(i, 40, 90, 128) for i in range(count)])
        path = self.root / "many.png"
        image.save(path)
        sprite = Sprite(count, 1, alpha_mode="rgba", max_colors=count)
        sprite.new_frame("imported")
        with self.assertWarnsRegex(RuntimeWarning, "using lossless runs"):
            sprite.import_png(path)
        self.assertEqual(sprite.last_import, {"encoding": "runs", "colors": count, "commands": count})
        self.assertEqual(render_project(sprite.project)[0].tobytes(), image.tobytes())

    def test_review_default_keeps_a_tag_on_one_row_and_caps_small_sprites(self):
        # 7 frames of 56x40 fit one row at 3x; a larger zoom would split the action in two rows.
        wide = Sprite(56, 40)
        for i in range(7):
            wide.new_frame(f"f{i}").rect(8, 8, 40, 39, "#ffffff")
        wide.tag("attack", 0, 6, loop=False)
        project, images = wide.project, render_project(wide.project)
        review = review_parameters(project, images)
        _, chunks, size = review_layout(project, images, review["scale"], review["max_width"], review["label_scale"])
        self.assertEqual((review["scale"], len(chunks)), (3, 1))
        self.assertLessEqual(max(size), 1500)
        icon = Sprite(16, 16)
        icon.new_frame("coin").rect(4, 4, 11, 11, "#ffffff")
        self.assertEqual(review_parameters(icon.project, render_project(icon.project))["scale"], 8)

    def test_review_ground_adds_a_row_on_the_real_background_and_rebuilds(self):
        sprite = sample()
        plain = self.export(sprite)
        with Image.open(plain / "review.png") as image:
            plain_size = image.size
        slot = self.root / "slot"
        export_asset(sprite.project, slot, review_ground="#262b44")
        meta = json.loads((slot / "sheet.json").read_text())["meta"]
        self.assertEqual(meta["review"]["ground"], "#262b44")
        with Image.open(slot / "review.png") as image:
            review = image.convert("RGBA")
        self.assertGreater(review.height, plain_size[1])
        self.assertIn((0x26, 0x2b, 0x44, 255), set(pixels(review)))
        self.assertTrue(validate(slot / "sheet.json")["ok"])
        # Manifests exported before the option existed have no ground key and still validate.
        data = json.loads((plain / "sheet.json").read_text())
        del data["meta"]["review"]["ground"]
        (plain / "sheet.json").write_text(json.dumps(data))
        self.assertTrue(validate(plain / "sheet.json")["ok"])
        with self.assertRaisesRegex(ValueError, "opaque"):
            export_asset(sprite.project, self.root / "bad", review_ground="#262b4480")

    def test_review_labels_untagged_frames_by_name(self):
        icons = Sprite(16, 16)
        icons.new_frame("coin").rect(4, 4, 11, 11, "#ffffff")
        icons.new_frame("key").rect(6, 2, 9, 13, "#ffffff")
        images = render_project(icons.project)
        named = review_sheet(icons.project, images, 8)
        renamed = copy.deepcopy(icons.project)
        renamed["frames"][1]["name"] = "gem"
        self.assertFalse(image_equal(named, review_sheet(renamed, images, 8)))
        tagged = copy.deepcopy(icons.project)
        tagged["tags"] = [{"name": "all", "from": 0, "to": 1, "direction": "forward", "loop": True}]
        retagged = copy.deepcopy(tagged)
        retagged["frames"][1]["name"] = "gem"  # tagged frames are labelled index:ms, not by name
        self.assertTrue(image_equal(review_sheet(tagged, images, 8), review_sheet(retagged, images, 8)))

    def test_scene_helpers_place_by_pivot_sort_by_ground_row_and_flip(self):
        tiles = Sprite(4, 4, usage="tile")
        tiles.new_frame("grass").rect(0, 0, 3, 3, "#3e8948")
        tiles.new_frame("path").rect(0, 0, 3, 3, "#ead4aa")
        named = render_named(tiles.project)
        self.assertEqual(list(named), ["grass", "path"])
        ground = tile_map(named, ["gp", "pg"], {"g": "grass", "p": "path"})
        self.assertEqual((ground.size, ground.getpixel((5, 1)), ground.getpixel((1, 5))),
                         ((8, 8), (0xea, 0xd4, 0xaa, 255), (0xea, 0xd4, 0xaa, 255)))
        with self.assertRaisesRegex(ValueError, "row 0, column 1"):
            tile_map(named, ["g?"], {"g": "grass"})
        red = Image.new("RGBA", (2, 3), "#e43b44")
        blue = Image.new("RGBA", (2, 3), "#0099db")
        blue.putpixel((0, 0), (255, 255, 255, 255))
        # Same spot: the sprite whose feet are lower is drawn last, whatever the list order.
        front = scene(ground, [{"image": blue, "at": (4, 6)}, {"image": red, "at": (4, 5)}])
        self.assertEqual(front.getpixel((3, 4)), (0x00, 0x99, 0xdb, 255))
        self.assertEqual(front.getpixel((3, 2)), (0xe4, 0x3b, 0x44, 255))
        self.assertEqual(front.getpixel((3, 3)), (255, 255, 255, 255))  # blue's top-left, pivot bottom centre
        flipped = scene(ground, [{"image": blue, "at": (4, 6), "flip_x": True}])
        self.assertEqual(flipped.getpixel((4, 3)), (255, 255, 255, 255))
        under = scene(ground, [{"image": red, "at": (4, 5)}, {"image": blue, "at": (4, 6), "sort": False}])
        self.assertEqual(under.getpixel((3, 4)), (0xe4, 0x3b, 0x44, 255))  # unsorted sprites go underneath
        with self.assertRaisesRegex(ValueError, "leave the 8x8 canvas"):
            scene(ground, [{"image": red, "at": (0, 2)}])
        both = color_and_gray(ground, scale=2)
        self.assertEqual(both.size, (16, 40))
        gray = both.getpixel((1, 25))
        self.assertEqual(gray[0], gray[1])

    def test_review_budget_wrap_scale_override_and_exact_rebuild(self):
        sprite = Sprite(64, 64)
        for i in range(8):
            sprite.new_frame(f"f{i}").rect(8, 8, 55, 63, "#ffffff")
        sprite.tag("attack", 0, 7, direction="pingpong", loop=False)
        target = self.export(sprite, scale=8)
        meta = json.loads((target / "sheet.json").read_text())["meta"]
        self.assertEqual(meta["display_scale"], 8)
        self.assertGreaterEqual(meta["review"]["scale"], 2)
        with Image.open(target / "review.png") as review:
            self.assertLessEqual(max(review.size), 1500)
        self.assertTrue(validate(target / "sheet.json")["ok"])
        export_asset(sprite.project, target, scale=1, review_scale=4, overwrite=True)
        data = json.loads((target / "sheet.json").read_text())
        self.assertEqual(data["meta"]["review"]["scale"], 4)
        self.assertTrue(validate(target / "sheet.json")["ok"])
        data["meta"]["review"]["scale"] = 3
        (target / "sheet.json").write_text(json.dumps(data))
        self.assertIn("review.png is stale", validate(target / "sheet.json")["errors"][0])
        with self.assertRaisesRegex(ValueError, "review_scale"):
            export_asset(sprite.project, self.root / "tiny", review_scale=1)
        # If 2x cannot fit the height, continue in rows instead of losing the zoom.
        sprite.project["tags"][0]["direction"] = "forward"
        for i in range(8, 40):
            sprite.new_frame(f"f{i}", copy=True)
        sprite.project["tags"][0]["to"] = 39
        export_asset(sprite.project, target, scale=1, overwrite=True)
        data = json.loads((target / "sheet.json").read_text())
        self.assertEqual(data["meta"]["review"]["scale"], 2)
        with Image.open(target / "review.png") as review:
            self.assertLessEqual(review.width, 1500)
            self.assertGreater(review.height, 1500)
        self.assertTrue(validate(target / "sheet.json")["ok"])

    def test_review_long_headers_wrap_and_playback_order_survives(self):
        sprite = sample()
        sprite.project["tags"][0].update(name="a" * 64, direction="reverse")
        images = render_project(sprite.project)
        review = review_sheet(sprite.project, images, 2, max_width=128)
        self.assertLessEqual(review.width, 128)
        # Find the white face pixel in the native row below the wrapped header.
        y = next(y for y in range(4, review.height) if review.getpixel((8, y)) == (255, 255, 255, 255))
        self.assertGreater(y, 60)
        self.assertEqual(review.getpixel((56, y)), (24, 20, 37, 255))

    def test_dry_run_existing_outputs_reports_changes_without_mutation(self):
        target = self.export(gif=True, gif_tag="idle")
        before = {p.name: p.read_bytes() for p in target.iterdir()}
        result = export_asset(sample().project, target, dry_run=True)
        self.assertEqual(result["would_remove"], ["animation.gif"])
        self.assertEqual(result["would_overwrite"], sorted(set(before) - {"animation.gif"}))
        self.assertEqual(before, {p.name: p.read_bytes() for p in target.iterdir()})
        cli = subprocess.run([sys.executable, str(SCRIPTS / "pixel_art.py"), "render",
                              str(target / "source.json"), "--out", str(target), "--dry-run"],
                             capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertEqual(json.loads(cli.stdout)["would_remove"], ["animation.gif"])
        self.assertEqual(before, {p.name: p.read_bytes() for p in target.iterdir()})
        with self.assertRaisesRegex(ValueError, "already exist"):
            export_asset(sample().project, target)

    def test_manifest_and_source_schema_errors_name_keys_and_recovery(self):
        target = self.export()
        original = json.loads((target / "sheet.json").read_text())
        cases = [( [], "manifest"), ({"frames": []}, "manifest.meta")]
        for key, bad in (("review", None), ("review", []), ("size", []), ("frames", {})):
            data = copy.deepcopy(original)
            if key == "frames":
                data[key] = bad
            elif bad is None:
                del data["meta"][key]
            else:
                data["meta"][key] = bad
            cases.append((data, "frames" if key == "frames" else f"meta.{key}"))
        data = copy.deepcopy(original)
        del data["frames"][0]["frame"]["w"]
        cases.append((data, "frames[0].frame.w"))
        data = copy.deepcopy(original)
        data["meta"]["version"] = 2
        cases.append((data, "meta.version"))
        for data, key in cases:
            with self.subTest(key=key):
                (target / "sheet.json").write_text(json.dumps(data))
                error = validate(target / "sheet.json")["errors"][0]
                self.assertIn(key, error)
                self.assertIn("re-export", error)
        (target / "sheet.json").write_text(json.dumps(original))
        for key, bad in (("width", None), ("frames", {}), ("pivot", "center")):
            project = sample().project
            if bad is None:
                del project[key]
            else:
                project[key] = bad
            (target / "source.json").write_text(json.dumps(project))
            error = validate(target / "sheet.json")["errors"][0]
            self.assertIn(f"source.{key}", error)
            self.assertIn("fix", error)
        project = sample().project
        del project["frames"][0]["layers"][0]["commands"][0]["color"]
        (target / "source.json").write_text(json.dumps(project))
        self.assertIn("rect.color", validate(target / "sheet.json")["errors"][0])
        project = sample().project
        project["components"] = {"bad": {"size": [1, 1], "commands": [
            {"op": "use", "component": [], "xy": [0, 0]}]}}
        (target / "source.json").write_text(json.dumps(project))
        self.assertIn("source.components.bad/use.component", validate(target / "sheet.json")["errors"][0])

    def test_mix_endpoints_midpoint_and_bad_inputs(self):
        self.assertEqual(mix("#102030", "#f0e0d0", 0), "#102030")
        self.assertEqual(mix("#102030", "#f0e0d0", 1), "#f0e0d0")
        self.assertEqual(mix("#000102", "#010203"), "#000202")  # Python ties-to-even rounding
        self.assertEqual(mix("#000000", "#ffffff"), "#808080")
        for amount in (-0.1, 1.1, float("nan")):
            with self.subTest(amount=amount), self.assertRaisesRegex(ValueError, "amount"):
                mix("#000000", "#ffffff", amount)
        for bad in ("white", "#gg0000", "#fff"):
            with self.subTest(color=bad), self.assertRaises(ValueError):
                mix(bad, "#ffffff")

    def test_absurd_source_and_component_canvases_fail_before_allocation(self):
        with self.assertRaisesRegex(ValueError, "canvas.*exceeds limits"):
            Sprite(100000, 1)
        project = sample().project
        project["width"] = 100000
        with self.assertRaisesRegex(ValueError, "source: canvas.*exceeds limits"):
            render_project(project)
        project = sample().project
        project["components"] = {"huge": {"size": [100000, 100000], "commands": []}}
        with self.assertRaisesRegex(ValueError, "component huge: canvas.*exceeds limits"):
            render_project(project)

    def test_cli_help_success_json_and_failure_exit_codes(self):
        source = self.root / "source.json"
        save_source(sample().project, source)
        command = [sys.executable, str(SCRIPTS / "pixel_art.py")]
        help_result = subprocess.run(command + ["--help"], capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0)
        success = subprocess.run(command + ["render", str(source), "--out", str(self.root / "cli")], capture_output=True, text=True)
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertTrue(json.loads(success.stdout)["ok"])
        invalid = subprocess.run(command + ["render", str(source), "--out", str(self.root / "bad"), "--scale", "0"], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 1)
        self.assertIn("scale", invalid.stderr)
        multi = subprocess.run(command + ["render", str(source), "--out", str(self.root / "multi"), "--gif",
                                          "--gif-tag", "idle", "--gif-tag", "idle"], capture_output=True, text=True)
        self.assertEqual(multi.returncode, 1)
        self.assertIn("Duplicate", multi.stderr)
        missing = subprocess.run(command + ["render"], capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2)
        validator = [sys.executable, str(SCRIPTS / "validate_asset.py")]
        self.assertEqual(subprocess.run(validator + ["--help"], capture_output=True).returncode, 0)
        valid = subprocess.run(validator + [str(self.root / "cli" / "sheet.json")], capture_output=True, text=True)
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertTrue(json.loads(valid.stdout)["ok"])
        bad = subprocess.run(validator + [str(self.root / "missing.json")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertFalse(json.loads(bad.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
