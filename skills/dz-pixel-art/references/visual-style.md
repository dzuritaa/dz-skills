# Project visual contract

Preserve an existing canonical brief. For a new multi-asset set, this optional
`art/pixel/style.json` shape is useful; it is a project record, not an engine format:

```json
{
  "native_cell": [32, 32],
  "tile_size": [16, 16],
  "icon_cell": [16, 16],
  "perspective": "side",
  "palette": ["#181425", "#3a4466", "#63c74d", "#ffffff"],
  "max_colors": 16,
  "alpha_mode": "binary",
  "outline": "selective, 1px",
  "light": "upper left",
  "background": "dark blue stone",
  "display_scale": 4,
  "pivot_convention": "feet center, coordinates in native cell",
  "references": []
}
```

`perspective` is `side`, `top-down-3/4` or another named projection; `background` is
what the art sits on (level, UI slot). Changing one piece does not rewrite the shared
style: record a deliberate exception next to that piece. Native cell, tile and icon
sizes may differ; keep one pixel density and world scale instead of forcing every
object into the same dimensions.

## Palette

Use the palette already in the project. When there is none, either adopt a published
palette (record its name, author, source and terms) or build a small one:

1. List the materials the set needs (skin, metal, wood, foliage, stone, one accent).
2. Give each a **ramp** of 3-4 steps. Shift hue along the ramp, not only brightness:
   shadows lean cool (blue, purple), lights lean warm (yellow); saturation peaks in the
   middle steps. Example: `#733e39 -> #f77622 -> #feae34 -> #fee761` for gold.
3. Share colors between ramps: one outline dark, one near-white, and neutral steps
   that serve two materials. 12-20 colors cover a small game; one icon uses 4-8.
4. Check the ramps in grayscale: steps are clearly apart, and materials that touch do
   not share the same values.
5. Try the palette on the intended background before drawing the set.

`mix(a, b, amount)` drafts an in-between color; adjust it by eye and add it to the
declared palette. A named console palette is a color choice; real hardware limits
(colors per sprite, per tile) apply only when the brief asks for them.

## Review order

1. Silhouette: subject, pose and negative space read at 1x on the intended background.
2. Values: large light/dark groups separate body parts and important objects.
3. Form: clusters and light describe planes; avoid accidental pillow shading.
4. Edges: deliberate step rhythms, appropriate contour thickness, no unintended halos.
5. Detail: concentrate meaningful texture and features where they survive at 1x.

For concrete corrections see [art-fixes.md](art-fixes.md). One-pixel eyes, highlights,
sparks, wires and antennae can be intentional: inspect them before removing them. Flat
color, no dithering, warm shadows or several lights can all fit a chosen style;
automated statistics are evidence for a review, not acceptance thresholds.

For references, record creator, source and license when known. Code licenses do not
license source images. Keep private references in the project, not in this skill.
