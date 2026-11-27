# Cook ledger: [project] / [slug]

Copy to `cook/<slug>/ROUNDS.md`. Keep the header current, one entry per round, newest
last. Label every number measured or eyeballed.

Started: [YYYY-MM-DD HH:MM TZ] | Time: cap [3h] / floor [none]
Bar: layout [9] | typography [9] | color [9] | components [9] | imagery [9] | responsive [9] | interaction [9]
Calibration offset: [none yet] (from [user estimate, date])
Gate: shots approved [no] | branch ready [no]
Best so far: round [N], commit [sha], `cook/[slug]/compare/r[NN]/`

## Decisions

Made without asking, one line each.
- [time] [decision], because [reason]

## Needs owner

Never waited on. Work continued elsewhere.
- [time] [what is needed: fact, approval, permission] | [open / resolved: answer]

## User feedback inbox

Exact words. Close only with a shot that proves the fix.
- [time] "[quote]" | round [N] | [open / done, proof: path]

---

## Round [NN]

Time: [start] to [end] | elapsed [h] | usage [value or "not readable"]
Focus: [shot and dimension or gate], because [feedback / failed gate / lowest score]

Changes:
- [what changed, file]

Measured (command and result):
- tests: `[command]` -> [pass / N failures]
- web_check: console [n], requests [n], overflow [n], contrast [n fails, n not measured], flows [n/n], links [n]
- color: [S01 saturation -0.03 brightness +0.01 ...]

Scores, eyeballed: calibrated critic median ([n] critics, [models])

| Shot | Layout | Type | Color | Comp. | Imagery | Resp. | Interact. | vs last |
|---|---|---|---|---|---|---|---|---|
| S01 | | | | | | | | |

Raw medians: [ ] | Own score (never decides): [ ]
Not checked this round: [what and why]
Top gaps: 1) [ ] 2) [ ] 3) [ ]
Commit: [sha] | Progress note sent: [time]
Stop check: bar [no] | gates [no] | floor [n/a] | approved [no] -> [next round / stop: reason]
Next focus: [ ]
