#!/usr/bin/env python3
"""Read-only activity and risk snapshot for every Git repository under a workspace folder.

For each repository: branch, commits in the window, last commit, uncommitted files,
commits not on the upstream, missing remote, stashes, and handoff files older than
the latest commit. Also lists top-level folders that contain no repository.

Never fetches, writes, or runs repository hooks; uses only the local Git state.

Examples:
  repo_pulse.py --root ~/Projects
  repo_pulse.py --root ~/Projects --days 14 --json

Exit codes: 0 report produced, 2 invalid arguments or root, 3 git not available.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

SKIP_DIRS = {"node_modules", ".venv", "venv", "dist", "build", "out", ".next", "__pycache__", "vendor"}
HANDOFF_NAMES = ("HANDOFF.md", "handoff.md", "HANDOFF.txt")
# Neutralize repository configuration that could run programs during read-only queries.
GIT_SAFE = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "diff.external=",
            "-c", "core.pager=cat", "--no-pager"]


def git(repo: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", *GIT_SAFE, "-C", str(repo), *args], capture_output=True,
                                text=True, timeout=30, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0",
                                                            "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def find_repos(root: Path, max_depth: int) -> list[Path]:
    repos = []
    for current, dirs, files in os.walk(root):
        depth = len(Path(current).relative_to(root).parts)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS)
        if ".git" in os.listdir(current) and Path(current) != root:
            repos.append(Path(current))
        if depth >= max_depth:
            dirs[:] = []
    return repos


def inspect(repo: Path, root: Path, days: int) -> dict:
    since = f"{days}.days.ago"
    if git(repo, "rev-parse", "--git-dir") is None:
        return {"repo": str(repo.relative_to(root)), "branch": None, "commits_in_window": [],
                "last_commit": None, "last_subject": None, "uncommitted": 0, "remote": False,
                "upstream": None, "unpushed": None, "stashes": 0, "stale_handoffs": [],
                "risks": ["not a valid repository (.git present but unreadable or empty)"]}
    branch = git(repo, "symbolic-ref", "--short", "-q", "HEAD") or git(repo, "rev-parse", "--short", "HEAD") or "?"
    has_commits = git(repo, "rev-parse", "-q", "--verify", "HEAD") is not None
    last = git(repo, "log", "-1", "--format=%cI|%s") if has_commits else None
    last_date, last_subject = (last.split("|", 1) if last else (None, None))
    commits = git(repo, "log", f"--since={since}", "--format=%h %s") or ""
    status = git(repo, "status", "--porcelain", "--untracked-files=normal")
    remotes = git(repo, "remote") or ""
    upstream = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    ahead = git(repo, "rev-list", "--count", "@{upstream}..HEAD") if upstream else None
    stashes = git(repo, "stash", "list") or ""
    stale = []
    if last_date:
        last_ts = datetime.fromisoformat(last_date).timestamp()
        for name in HANDOFF_NAMES:
            path = repo / name
            if path.is_file() and path.stat().st_mtime < last_ts - 86400:
                stale.append(name)
    risks = [] if has_commits else ["no commits on this branch"]
    if not remotes:
        risks.append("no remote")
    elif not upstream and branch != "HEAD":
        risks.append("branch has no upstream")
    if ahead and ahead != "0":
        risks.append(f"{ahead} unpushed")
    if status is None:
        risks.append("status unavailable")
    elif status:
        risks.append(f"{len(status.splitlines())} uncommitted")
    if stashes:
        risks.append(f"{len(stashes.splitlines())} stashed")
    if stale:
        risks.append("handoff older than last commit")
    return {
        "repo": str(repo.relative_to(root)),
        "branch": branch,
        "commits_in_window": commits.splitlines() if commits else [],
        "last_commit": last_date,
        "last_subject": last_subject,
        "uncommitted": len(status.splitlines()) if status else 0,
        "remote": bool(remotes),
        "upstream": upstream,
        "unpushed": int(ahead) if ahead and ahead.isdigit() else None,
        "stashes": len(stashes.splitlines()) if stashes else 0,
        "stale_handoffs": stale,
        "risks": risks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace folder to scan (default: current directory)")
    parser.add_argument("--days", type=int, default=7, help="Activity window in days (default: 7)")
    parser.add_argument("--max-depth", type=int, default=3, help="Folder depth to search for repositories (default: 3)")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if not root.is_dir() or args.days < 1 or args.max_depth < 1:
        print("Error: --root must be a folder; --days and --max-depth must be positive.", file=sys.stderr)
        return 2
    if not shutil.which("git"):
        print("Error: git is not on PATH.", file=sys.stderr)
        return 3

    repos = find_repos(root, args.max_depth)
    rows = [inspect(repo, root, args.days) for repo in repos]
    covered = {Path(r["repo"]).parts[0] for r in rows}
    no_git = sorted(p.name for p in root.iterdir()
                    if p.is_dir() and not p.name.startswith(".") and p.name not in covered)
    report = {
        "root": str(root),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window_days": args.days,
        "repositories": rows,
        "folders_without_git": no_git,
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    active = [r for r in rows if r["commits_in_window"]]
    print(f"{root}  last {args.days} days  {len(rows)} repositories, {len(active)} active")
    for r in sorted(rows, key=lambda r: (-len(r["commits_in_window"]), r["repo"])):
        risk = "; ".join(r["risks"]) or "clean"
        print(f"- {r['repo']} [{r['branch'] or '-'}] {len(r['commits_in_window'])} commits, "
              f"last {(r['last_commit'] or 'never')[:10]}: {risk}")
    if no_git:
        print("Folders with no repository: " + ", ".join(no_git))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
