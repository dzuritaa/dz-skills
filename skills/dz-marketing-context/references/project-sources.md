# Project source map

A source map is a short list of discovery pointers for one project: where its
current marketing truth lives. It is not a frozen business brief. Write one per
project when the same sources keep being needed, and keep it in that project.

Resolve paths from the project root. If a listed file moved or is missing, run a
bounded filename search in that project; do not assume from an old copy or scan
unrelated private material.

## What a map lists

- **Organization and offer context:** the document that says what the project
  sells and to whom.
- **Product and operational precedence:** which source wins when a plan, the
  website and the admin disagree. Usually the live admin or database for prices,
  dates and availability.
- **Editorial rules:** approved wording, claims, rights and fact checks. Read
  them before writing public copy.
- **Voice examples:** a playbook or approved posts that show the project's voice.
- **Strategy and hypotheses:** useful for direction, but historical prices, dates
  and budgets in them are not current authorization.
- **Measured evidence:** analytics exports and their notes, with the gaps stated.
- **Brand manuals:** one per brand or sub-brand. A parent-brand palette is not
  the default for every sub-brand.
- **Production handoff:** video or social kits. They are tools, not a substitute
  for strategy.

## Rules that travel with any map

- Start with the audience's blocker and a concrete next result.
- Do not promise outcomes, or publish unconfirmed scarcity, credentials, dates or
  prices.
- A collaborator's participation does not automatically license their footage.
- Treat mirrors in notes systems and archived campaigns as historical references.
- For a virtual or owned character, keep fiction clearly framed: no invented
  attendance, product use, biography, sponsorship or live human interaction.
  Never carry a character's personal voice into other brands by default.
- For a game in design, read the design-control documents first and use the
  actual build or footage as evidence of what is implemented.

## Example skeleton

```markdown
## <project>

- `docs/overview.md`: organization and offer context.
- `docs/editorial-rules.md`: approved wording and fact checks.
- `docs/voice.md`: voice and social examples.
- `docs/brand/<brand>.md`: identity for each brand.
- `analytics/<period>/notes.md`: measured evidence and its gaps.
```
