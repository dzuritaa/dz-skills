# Web harness

Build it in round 0 and reuse it every round. Everything runs against the live local
server, never against production.

## Tools

- Python 3.10+ with Pillow 9.1+ (`compare.py`, `preflight.py`).
- Node 18+ and Playwright (`web_check.mjs`). Install nothing in the project. Use the
  project's own Playwright if it has one; otherwise the shared tool folder, once:
  `npm i --prefix ~/.cache/dz-cook playwright@1.63.0` and, only if no browser is cached,
  `npx --prefix ~/.cache/dz-cook playwright install chromium`. Resolution order:
  `--playwright <dir>`, `$DZ_COOK_PLAYWRIGHT`, the project, `~/.cache/dz-cook`.

## Start the site

Use the start command from BRIEF.md in the background, bound to `127.0.0.1`, and wait
until the base URL answers before checking. For Django projects use the test or
development settings with the console email backend, so flows never send real mail.
Stop the server you started when the run ends.

## SHOTS.json

Copy `templates/SHOTS.example.json`. One shot per reference screen, plus a 390px
mobile shot per page. Viewport size matches the reference's aspect so the comparison
is fair; `fullPage` only when the reference is a full-page capture.

```json
{
  "shots": [
    {"id": "S01", "ref": "ref/inicio-desktop.png", "route": "/", "viewport": [1440, 900],
     "steps": [{"click": "#cookie-accept"}],
     "take": "hero composition and the orange band rhythm", "watch": "headline wrap at 1280"}
  ],
  "flows": [
    {"id": "F01", "route": "/escuela/", "viewport": [390, 844],
     "steps": [{"fill": ["#id_email", "cook-test@example.com"]}, {"click": "form button[type=submit]"},
               {"expectText": "Gracias"}]}
  ]
}
```

Steps: `click`, `fill` [selector, value], `select` [selector, value], `press` [selector, key],
`waitFor` selector, `expectText` text, `expectUrl` substring, `scroll` (`"bottom"` or a
pixel offset), `wait` ms (at most 5000). Selectors are Playwright selectors.

## web_check.mjs

```sh
node SKILL_DIR/scripts/web_check.mjs --shots cook/<slug>/SHOTS.json \
  --base http://127.0.0.1:8000 --out cook/<slug>/shots/r03 --links
```

For every shot and flow it opens the page in a fresh context, runs the steps, captures
`<id>.png`, and measures:

| Gate | Fails when |
|---|---|
| console | a console error or uncaught page error |
| requests | a failed request, or a same-origin response with status 400 or more |
| overflow | the page scrolls horizontally |
| contrast | visible text below WCAG AA (4.5:1, or 3:1 for large text) against a solid background; text over images or gradients is reported as "not measured" |
| steps | a step or an expectation in a flow fails |
| links | (`--links`) a same-origin link from any checked page answers 400 or more |

It writes `report.json` in the output folder and prints a summary. Exit code 0 means
every gate passed, 1 means a gate failed, 2 means a setup or usage error. It refuses
non-local base URLs unless `--allow-remote` is given for a preview environment the
user named in BRIEF.

The contrast check is an approximation over computed styles. It is a measured gate,
not a full accessibility audit; say so when reporting.

## compare.py

```sh
python3 SKILL_DIR/scripts/compare.py --out cook/<slug>/compare/r03/all.jpg \
  --json cook/<slug>/compare/r03/color.json \
  ref/inicio-desktop.png cook/<slug>/shots/r03/S01.png ref/inicio-movil.png cook/<slug>/shots/r03/S02.png
```

Pairs are reference first, then render: one row per pair, reference left. Each cell is
fitted into the same box without stretching. For each pair it measures mean and worst
saturation and brightness deltas on a 4x4 grid (render minus reference) and warns when
the aspect ratios differ by more than 2%. These numbers are measured; similarity
scores from critics are eyeballed.

## Project tests

Run the project's own suite every round (for a Django site:
`python manage.py test --noinput` and `python manage.py check`).
A red suite is a failed round. Add a regression test when a round breaks and fixes a
behavior, following `dz-tdd-slice` if available.
