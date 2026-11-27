# Sources and local adaptation

Adapted on 2026-11-10. The text is a local rewrite for Claude Code, Codex and Antigravity, not a copy of the upstream skill. No upstream scripts, binaries, preamble, telemetry, update checks, browser runtime or hooks are installed.

## Adapted

Scope check against stated intent, quote-or-downgrade evidence gate, sibling sweep at other call sites, stale-documentation finding, and a security evidence rubric (attacker-controlled entrypoint, boundary crossing, impact, challenged controls; severity, confidence and evidence state kept separate).

## Pinned source

garrytan/gstack, revision `f0cd9f8c4b453c1eadd714e4149174ee01179eae` (VERSION 1.99.0.0). License: MIT; full text in [licenses/gstack.txt](licenses/gstack.txt).

- [review/SKILL.md](https://github.com/garrytan/gstack/blob/f0cd9f8c4b453c1eadd714e4149174ee01179eae/review/SKILL.md)
- [cso/SKILL.md](https://github.com/garrytan/gstack/blob/f0cd9f8c4b453c1eadd714e4149174ee01179eae/cso/SKILL.md)

File hashes and the adaptation review: `reviews/gstack-2026-11-10/` in the author's private source repository. Keep this file and the license with redistributed copies. A newer upstream release is not automatically better; re-test behavior before refreshing.
