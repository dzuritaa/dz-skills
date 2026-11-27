# Sources and local adaptation

Adapted on 2026-11-10. The text is a local rewrite for Claude Code, Codex and Antigravity, not a copy of the upstream skill. No upstream scripts, binaries, preamble, telemetry, update checks, browser runtime or hooks are installed.

## Adapted

Charter per flow, success-first probing, one-rule-at-a-time inputs, replay before calling a defect, regression-before-fix, verified / best-effort / reverted classes and the self-regulation stop rules. The deadline and evidence helpers, the Aside browser, cookie import, report templates and the 50-fix cap were not adopted; the cap is 20 here.

## Pinned source

garrytan/gstack, revision `f0cd9f8c4b453c1eadd714e4149174ee01179eae` (VERSION 1.99.0.0). License: MIT; full text in [licenses/gstack.txt](licenses/gstack.txt).

- [qa/SKILL.md](https://github.com/garrytan/gstack/blob/f0cd9f8c4b453c1eadd714e4149174ee01179eae/qa/SKILL.md)
- [qa/sections/exploratory.md](https://github.com/garrytan/gstack/blob/f0cd9f8c4b453c1eadd714e4149174ee01179eae/qa/sections/exploratory.md)
- [qa/sections/qa-patterns.md](https://github.com/garrytan/gstack/blob/f0cd9f8c4b453c1eadd714e4149174ee01179eae/qa/sections/qa-patterns.md)

File hashes and the adaptation review: `reviews/gstack-2026-11-10/` in the author's private source repository. Keep this file and the license with redistributed copies. A newer upstream release is not automatically better; re-test behavior before refreshing.
