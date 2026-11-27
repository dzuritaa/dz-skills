---
name: dz-game-playtest
description: Plan game playtests or interpret supplied observations, recordings, and run reports to guide design iteration. Use to test comprehension, controls, game feel, pacing, tactical choices, or experimental mechanics. Automated smoke checks alone do not constitute a human playtest.
---

# Game playtesting

Adapt the test to the game, its stage, the available participants, and the design
question. Support paper prototypes, browser experiments, and engine builds without
requiring a studio process or a complete GDD.

## Identify the task and evidence

For a plan, find the current mechanic, build or rules, intended experience, and
decision the result should inform. For an analysis, read the supplied notes,
recording, telemetry, or exported report before drawing conclusions. Preserve the
project's language and existing reporting format.

Distinguish an untested plan, a blank template, an automated run, a designer's own
playthrough, and an observed participant session. Identify build/version, platform,
input method, starting state, and session conditions when available. Mark missing
context rather than reconstructing it from guesses. A screenshot or action log
does not establish what the player understood or felt.

## Plan the smallest informative session

Choose one decision or a small related set of questions. Define what the player
will attempt, what to observe, what would challenge the hypothesis, and what the
result would change. Derive success criteria from the project's goals. If no
threshold exists, propose one explicitly or keep the test exploratory.

Keep setup, player instructions, observation, and debrief proportional. Test the
relevant loop: a reward's value may require another encounter; a movement
experiment may need only a short obstacle course. Menus, final art, campaigns,
and broad demographic samples are not prerequisites unless the question needs
them. Select participants and session length for the uncertainty and practical
constraints, not a universal quota or time limit.

Choose observation deliberately. Silent play reveals unaided comprehension and
flow; think-aloud can expose reasoning but changes pacing. Record assistance,
prior knowledge, debug shortcuts, and interruptions because they affect the
interpretation. Ask neutral questions about specific moments, rather than asking
players to confirm the intended experience.

When comparing variants, keep the encounter and starting conditions comparable
and account for learning/order effects where practical. A later victory alone
does not establish that the new item or tuning caused it.

## Analyze what actually happened

For each important finding, retain the observed action or direct feedback, its
context, the designer's interpretation, and confidence or alternative explanations.
Distinguish a reproducible defect, comprehension friction, balance concern,
presentation issue, and preference only when that distinction changes the next
action. Never invent quotations, elapsed time, participant counts, or emotions.

Use counts with their denominators and conditions. Treat missing or truncated
logs as incomplete coverage, not zero events. A single session can expose a
blocker; it does not establish population-wide difficulty, retention, or appeal.
Readiness to proceed can remain unknown even when some findings are actionable.

Prioritize by player consequence and the decision under test. Recommend a small
change or next test, naming what observation would support or reject it. Do not
automatically rewrite the GDD, tune numbers, or turn every comment into a feature.
Implement requested changes within the user's scope; use existing issue and
design records when maintaining them is part of the task.

## Keep technical evidence distinct

For a claim about a visible or interactive change, run and observe the relevant
flow with available tools when possible. A parse check, build, or screenshot
alone cannot prove interaction, timing, audio, or fun. Capture the evidence suited
to the claim and use the project's artifact conventions. State what could not be
run or observed; do not label an unplayed build as player-validated. An AI review
or simulated player is exploratory evidence, not a human participant session.

Return a usable plan or a concise findings report, according to the request.
Report in the conversation unless a saved artifact is requested or already
authorized; do not create a mandatory QA directory or sign-off workflow.

Provenance and license: [SOURCES.md](SOURCES.md).
