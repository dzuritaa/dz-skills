---
name: dz-weekly-review
description: Produce a weekly cross-project review of a workspace folder - what shipped, what is at risk of being lost (uncommitted, unpushed, no remote, stashes), stale handoffs, and the next action per active project. Use when asked for a weekly review, retro, status across projects, or what changed this week. Not for a single repository's code review.
---

# Weekly cross-project review

Read-only. Do not commit, push, fetch, clean, or edit any project during the review.

1. Run the bundled scanner on the workspace root the user names, defaulting to the current folder:

   ```sh
   python3 -I <this-skill>/scripts/repo_pulse.py --root <workspace> --days 7
   ```

   Use `--json` when you need exact fields, `--days 14` or `30` for a longer window, and `--max-depth` for deeper nesting. It reads only local Git state; say that remote branches were not fetched.

2. For each active repository, read its commit subjects and summarize what shipped in one line of user-visible outcome, not commit counts. Open a handoff, README status line, or plan only when a commit subject is too vague to summarize.

3. Rank risks by what could be lost or block work:
   - no remote, or a branch with no upstream, holding commits or files that exist nowhere else;
   - unpushed commits, stashes, and large uncommitted sets;
   - a branch with no commits while files sit uncommitted;
   - a handoff older than the latest commit, which may now mislead the next session;
   - top-level folders with no repository, when they hold original work rather than media, archives, or third-party downloads. List a folder's top level before classifying it; never judge by its name.

   Large uncommitted counts in third-party checkouts or generated folders are noise; say so instead of flagging them.

4. Note focus: how many projects moved this week and whether work was concentrated or scattered. Report facts; do not grade the person.

5. End with at most five next actions, each naming the project and the exact safe command or document, for example `git -C site/video-kit remote add ...` or "update notes/HANDOFF.md". Mark actions that write or publish as needing the user's go-ahead.

Keep the report short enough to read in two minutes. Write it in the user's language. Return it in chat; save it only when asked, and then use the location the user names or their notes system (for example an MCP notes server's capture tool), never a project repository by default. Do not include secrets, client data, or day-job material in anything saved to a personal vault.
