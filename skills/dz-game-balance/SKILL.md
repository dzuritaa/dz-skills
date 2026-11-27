---
name: dz-game-balance
description: Analyze game balance, economies, difficulty, progression, and dominant strategies against the selected project's intended experience. Use for tuning mechanics or comparing builds and rules, including small experiments with incomplete data. Does not cover game marketing or general code review.
---

# Game balance

Start with the decision the designer needs to make. A jam experiment, a narrative
puzzle, and a persistent strategy game need different evidence and depth.

## Read the project's rules

Find the selected project's current design notes, relevant implementation,
tuning values, tests, and playtest evidence. Use its existing paths and formats;
values may live in code, engine resources, spreadsheets, or paper rules. Do not
require a GDD, data registry, particular engine, or new folder structure.

Distinguish intended behavior, implemented behavior, and player observations.
When they disagree, report the disagreement; neither a stale design document nor
a passing test automatically establishes the desired rule. Trace the actual
formula and its consumers before recommending a numeric change.

Identify the target experience and relevant comparison: viable alternatives,
difficulty, pacing, meaningful trade-offs, mastery, accessibility, or something
else the project values. Symmetry and equal win rates are not universal goals.
If targets are missing, analyze what can be measured and label candidate targets
as proposals. Do not declare the system balanced or block every useful check.

## Choose the smallest useful analysis

Use only the checks that bear on the decision:

- **Combat and abilities:** effective damage, attack cadence, range, downtime,
  survivability, resource costs, positioning, counters, and encounter conditions.
- **Economy and progression:** sources and sinks over time, compounding,
  bottlenecks, unlock timing, resource loops, failure recovery, and pacing.
- **Equipment and rewards:** opportunity costs, synergies, stacking rules,
  encounter-dependent value, and what changes between successive runs.
- **Puzzles, movement, and other mechanics:** information, timing windows,
  control demands, failure costs, and alternative solutions; do not force DPS or
  an economy model onto a game that does not use them.

Calculate from explicit units and assumptions. Include discrete timing, caps,
rounding, randomness, and multiplicative versus additive stacking when material.
Distinguish a mathematically dominant choice from one that wins only under a
particular encounter, policy, or player skill. Deliberate power fantasies and
asymmetric roles are legitimate constraints.

Reuse project-native simulations and tests when available and relevant. For a
simulation, record the revision, starting state, player policy, seeds, horizon,
and measured outcomes. Compare alternatives under comparable conditions; a
scripted policy's wins do not prove fairness, fun, or human difficulty. If no
executable model is available, show inspectable calculations or propose a focused
playtest instead of inventing results.

## Recommend and verify proportionally

Present the important findings with their source, conditions, player consequence,
and uncertainty. Separate measured defects, design trade-offs, untested
hypotheses, and missing evidence. Prefer the smallest tuning experiment that can
resolve the question; avoid redesigning unrelated systems.

For an authorized implementation, change the canonical rule or tuning source,
check important consumers, and rerun the relevant comparison. Preserve existing
parity, save, and test conventions. Otherwise provide a concrete recommendation
and the evidence that would justify it. Save a report only when requested or
already part of the task, using the project's existing location.

State what was evaluated and what remains unknown. Technical correctness,
reachable victories, and player enjoyment are separate conclusions. A finding
can be useful while the overall balance remains unassessed.

Provenance and license: [SOURCES.md](SOURCES.md).
