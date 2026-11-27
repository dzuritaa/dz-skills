# Directing the camera and the look

These lessons come from the first prototype: a 29 s trailer built from 2D Unity UI
screenshots of a dark strategy game. It is not a style to copy; set the look from the
project's own identity.

## Scene grammar

Give each scene one idea and one main camera move. These patterns work:

| Pattern | How | Good for |
|---|---|---|
| Establish | Pull back from a high `z` (500–900) to ~40 with `out` ease, with a slight `rx` tilt settling from 12° to 4° | The first view of a screen |
| Drift | Slow `x` pan of 100–200 px plus a small `ry` swing (±3–4°) | Holding while a caption reads |
| Push into a detail | Camera `x`/`y` via `{"focus": [...]}`, with `z` rising 500–700 on `in` ease | Exiting toward the next scene |
| Panel fly-in | A layer's `tx` (600–800 px) and `ry` (−40° → −5°) on `out` ease | A case file or side panel opening |
| Rise from depth | A layer's `z` from −700 to 40 plus `rx` from 20° to 0° | Dialogs, results, rewards |
| Drop-in | A layer's `ty` from −70 to 0 and opacity, staggered 12–15 frames | Cards and lists |
| Text reveal | Opacity 0→1 plus `blur` 10→0 over 25 frames, staggered | Title lines (`text` layers) |

Pacing at 30 fps:

- **Scenes:** 4–7 s each (120–200 frames).
- **End card:** about 3.5 s.
- **Captions:** a scene line of 2–5 words, held at least 70 frames.
- **Overlaps:** 15–35 frames. A smoke `enter` hides a hard match cut, a `black` dip separates acts, and a `flash` marks a climax.

## Depth and framing

| Content | Depth (z) |
|---|---|
| Backdrop | −300 to −500. Further back gives more parallax and more over-scale, so the edges stay hidden. |
| Back fog | Between the backdrop and the UI |
| UI layers | 60–230, spread at least 30 apart so they separate |
| Title text | 130–230 |
| Front fog and dust | 260–350 |

- Keep the camera within ±15° of tilt and ±2° of `rz`. Beyond that the flatness shows.
- A pull-back past the screenshot reveals its edges and the blurry inpaint. If you need a wide
  move, push the backdrop further back.
- Pushing into a layer more than about 2× needs a 2× capture.

## Detail layers per identity

| Identity | Use | Avoid |
|---|---|---|
| Dark, atmospheric (horror, fantasy, archive) | Fog tinted to the palette, warm dust, a flickering `lamp`, grain 0.08–0.1, vignette 0.7–0.8, `tendrils` or `twinkles` when the content says so | |
| Clean product or web (course sites, SaaS) | `glow` marks on the feature being shown, a steady `lamp` (`flicker: 0`), little or no fog, grain ≤ 0.04, vignette ≤ 0.4, a brand-font caption | Candle flicker, horror tints |
| Playful or pixel games | Bright dust, `pulse` marks on interactive spots, quick drop-ins | |

Every caption and on-screen word comes from the product itself (tagline, UI text, store copy)
or from the user. Use the product's own fonts when their license allows video use.

## What to look for in the contact sheet and stills

- **Ghost text in the backdrop** next to a lifted title: lower `threshold`, or use `rect`.
- **Square corners around rounded panels:** set `radius`.
- **Dark seams around a panel:** the box is too large and includes background; tighten it.
- **A cut-off element edge:** the box is too small; widen it.
- **Visible backdrop edges** or a smeared inpaint: reduce the pull-back or rotation.
- **Soft text after a push-in:** recapture at 2×.
- **Effects covering the content:** lower fog opacity or move it behind.
