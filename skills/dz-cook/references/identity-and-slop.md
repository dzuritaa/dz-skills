# Identity and the slop baseline

The project's identity always wins. The slop baseline only fills what the identity
does not decide.

## Where identity lives

Check, in this order, and record what you found in BRIEF.md:

- the project skill and its brand references (a parent brand and each sub-brand
  can keep their own references);
- theme and token files: `theme.ts`, `tokens.*`, CSS custom properties, `tailwind.config.*`;
- `DESIGN.md`, `PRODUCT.md`, `Documentation/marca/`, `identidad_visual/`, brand manuals;
- the pages already approved and live.

`preflight.py` lists candidates; it does not judge them. Read them.

## Three states

| State | Means | What dz-cook does |
|---|---|---|
| Defined | Palette, typography, logo usage and tone are decided and documented; the references in `ref/` were chosen. | Run. The identity overrides the baseline, including items the baseline bans. |
| Partial | Some decisions exist (for example a logo direction or "no purple"), others are open. | Do not run. List what is missing (palette, type, references, approved logo) and stop. Suggest `dz-prototype` for exploring options. |
| None | No brand, a throwaway or internal tool. | Run with the baseline as the only style rule. |

A brand that uses, for example, teal eyebrows, orange glows and an ivory
(`#FDF8F1`) background has chosen those on purpose. They are identity, not slop.

## Slop baseline

Avoid unless the identity uses it or the user asks:

- eyebrow labels over every heading
- monospace uppercase text as decoration
- a random serif for "elegance"
- purple or violet gradients, purple as a default accent
- beige or ivory as a default background
- `01 / 02 / 03` counters
- glowing orbs, decorative blobs, shockwave rings
- decorative particles, long thin decorative lines
- icon floats, bounces and parallax with no purpose
- em dashes in interface copy
- grey, washed-out color, or oversaturated color the references do not have

## Color

Color is the most frequent mismatch. Compare it every round with `compare.py`, which
reports saturation and brightness deltas per cell. A negative saturation delta means
greyer than the reference. When the whole page reads grey, check overlays, opacity,
filters and image compression before repainting tokens.
