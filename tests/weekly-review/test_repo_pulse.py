"""Tests for skills/dz-weekly-review/scripts/repo_pulse.py. Run: python3 -m unittest discover -s tests/weekly-review -v"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "dz-weekly-review" / "scripts" / "repo_pulse.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null"}


def sh(cwd, *args):
    subprocess.run(args, cwd=cwd, env=ENV, check=True, capture_output=True)


class RepoPulse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        # pushed: committed, has upstream, clean
        remote = root / ".remote.git"
        sh(root, "git", "init", "-q", "--bare", str(remote))
        pushed = root / "pushed"
        pushed.mkdir()
        sh(pushed, "git", "init", "-q", "-b", "main")
        (pushed / "a.txt").write_text("a")
        sh(pushed, "git", "add", ".")
        sh(pushed, "git", "commit", "-qm", "ship feature")
        sh(pushed, "git", "remote", "add", "origin", str(remote))
        sh(pushed, "git", "push", "-q", "-u", "origin", "main")
        # local: committed, no remote, dirty, with a stale handoff
        local = root / "group" / "local"
        local.mkdir(parents=True)
        (local / "HANDOFF.md").write_text("old")
        os.utime(local / "HANDOFF.md", (1_000_000_000, 1_000_000_000))
        sh(local, "git", "init", "-q", "-b", "main")
        sh(local, "git", "add", ".")
        sh(local, "git", "commit", "-qm", "first")
        (local / "new.txt").write_text("x")
        # empty: branch with no commits; broken: empty .git folder; plain folder
        empty = root / "empty"
        empty.mkdir()
        sh(empty, "git", "init", "-q", "-b", "main")
        (root / "broken" / ".git").mkdir(parents=True)
        (root / "notes").mkdir()
        self.root = root

    def tearDown(self):
        self.tmp.cleanup()

    def run_pulse(self):
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--root", str(self.root), "--json"],
                             capture_output=True, text=True, env=ENV, check=True)
        data = json.loads(out.stdout)
        return {r["repo"]: r for r in data["repositories"]}, data

    def test_risk_labels(self):
        repos, data = self.run_pulse()
        self.assertEqual(repos["pushed"]["risks"], [])
        self.assertEqual(len(repos["pushed"]["commits_in_window"]), 1)
        local = repos[os.path.join("group", "local")]["risks"]
        self.assertIn("no remote", local)
        self.assertIn("1 uncommitted", local)
        self.assertIn("handoff older than last commit", local)
        self.assertIn("no commits on this branch", repos["empty"]["risks"])
        self.assertTrue(repos["broken"]["risks"][0].startswith("not a valid repository"))
        self.assertEqual(data["folders_without_git"], ["notes"])

    def test_read_only(self):
        before = subprocess.run(["git", "-C", str(self.root / "group" / "local"), "status", "--porcelain"],
                                capture_output=True, text=True, env=ENV).stdout
        self.run_pulse()
        after = subprocess.run(["git", "-C", str(self.root / "group" / "local"), "status", "--porcelain"],
                               capture_output=True, text=True, env=ENV).stdout
        self.assertEqual(before, after)

    def test_invalid_root(self):
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--root", str(self.root / "missing")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)


if __name__ == "__main__":
    unittest.main()
