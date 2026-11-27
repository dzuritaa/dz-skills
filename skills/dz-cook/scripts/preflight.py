#!/usr/bin/env python3
"""Check whether a project may start or resume a dz-cook run. Read-only.

Usage: preflight.py <project-root> --slug <slug> [--json] [--allow-default-branch]

Exit codes: 0 ready, 1 blocked, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
             "staticfiles", ".next", "out", "cook", "ref"}
IDENTITY_FILES = re.compile(
    r"^(theme\.(ts|js|css)|tokens?\.(json|css|ts|js)|design\.md|product\.md|brand[^/]*\.md|"
    r"tailwind\.config\.(js|ts|cjs|mjs)|paleta\.json|palette\.json)$", re.I)
IDENTITY_DIRS = re.compile(r"^(marca|brand|branding|identidad_visual|identity|design-system)$", re.I)
DEFAULT_BRANCHES = {"main", "master"}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
PLAYWRIGHT_HINT = ("npm i --prefix ~/.cache/dz-cook playwright@1.63.0 "
                   "(and, if no browser is cached, npx --prefix ~/.cache/dz-cook playwright install chromium)")


def git(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip()


def find_identity(root: Path, max_depth: int = 4) -> list[str]:
    found: list[str] = []
    base_depth = len(root.parts)
    for current, dirs, files in os.walk(root):
        cur = Path(current)
        depth = len(cur.parts) - base_depth
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        if depth >= max_depth:
            dirs[:] = []
        for d in dirs:
            if IDENTITY_DIRS.match(d):
                found.append((cur / d).relative_to(root).as_posix() + "/")
        for f in sorted(files):
            if IDENTITY_FILES.match(f):
                found.append((cur / f).relative_to(root).as_posix())
        if len(found) >= 40:
            break
    return found[:40]


def playwright_location(root: Path) -> str | None:
    candidates = []
    if os.environ.get("DZ_COOK_PLAYWRIGHT"):
        candidates.append(Path(os.environ["DZ_COOK_PLAYWRIGHT"]))
    candidates += [root, Path.home() / ".cache" / "dz-cook"]
    for c in candidates:
        if (c / "node_modules" / "playwright" / "package.json").is_file():
            return str(c)
    return None


def check(root: Path, slug: str, allow_default: bool) -> dict:
    blockers: list[str] = []
    warnings: list[str] = []
    info: dict = {"root": str(root), "slug": slug}

    code, top = git(root, "rev-parse", "--show-toplevel")
    if shutil.which("git") is None:
        blockers.append("git is not installed")
    elif code != 0:
        blockers.append("not a git repository: dz-cook needs git for per-round commits and rollback. "
                        "Run `git init`, commit the current state, and create a branch for the run.")
    else:
        info["git_toplevel"] = top
        if Path(top).resolve() != root:
            warnings.append(f"the git repository is the parent folder {top}, not the project root: "
                            "confirm it is this project's repository before committing rounds there")
        if git(root, "rev-parse", "--verify", "-q", "HEAD")[0] != 0:
            blockers.append(f"the repository at {top} has no commits: commit the project's current state first "
                            "(it is the rollback point)")
        code_sym, branch = git(root, "symbolic-ref", "--short", "-q", "HEAD")
        if code_sym != 0:
            branch = "HEAD"
        info["branch"] = branch
        if branch == "HEAD":
            blockers.append("detached HEAD: create a branch for the run (e.g. `git switch -c cook/" + slug + "`)")
        elif branch in DEFAULT_BRANCHES and not allow_default:
            blockers.append(f"on the default branch `{branch}`: run on a dedicated branch or worktree "
                            f"(`git worktree add ../<name>-cook -b cook/{slug}`)")
        _, status = git(root, "status", "--porcelain", "--untracked-files=normal")
        foreign = [l for l in status.splitlines() if l and not l[3:].startswith("cook/")]
        info["uncommitted"] = len(foreign)
        if foreign:
            warnings.append(f"{len(foreign)} uncommitted paths outside cook/: they may belong to another session; "
                            "commit only named paths")

    ref = root / "ref"
    if not ref.is_dir():
        blockers.append("no ref/ folder at the project root: put the reference screens there first")
        info["references"] = []
    else:
        files = sorted(p for p in ref.rglob("*") if p.is_file())
        images = [p.relative_to(root).as_posix() for p in files if p.suffix.lower() in IMAGE_EXT]
        info["references"] = images
        info["reference_other_files"] = [p.relative_to(root).as_posix() for p in files
                                         if p.suffix.lower() not in IMAGE_EXT]
        if not images:
            blockers.append("ref/ holds no images (.png, .jpg, .jpeg, .webp, .gif)")
        if "git_toplevel" in info:
            tracked = git(root, "ls-files", "ref")[1]
            ignored = git(root, "check-ignore", "-q", "ref/")[0] == 0
            info["ref_tracked"] = bool(tracked)
            info["ref_ignored"] = ignored
            if not ignored:
                warnings.append("ref/ is not git-ignored: ignore it if it holds third-party material")

    info["identity_candidates"] = find_identity(root)
    if not info["identity_candidates"]:
        warnings.append("no identity files found: confirm the identity state (defined, partial, none) by reading the project")

    brief = root / "cook" / slug / "BRIEF.md"
    rounds = root / "cook" / slug / "ROUNDS.md"
    info["resume"] = brief.is_file()
    if rounds.is_file():
        nums = re.findall(r"^## Round (\d+)", rounds.read_text(encoding="utf-8", errors="replace"), re.M)
        info["last_round"] = max(map(int, nums)) if nums else None

    node = shutil.which("node")
    info["node"] = node
    if node is None:
        blockers.append("node is not on PATH (needed for web_check.mjs)")
    pw = playwright_location(root)
    info["playwright"] = pw
    if pw is None:
        blockers.append("Playwright not found: " + PLAYWRIGHT_HINT)
    try:
        import PIL  # noqa: F401
        info["pillow"] = PIL.__version__
    except ImportError:
        blockers.append("Pillow is not importable by this python (needed for compare.py)")

    info["blockers"] = blockers
    info["warnings"] = warnings
    info["ready"] = not blockers
    return info


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="dz-cook preflight (read-only)")
    ap.add_argument("root", help="project root that holds ref/ and will hold cook/")
    ap.add_argument("--slug", required=True, help="run name, lowercase letters, digits and dashes")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--allow-default-branch", action="store_true",
                    help="permit running on main/master (only when the owner says so)")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"preflight: not a directory: {root}", file=sys.stderr)
        return 2
    if not SLUG.match(args.slug):
        print("preflight: --slug must be lowercase letters, digits and dashes (max 48)", file=sys.stderr)
        return 2
    report = check(root, args.slug, args.allow_default_branch)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"dz-cook preflight: {'READY' if report['ready'] else 'BLOCKED'} ({root})")
        for b in report["blockers"]:
            print(f"  BLOCKED  {b}")
        for w in report["warnings"]:
            print(f"  warn     {w}")
        print(f"  branch: {report.get('branch', '-')}, references: {len(report['references'])}, "
              f"resume: {report['resume']}, playwright: {report['playwright'] or '-'}")
        if report["identity_candidates"]:
            print("  identity candidates: " + ", ".join(report["identity_candidates"][:12]))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
