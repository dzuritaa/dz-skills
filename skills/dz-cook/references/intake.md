# Intake

One message, every open question, a default for each, numbered so the user can reply
"defaults" or "3: 4h cap". After this message you do not ask again until the run ends.

## Before you ask

- Run the preflight and read its report. If it blocks, report the blocker and stop:
  no questions until it passes.
- Read the prompt, every file in `ref/`, the project instructions (`README`, `AGENTS.md`,
  `CLAUDE.md`, `PRODUCT.md`, handoffs) and the project skill. Do not ask what they answer.
- A dictated or mixed-language prompt is fine. Keep the user's words and bar; do not
  add requirements they did not ask for.
- If the user already said "decide everything", skip the questions, use the defaults,
  record them in BRIEF.md and start.

## Questions and project-derived defaults

Ask only the open ones. Fill the defaults from the project, not from this table, when
the project defines them.

| # | Question | Default |
|---|---|---|
| 1 | Which pages or screens, and which route or template owns each? | The pages shown in `ref/`. |
| 2 | Recreate the references closely, or match their quality in the project's own identity? | Own references (mockups made for this project): closely. Third-party sites: quality and structure only. |
| 3 | Bar per dimension? | References about 8.5/10, target 9 for layout, typography, color, components, imagery, responsive, interaction. |
| 4 | Time: cap or floor? | Cap of 3h. A floor (for example "at least 8h") only if the user asks; state the per-round cost from round 0 so they know what it spends. |
| 5 | How to start the site locally and how to run its tests? | From the project README or skill. For a Django site: `python manage.py runserver 127.0.0.1:8000` and `python manage.py test --noinput`. |
| 6 | Which flows must keep working? | Every form and HTMX interaction on the pages in scope, plus navigation. |
| 7 | Critic models? | Two critics per round: one on the main model, one on a cheaper model of the same host. |
| 8 | Usage limit to pace against? | None stated: log usage per round if the host shows it, otherwise "not readable". |
| 9 | May I push the branch, open a PR, or deploy? | Commit locally on the run branch. No push, PR, merge or deploy. |
| 10 | Anything that must appear or must never appear? | Nothing beyond the identity and the slop baseline. |

End with: "Si tienes algo más, dímelo ahora. Después de esto trabajo sin preguntar hasta terminar o llegar al tope."
(Use the user's language.)

## Writing BRIEF.md

Copy `templates/BRIEF.md` to `cook/<slug>/BRIEF.md` right after the answers. Keep it short
and in the user's words. Every line steers the run, so delete lines that do not apply.
Record the identity state and its sources, and the exact start and test commands.

Add `cook/*/shots/` and `cook/*/compare/` to `.gitignore` if they are not ignored, and
`ref/` too when it holds third-party material. BRIEF, SHOTS and ROUNDS are committed.
