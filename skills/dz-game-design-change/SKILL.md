---
name: dz-game-design-change
description: Trace the impact of a proposed or actual game design change across mechanics, levels, narrative, art, audio, UX, implementation, and tests. Use when revising a rule or experience and checking what else must change. Does not require formal GDDs or architecture decision records.
---

# Game design change

Follow the selected game's actual dependencies. A change can cross creative and
technical boundaries even when no formal traceability registry exists.

## Establish the change

Identify the rule or experience before and after the change, its reason, and
whether it is proposed, implemented, or only documented. Use the user's stated
comparison or relevant version history. Do not assume the last repository commit
is the last change to this rule. If the baseline cannot be recovered, assess the
proposal prospectively and state that limitation rather than inventing a diff.

Read the project's current sources of truth and respect their status: an
experimental branch, an implementation detail, and an approved design decision
have different authority. Find the existing design notes, code, scenes, content,
tests, and decisions relevant to the change. Do not require particular paths,
document titles, identifiers, a GDD, or ADRs.

## Trace consequences

Start from direct references, then inspect how important consumers use the rule.
Search synonyms, identifiers, events, resource links, and player flows as needed;
text matches alone do not establish either impact or safety. Consider only the
domains that apply:

- Other mechanics, numerical relationships, progression, and failure recovery.
- Level geometry, encounters, puzzle solvability, tutorials, and checkpoints.
- Narrative meaning, character behavior, pacing, and the intended experience.
- Animation, assets, color/shape cues, audio transitions, and accessibility.
- Controls, UI explanations, localization, and feedback timing.
- Architecture, state ownership, save data, content formats, and platform limits.
- Tests, test recordings, playtest plans, and decisions that assumed the old rule.

Explain important chains in player terms. For example, a movement constraint can
change which spaces are reachable, what the camera must show, and whether a
checkpoint permits recovery. Use the game's actual relationships rather than
treating this example as a required design.

Separate confirmed dependencies from plausible consequences needing inspection
or playtesting. Name what was checked and what was outside the review. No search
matches means no textual references found, not proof of no downstream effects.
When code or a build is unavailable, report the design-side assessment and the
implementation questions that remain open.

## Give a proportional response

Show the change, affected areas, evidence, player consequence, and smallest
necessary follow-up. Keep still-valid decisions intact; identify contradictions
and obsolete assumptions specifically. Use existing decision records if present,
without creating a registry or converting every experiment into an ADR.

For an assessment request, remain read-only. For an authorized implementation,
update the owning sources and important consumers, preserve unrelated changes,
and check the flows the impact analysis identified. Distinguish proposed design,
implemented behavior, and verified behavior in the result. Do not publish, deploy,
or expand the experiment as a consequence of this skill alone.

If the change affects saves, content compatibility, or shared production systems,
include compatibility, recovery, and sequencing proportional to that real impact.
For a disposable local experiment, a reversible change and a focused playthrough
may be sufficient. Do not impose migration procedures on every tuning edit.

Finish with the next decision or action and the remaining uncertainty. Maintain
the project's existing documentation only when that maintenance is requested or
necessary for the authorized implementation; avoid a parallel design document.

Provenance and license: [SOURCES.md](SOURCES.md).
