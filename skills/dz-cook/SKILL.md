---
name: dz-cook
description: "Run a long, mostly unattended build-compare-critique-fix loop until a website matches the reference screens in the project's ref/ folder, with live-browser tests every round. Use for web projects whose visual identity and references are already defined, when the user says cook, /dz-cook, go cook, let it cook, iterate until it matches the references, or sets a bar such as 9/10 or at least 8h. Requires a git repository. Not for games, videos, quick fixes or projects whose identity is still being defined."
---

# Cook a website against references

The references set the floor, the project's identity sets the rules, and the loop
keeps going until every dimension clears the bar or the time cap ends it. Provenance
is in [SOURCES.md](SOURCES.md).

All run state lives in `cook/<slug>/` at the repository root: `BRIEF.md`,
`SHOTS.json`, `ROUNDS.md`, `shots/rNN/`, `compare/rNN/`. These files are the memory
across context resets and the handoff to another agent. Resolve `SKILL_DIR` to this
file's directory.

## 0. Preflight (blocking)

Run `python3 SKILL_DIR/scripts/preflight.py <project-root> --slug <slug>`. Do not
start when it exits non-zero. It blocks when:

- the project is not a git repository (no exceptions: there is no rollback without git);
- `ref/` is missing or holds no images;
- the checkout is on `main`/`master` (use a dedicated branch or `git worktree`).

It also reports identity sources, an existing run to resume, uncommitted files that
belong to someone else, and whether Playwright resolves. Then decide the identity
state from [identity-and-slop.md](references/identity-and-slop.md). **Partial
identity means do not start**: list what is missing and stop. A project stays
out until its palette, typography and references are defined.

If `cook/<slug>/BRIEF.md` exists and the run is not shipped, you are resuming: read
BRIEF, SHOTS and the last two ROUNDS entries, then start the next round. Do the same
after every context compaction. Do not re-ask or rebuild what works.

## 1. Intake (the only time you ask)

Load the project's own skills first (its framework, brand and design skills)
so defaults come from the project, not from this file. Then send one message with
every open question and a default for each, following [intake.md](references/intake.md).
Resolve at intake everything that would otherwise need the user later: start command,
test command, flows to protect, permissions, time policy, budget.

Write `cook/<slug>/BRIEF.md` and `ROUNDS.md` from `templates/`. From then on, never
ask and never wait. See "Unattended rules".

## 2. Target and bar

- Study every file in `ref/` at full size. Write `SHOTS.json`: one shot per reference
  screen, with route, viewport, setup steps and what to take from it.
  Add a 390px mobile shot for every page even without a mobile reference.
- Bar per dimension in BRIEF: layout, typography, color, components, imagery,
  responsive, interaction. Default: references count as about 8.5/10, target 9.
- Third-party references are matched in quality and structure, never copied element
  by element, and never published.

## 3. Round 0: harness and cost

Build once, reuse every round ([web-harness.md](references/web-harness.md)):
the start command, `scripts/web_check.mjs` with `SHOTS.json`, `scripts/compare.py`,
the project's test command. Run all of them on the untouched site, commit the run
folder, and log measured cost of round 0 as the per-round estimate in BRIEF.

## 4. The round

1. Focus: open user feedback, then any failed measured gate, then the weakest
   dimension in the weakest shot. Depth over breadth.
2. Change the site. Parallel subagents only for independent pages or components;
   you integrate and own the ledger.
3. Run the project tests and `web_check.mjs` against the live local server.
4. Run `compare.py` for side-by-side images and color deltas.
5. Score with two fresh-context critics ([loop-and-critics.md](references/loop-and-critics.md)).
   Your own score is logged, never decisive.
6. Log the round in `ROUNDS.md`, labelling every number measured or eyeballed.
7. Commit the round's named paths on the run branch. Never push unless BRIEF allows.
8. Send the progress note and keep working in the same turn.
9. Run the Stop check. If it fails, start the next round.

A round that lowers scores or breaks a gate is fixed in the next round or rolled back
to the best round with `git revert` (never `reset --hard`). A failing test or gate is a
failed round regardless of how it looks.

## Unattended rules

- Anything that needs the owner (publishing, push, deploy, merge, buying, a brand
  decision, a missing fact) goes to "Needs owner" in ROUNDS.md; continue elsewhere.
  If every remaining item needs the owner, finish the round, send the note, and stop.
- Never run commands that prompt for permission or trigger dz-guard "ask" rules
  (`reset --hard`, `clean -f`, `checkout .`, recursive deletes outside build caches,
  `railway`, `wrangler deploy`, Django `flush`). Install nothing after intake.
- Never invent content to fill a reference layout: no fake prices, dates, testimonials,
  logos or metrics. Use the project's sources or a visible `[pendiente]` marker logged
  under "Needs owner".
- Preserve forms, CSRF, HTMX, routes, analytics and consent contracts.

## Stop check

Stop only when all hold:
- every dimension of every shot meets the bar by calibrated critic median;
- every measured gate passes in the last round (tests, console, requests, links,
  contrast, mobile overflow);
- the time floor is reached, if BRIEF set one (floors are opt-in; default is a cap);
- the user approved the shots; the branch is committed and ready.

Done early without a floor is fine. Done before a floor means the bar was read too low:
reread references at full size and start another round. At the cap or a usage limit,
finish the round, log it, and report plainly what is still below the bar.

## Never

- Run without git, without `ref/`, or on a partial identity.
- Ask after intake, or block on a prompt.
- Deploy, merge, push or publish without permission written in BRIEF.
- Let your own score decide a stop, or report a number you did not measure.
- Copy one reference element 1:1, or name third-party references in public files.
