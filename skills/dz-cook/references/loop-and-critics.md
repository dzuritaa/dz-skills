# Loop, critics and cost

## Choosing the focus

1. Open items in the user feedback inbox.
2. Any failed measured gate from the last round.
3. A shot with a dimension far below the bar.
4. The dimension with the largest total gap across shots.
5. Mobile and the bottom of long pages, which are easy to forget.

Refine one page until it holds up before spreading to the next. A round is 30 to 90
minutes: long enough for a real change, short enough to show progress.

## Critics

- Fresh context: a new subagent with no history, no code, no brief and not your
  score. Do not say who built it or how long it took.
- Input: the side-by-side images from `compare.py` and the rubric with the bar.
- Two per round by default: one on the main model, one on a cheaper model of the same
  host (Claude Code: `Agent` with `model`; Codex: a spawned agent). Different models
  inflate less together.
- Median per dimension. If two critics differ by more than 1.0, add a third.
- Apply the calibration offset. Log raw and calibrated numbers.
- No subagents available: score yourself and write "self-scored" in the ledger.

Prompt:

```text
You are a strict web art director seeing this work for the first time.
Each image row shows a reference screen on the left and a built page on the right.
Score each row from 1 to 10 on: layout, typography, color, components, imagery,
responsive (only rows at phone width), interaction cues. The references score about [8.5].
The bar is [9]. Then list the 3 biggest gaps per row: region, what is wrong, what to change.
End with the single weakest area across all rows.
Format:
S01: layout N, typography N, color N, components N, imagery N, responsive -, interaction N
S01 gaps: 1) ... 2) ... 3) ...
Weakest: ...
```

## Calibration

- The user's estimate is the truth. If critics say 9 and the user says 7, log an offset
  of -2 and apply it to every later median until the user gives a new estimate.
- Blind pair check, when scores look high: show a critic one reference and one render
  without labels and ask which is the built page and why. A confident correct answer
  names the next focus.

## User feedback

Log the user's exact words in the inbox and handle them before critic items. Turn each
into a checklist item and close it only with a shot that proves the fix. If the user
cannot name what is wrong, describe in plain words how you built that part.

## Progress note

After every round, without pausing, through whatever the host offers to reach the user
while you keep working (T3 `send_to_user`, a push notification, or the chat):

```text
Ronda 4 · 2.6h de 3h (tope). Capturas: cook/inicio-2027/compare/r04/all.jpg
Cambios: héroe rehecho con la banda naranja y el titular en dos líneas a 390px.
Notas (mediana de críticos, calibrada): layout 8.4, tipografía 8.1, color 7.6, componentes 8.0.
Medido: tests OK, consola 0, requests 0, contraste 2 fallos (footer), overflow 0; saturación S02 -0.07.
Pendiente del dueño: precio de la Escuela 2027.
Siguiente: color del bloque de clases y contraste del footer.
```

## Cost and pacing

- Round 0 measures what one round costs (minutes, and usage if the host shows it).
  BRIEF records it as the estimate, so a floor of 8h has a known price before it starts.
- Read the clock and, when readable, usage at every round boundary. Log both.
- Ahead of budget: fewer parallel builders. Behind: split independent pages.
- Near a cap or a usage window end: finish the current step, write the ledger and
  commit, so a hard stop never lands mid-change.
- If the host offers a self-paced loop or goal mode, make its done condition the Stop
  check so it does not re-prompt in circles.

## Long runs

- The ledger is the handoff: another agent must be able to continue from BRIEF,
  SHOTS and ROUNDS alone. Write entries a stranger could act on.
- Commit at the end of every round with named paths only (`git commit <paths>`),
  never `-a`, and keep "Best so far" pointing at the best round's commit.
- When the user writes "continue", run the next round. Do not answer with a recap.
