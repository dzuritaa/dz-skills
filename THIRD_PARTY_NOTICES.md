# Third-party notices

These skills include local adaptations informed by workflow ideas in the
following repositories, with licenses identified per source. Their instructions were rewritten for my own
projects and for portability across Agent Skills hosts; they
are not blind copies.

## garrytan/gstack

- Source: https://github.com/garrytan/gstack
- Reviewed commit: `f0cd9f8c4b453c1eadd714e4149174ee01179eae` (VERSION 1.99.0.0, MIT, Copyright (c) 2026 Garry Tan).
- Local adaptations, 2026-11-10: `dz-qa-pass`, `dz-test-audit`, `dz-weekly-review` (new);
  `dz-review-change`, `dz-tdd-slice`, `dz-grill-plan`, `dz-technical-writing` (handoff reference),
  `dz-spec` (two checklist items); `hooks/dz-guard.py` (command families only).
- Each adapted skill carries `SOURCES.md` and the full MIT text in `licenses/gstack.txt`.
- No upstream code, binaries, preamble, telemetry, browser runtime or hooks were imported.
  Review and file hashes: `reviews/gstack-2026-11-10` (kept in the private source repository).

## Writing-tell sources adapted by dz-humanize

Local adaptation, 2026-11-24, in `skills/dz-humanize`. Ideas were restated and examples
rewritten; no upstream text, manifests or scripts were imported. Per-source details are
in `skills/dz-humanize/SOURCES.md`; review and file hashes in
`reviews/humanizer-2026-11-24` (kept in the private source repository).

- [blader/humanizer](https://github.com/blader/humanizer) at `a32f24407364c74c812b43c15926d638bee1e072`
  (v4.0.0) and `c78047bd4300e5a995d37ae8c7684aa2d53326cd` (v2.1.1). MIT, Copyright (c) 2025 Siqi Chen;
  full text in `skills/dz-humanize/licenses/humanizer.txt`.
- [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) at `8da1f030185bdfe8471220585162991eaeb970e9`.
  MIT, Copyright (c) 2025 Hardik Pandya; `skills/dz-humanize/licenses/stop-slop.txt`.
- [jalaalrd/anti-ai-slop-writing](https://github.com/jalaalrd/anti-ai-slop-writing) at
  `63255f9bbb75a265dc5786a04535cd033f487756`. The README states MIT; the repository has no license
  file at that revision, so only ideas were used, in new wording.
- [mattc95/Humanizer-es](https://github.com/mattc95/Humanizer-es) at `2883d4915df5b51114280d087a4a4195f40caf2a`.
  MIT, Copyright (c) 2026 mattc95; `skills/dz-humanize/licenses/humanizer-es.txt`.

## Gamezxz/pixel-art-studio

- Adapted by `dz-pixel-art`. Its MIT notice (`LICENSE`) and pinned provenance (`SOURCES.md`) travel with the skill.

## mattpocock/skills

- Source: https://github.com/mattpocock/skills
- Reviewed commit: `0ab1b63a410a03d3627979a109c8695de27af954`
- Ideas adapted: grilling, diagnosis, verification, research, prototyping,
  agent-oriented CLIs, setup wizards, technical writing, handoffs, blast-radius
  analysis, TDD, questionnaires, specifications, tickets, and response cleanup.

## cursor/plugins

- Source: https://github.com/cursor/plugins
- Reviewed commit: `51a96e0dd838404da19ba83dc70aa21eef71f868`
- Ideas adapted: code review and agent-readiness workflows.

Consult each upstream repository for its complete license text and history.

## Marketing skill pack

Seven `dz-` marketing skills were adapted on 2026-10-29. Each skill contains a
`SOURCES.md` with pinned file links, a description of local changes, and complete
upstream license texts under `licenses/`. Preserve those notices when copying
an individual skill; the root summary does not replace them.

| Source | Reviewed revision | License | Methods adapted |
|---|---|---|---|
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | `0cd9b3a0ef4c411a1d690419ce843f2a1da32cce` | MIT | Product context, social repurposing, copy, email sequences, partnerships, launches, experiments. |
| [aaron-he-zhu/aaron-marketing-skills](https://github.com/aaron-he-zhu/aaron-marketing-skills) | `452f6dc1dacf295e466496336910db1c9a0ef980` | Apache-2.0 | Video beat sheets, calendars, creator briefs, evidence and missingness. |
| [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) | `2574e29377c7173d0cecffef29a6ecbd7f8ccb5d` | Apache-2.0 (marketing package) | Brand review and executable campaign briefs. |
| [GarrettPetersen/indie-game-marketing-skills](https://github.com/GarrettPetersen/indie-game-marketing-skills) | `ca433a542a6ffd4f48afdb8cf506b0691c36ba93` | MIT | Steam audits, build-to-promise evidence, lifecycle sequencing, source discipline. |

These are rewritten workflow adaptations. They do not include upstream hooks,
connectors, orchestration, registry machinery, or install scripts. The source map
and explicit exclusions are in
`reviews/marketing-2026-10-29/source-map.json` (kept in the private source repository).
No material was imported from the reviewed Alireza social-analyzer or Scayver
skills; the former's engagement-value ROI and the latter's mandatory promotional
instructions were excluded. Garrett's public-copy authorship prohibition was
deliberately removed from the local adaptation: requested drafting is supported.

## Donchitos/Claude-Code-Game-Studios

- Source: https://github.com/Donchitos/Claude-Code-Game-Studios
- Reviewed revision: `05ad7c8a5b8aa2aa86bbd3439ae7cf7295cac418`.
- Adapted on 2026-11-02 under the upstream MIT license.
- Local skills: `dz-game-balance`, `dz-game-playtest`, `dz-game-design-change`.
- Methods adapted: evidence-aware balance analysis, structured playtest findings,
  observed behavior before claiming validation, and downstream design-change review.
- Each skill includes pinned links and adaptation notes in `SOURCES.md`, plus
  the complete upstream MIT notice in `LICENSE`. Keep them together when copying
  or distributing an individual skill.
- Excluded: upstream hooks, agent hierarchy, model settings, runtime config,
  fixed directories and document formats, required director gates, and universal
  prototype time/sample/iteration limits. No game source or assets were imported.

The local instructions adapt to each game's goals and existing sources. They do
not require projects to adopt the upstream template. Validation scope is recorded
in `reviews/game-workflows-2026-11-02/REVIEW.md` (kept in the private source repository).


## Design workflow sources

- Anatomy / Ryan, MIT: conceptual mechanisms, shared models and SVG craft, rewritten
  in [dz-technical-illustration](skills/dz-technical-illustration/SOURCES.md), with
  the full notice in `skills/dz-technical-illustration/licenses/anatomy.txt`.

Other design sources reviewed on 2026-11-05 (Impeccable, Unslop, Taste Skill) apply
to a design skill that is not part of this repository.
