---
name: dz-qa-pass
description: Exercise a running web app, site, API, or CLI like a user to find defects, report them with replayable evidence, and optionally fix them in a bounded loop. Use when asked to QA, test the app, click through a flow, or find and fix bugs in a local or preview build. For one known failure use dz-diagnose; for a diff use dz-review-change.
---

# QA pass

Default to report-only. Fix only when the user asked for fixes in this request or approves them after the report.

## 1. Charter

Before probing, write a short charter for each flow: the expected behavior and its source (spec, docs, UI copy, existing tests), the risk, the entrypoint, and when the flow is done.

- Target a local, preview, or test environment. Testing production, real accounts, payments, emails, or publishing needs explicit authorization for that action.
- Use the project's documented start command. If nothing is running and no URL was given, ask instead of guessing a deployment.
- When on a feature branch without a URL, map changed routes, views, components, and commands from the diff and test those flows first.
- Choose depth: **quick** (home and top navigation targets, console errors, broken links, about 3 minutes), **full** (every reachable page or command, 10–15 minutes), or **regression** (full plus comparison with a previous report).

## 2. Probe

Use the browser tools available in the host (T3 preview tools, the built-in or Chrome browser skill, Playwright already in the project) or the HTTP or CLI interface directly. Do not install a browser stack or import real browser cookies.

1. First demonstrate the success path, checking both the visible result and the durable effect (record saved, file written, email queued in a test backend).
2. Then probe one rule at a time: each documented input rule with an input that breaks only that rule; empty, long, and non-ASCII values; back, refresh, and double submit; narrow mobile width; keyboard-only use; console and network errors.
3. Replay every failure from the same starting state before calling it a defect, then reduce it to the smallest reproduction.

Record for each issue: severity, steps, expected versus actual, evidence (screenshot, response, output), and the replay command or steps. Never invent issues to reach a count. Keep screenshots and logs outside the repository unless the project has an ignored artifacts folder. Redact personal data and secrets.

Report before fixing: issues by severity, what was covered, and what was blocked or not tested.

## 3. Fix loop (only when fixes are authorized)

For each issue in severity order:

1. Reproduce and find the cause before editing. An environment problem or unclear expected behavior is not a fix target; report it.
2. Add a regression test at the cheapest real boundary when the project has a runner, using the test value card from `dz-tdd-slice`. Prove it fails for this defect before the fix.
3. Make the minimal fix in the responsible files only.
4. Re-run the regression, the original replay, and the adjacent success path.
5. Classify: **verified** (all rechecks passed), **best-effort** (fixed but could not fully recheck, say why), or **reverted** (the fix caused a regression or did not resolve the issue; undo only this run's change and keep the evidence).

**Stop and check in with the user** every five fixes, immediately after two reverts, as soon as a fix needs a file unrelated to its issue, or when only low-severity issues remain. Stop after 20 fixes regardless.

Do not commit unless the user asked; when they did, commit each verified fix with its regression test and nothing else. Preserve unrelated changes.

## 4. Final report

List issues found, fixed (verified or best-effort), reverted, and deferred; the regression tests added; the coverage achieved and its limits. Local or preview evidence does not prove production behavior.
