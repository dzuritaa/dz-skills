# Sources and local adaptation

Adapted on 2026-11-24. The skill is a local rewrite for Claude Code, Codex and
Antigravity, not a copy of any upstream skill. No upstream text was pasted; patterns
were restated, examples were rewritten, and Spanish rules were written for Latin
American Spanish. No plugin manifests, validators, scoring gates or install scripts
were imported.

## Adaptation

- Base structure from humanizer v4: one account of why AI text sounds generic,
  strength tiers, the claim-preservation check, the injection guard, file mode, the
  informal-text guard and the wrong-reader pattern.
- From humanizer v2.1.1: the voice step, filler phrases and synonym cycling, limited
  by register and by a no-invention rule its examples did not follow.
- From stop-slop: false agency, narrator from a distance, announcing instead of
  showing, negative listing, permission closers, the pull-quote test and the review
  rubric (optional, not a gate). Its absolute bans (all adverbs, all passives, all
  triads, Wh- openers) became weak signals.
- From anti-ai-slop-writing: a write mode applied while drafting, the rule that
  fabricated specifics are worse than honest vagueness, labeled hypotheticals, the
  staccato counterweight, per-channel formatting and voice questions. Its framing
  around avoiding AI detection, its numeric punctuation quotas and its per-model
  first-word lists were not adopted.
- From Humanizer-es: a starting inventory of Spanish equivalents. Its peninsular
  usage, the curly-quote rule, the one-dash ban that contradicts correct Spanish
  inciso and dialogue use, and examples with invented facts were not adopted. Gerund,
  calque, capitalization and punctuation rules were written locally.

## Pinned sources

### blader/humanizer

- v4.0.0, revision `a32f24407364c74c812b43c15926d638bee1e072`:
  [SKILL.md](https://github.com/blader/humanizer/blob/a32f24407364c74c812b43c15926d638bee1e072/SKILL.md).
- v2.1.1, revision `c78047bd4300e5a995d37ae8c7684aa2d53326cd`:
  [SKILL.md](https://github.com/blader/humanizer/blob/c78047bd4300e5a995d37ae8c7684aa2d53326cd/SKILL.md).
- License: MIT, Copyright (c) 2025 Siqi Chen; full text in
  [licenses/humanizer.txt](licenses/humanizer.txt). At v2.1.1 the README stated MIT;
  the LICENSE file was added later.

### hardikpandya/stop-slop

- Revision `8da1f030185bdfe8471220585162991eaeb970e9`: `SKILL.md`,
  `references/phrases.md`, `references/structures.md`, `references/examples.md`.
- License: MIT, Copyright (c) 2025 Hardik Pandya; full text in
  [licenses/stop-slop.txt](licenses/stop-slop.txt).

### jalaalrd/anti-ai-slop-writing

- Revision `63255f9bbb75a265dc5786a04535cd033f487756`:
  `skills/anti-ai-slop-writing/SKILL.md` and `references/banned-words.md`.
- License: the README states MIT, but the repository has no license file at this
  revision. Only ideas were used, restated in new wording; no text was copied.

### mattc95/Humanizer-es

- Revision `2883d4915df5b51114280d087a4a4195f40caf2a`: `SKILL.md` (a translation of
  humanizer 2.x with stop-slop material).
- License: MIT, Copyright (c) 2026 mattc95; full text in
  [licenses/humanizer-es.txt](licenses/humanizer-es.txt).

Pattern lists in these sources trace back to Wikipedia's "Signs of AI writing"
(WikiProject AI Cleanup). File hashes and the adaptation review are in
`reviews/humanizer-2026-11-24/` (private source repository). Keep this file and the licenses with redistributed
copies. A newer upstream release is not automatically better; re-test behavior
before refreshing.
