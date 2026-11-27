"""Tests for preflight.py and compare.py. Run: python3 -m unittest discover -s tests/cook -p 'test_*.py'"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "dz-cook" / "scripts"
PREFLIGHT = SCRIPTS / "preflight.py"
COMPARE = SCRIPTS / "compare.py"


def run(*args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=cwd,
                          env={**os.environ, **(env or {})})


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "site"
        self.root.mkdir()
        # A fake Playwright install so the tool check is deterministic.
        self.pw = Path(self.tmp.name) / "pw"
        (self.pw / "node_modules" / "playwright").mkdir(parents=True)
        (self.pw / "node_modules" / "playwright" / "package.json").write_text("{}")
        self.env = {"DZ_COOK_PLAYWRIGHT": str(self.pw)}

    def tearDown(self):
        self.tmp.cleanup()

    def preflight(self, *extra):
        r = run(str(PREFLIGHT), str(self.root), "--slug", "inicio", "--json", *extra, env=self.env)
        return r.returncode, json.loads(r.stdout) if r.stdout.strip().startswith("{") else r

    def make_ready(self):
        (self.root / "ref").mkdir()
        Image.new("RGB", (40, 30), "orange").save(self.root / "ref" / "inicio.png")
        (self.root / "static").mkdir()
        (self.root / "static" / "theme.css").write_text(":root{}")
        (self.root / "DESIGN.md").write_text("# Design")
        (self.root / ".gitignore").write_text("ref/\n")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "commit", "-q", "-m", "base")
        git(self.root, "switch", "-q", "-c", "cook/inicio")

    def test_blocks_without_git(self):
        (self.root / "ref").mkdir()
        Image.new("RGB", (4, 4)).save(self.root / "ref" / "a.png")
        code, rep = self.preflight()
        self.assertEqual(code, 1)
        self.assertFalse(rep["ready"])
        self.assertTrue(any("not a git repository" in b for b in rep["blockers"]))

    def test_blocks_without_commits(self):
        git(self.root, "init", "-q", "-b", "work")
        code, rep = self.preflight()
        self.assertEqual(code, 1)
        self.assertTrue(any("no commits" in b for b in rep["blockers"]))

    def test_blocks_without_ref_images(self):
        self.make_ready()
        (self.root / "ref" / "inicio.png").unlink()
        (self.root / "ref" / "notes.md").write_text("x")
        code, rep = self.preflight()
        self.assertEqual(code, 1)
        self.assertTrue(any("no images" in b for b in rep["blockers"]))
        self.assertEqual(rep["reference_other_files"], ["ref/notes.md"])

    def test_blocks_on_default_branch_unless_allowed(self):
        self.make_ready()
        git(self.root, "switch", "-q", "main")
        code, rep = self.preflight()
        self.assertEqual(code, 1)
        self.assertTrue(any("default branch" in b for b in rep["blockers"]))
        code, rep = self.preflight("--allow-default-branch")
        self.assertEqual(code, 0, rep)

    def test_ready_reports_identity_and_resume(self):
        self.make_ready()
        run_dir = self.root / "cook" / "inicio"
        run_dir.mkdir(parents=True)
        (run_dir / "BRIEF.md").write_text("# Brief")
        (run_dir / "ROUNDS.md").write_text("## Round 01\n\n## Round 02\n")
        (self.root / "loose.txt").write_text("someone else's work")
        code, rep = self.preflight()
        self.assertEqual(code, 0, rep)
        self.assertTrue(rep["ready"])
        self.assertEqual(rep["references"], ["ref/inicio.png"])
        self.assertTrue(rep["ref_ignored"])
        self.assertIn("DESIGN.md", rep["identity_candidates"])
        self.assertIn("static/theme.css", rep["identity_candidates"])
        self.assertTrue(rep["resume"])
        self.assertEqual(rep["last_round"], 2)
        self.assertEqual(rep["uncommitted"], 1)  # cook/ is excluded
        self.assertTrue(any("uncommitted" in w for w in rep["warnings"]))

    def test_parent_repo_without_commits_blocks_and_warns(self):
        parent = Path(self.tmp.name)
        git(parent, "init", "-q", "-b", "master")
        (self.root / "ref").mkdir()
        Image.new("RGB", (4, 4)).save(self.root / "ref" / "a.png")
        code, rep = self.preflight()
        self.assertEqual(code, 1)
        self.assertEqual(rep["branch"], "master")
        self.assertTrue(any("no commits" in b for b in rep["blockers"]))
        self.assertTrue(any("default branch" in b for b in rep["blockers"]))
        self.assertTrue(any("parent folder" in w for w in rep["warnings"]))

    def test_blocks_without_playwright(self):
        self.make_ready()
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        r = run(str(PREFLIGHT), str(self.root), "--slug", "inicio", "--json",
                env={"DZ_COOK_PLAYWRIGHT": str(empty), "HOME": str(empty), "USERPROFILE": str(empty)})
        rep = json.loads(r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(any("Playwright not found" in b for b in rep["blockers"]))

    def test_usage_errors(self):
        r = run(str(PREFLIGHT), str(self.root), "--slug", "Bad Slug")
        self.assertEqual(r.returncode, 2)
        r = run(str(PREFLIGHT), str(self.root / "missing"), "--slug", "x")
        self.assertEqual(r.returncode, 2)


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def img(self, name, size, color):
        p = self.d / name
        Image.new("RGB", size, color).save(p)
        return str(p)

    def test_side_by_side_and_color_deltas(self):
        ref = self.img("ref.png", (320, 180), (200, 60, 40))       # saturated red
        grey = self.img("grey.png", (640, 360), (140, 120, 115))   # same aspect, washed out
        tall = self.img("tall.png", (180, 320), (200, 60, 40))     # wrong aspect, same color
        out = self.d / "c" / "all.jpg"
        js = self.d / "c" / "color.json"
        r = run(str(COMPARE), "--out", str(out), "--json", str(js), "--height", "100", ref, grey, ref, tall)
        self.assertEqual(r.returncode, 0, r.stderr)
        sheet = Image.open(out)
        self.assertEqual(sheet.size, (round(100 * 320 / 180) * 2 + 8, 100 * 2 + 8))
        pairs = json.loads(js.read_text())["pairs"]
        self.assertLess(pairs[0]["saturation"]["mean"], -0.3, "washed-out render reads as greyer")
        self.assertFalse(pairs[0]["aspect_mismatch"])
        self.assertAlmostEqual(pairs[1]["saturation"]["mean"], 0, places=2)
        self.assertTrue(pairs[1]["aspect_mismatch"])
        self.assertIn("ASPECT MISMATCH", r.stdout)
        # reference on the left, render on the right
        left = sheet.getpixel((20, 50))
        right = sheet.getpixel((sheet.width - 60, 50))
        self.assertGreater(left[0] - left[2], 100)
        self.assertLess(right[0] - right[2], 60)

    def test_transparent_render_is_flattened_on_white(self):
        ref = self.img("ref.png", (64, 64), (255, 255, 255))
        p = self.d / "t.png"
        Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(p)
        r = run(str(COMPARE), "--out", str(self.d / "o.png"), "--json", str(self.d / "o.json"), ref, str(p))
        self.assertEqual(r.returncode, 0, r.stderr)
        pair = json.loads((self.d / "o.json").read_text())["pairs"][0]
        self.assertAlmostEqual(pair["brightness"]["mean"], 0, places=2)

    def test_usage_errors(self):
        ref = self.img("ref.png", (10, 10), "red")
        self.assertEqual(run(str(COMPARE), "--out", str(self.d / "o.jpg"), ref).returncode, 2)
        self.assertEqual(run(str(COMPARE), "--out", str(self.d / "o.jpg"), ref, str(self.d / "nope.png")).returncode, 2)
        self.assertEqual(run(str(COMPARE), "--out", str(self.d / "o.jpg"), "--grid", "1", ref, ref).returncode, 2)


if __name__ == "__main__":
    unittest.main()
