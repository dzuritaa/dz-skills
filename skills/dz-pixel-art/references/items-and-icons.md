# Items and icons

An icon is read in a UI slot, next to other icons, at one glance. Design the set, not
the single image: the slot color, the cell and the outline policy come first.

## Set contract

- **Cell and margin**: one cell size per set (16, 24 or 32). Leave a 1px empty margin
  on every side so outlines never touch the slot frame. Redraw for a larger size; do
  not enlarge a 16px icon 2x beside native 32px art (mixed pixel density).
- **Slot ground**: find the color the icon sits on and export with
  `review_ground="<that color>"`, so `review.png` shows the set on it. A near-black
  outline disappears on a dark slot; then use a lighter or selective outline, or give
  the slot a mid-value plate.
- **Weight**: the opaque shape of each icon spans most of the cell on its long side
  (about 11-14 of 16px), with the mass centered. Filled area will still differ (a bow
  is thinner than a shield); what must match is the span and the margin. A small key
  beside a full-cell heart looks like two sets.
- **Light**: one direction for the whole set, normally upper left.

## Drawing one icon

1. **Silhouette**: one object, largest readable shape. Put long objects (sword, wand,
   key, bone) on a diagonal: it uses the cell and reads more dynamic than vertical.
   Exaggerate the identifying feature (key teeth, flask neck and cork, sword guard)
   over real proportions.
2. **Values**: 3-4 steps per material plus one highlight cluster. Materials differ by
   contrast more than by hue:

   | Material | Treatment |
   |---|---|
   | Metal | widest value range; lightest pixel next to a dark one; hard edges |
   | Glass | pale rim on the light side, one white glint, contents visible with a lighter surface row |
   | Liquid, gem | saturated mid, highlight top-left, darker lower right; gem facets as flat planes |
   | Gold | yellow light, orange shadow (shift hue, not only value) |
   | Wood, cloth, leather | narrow range, soft steps, no white |
3. **Interior lines**: draw facets and seams with the darker shade of that material,
   not the outline color; ink inside a 16px icon turns into bars.

## Checks

Export the set as one asset, **one frame per icon named by item id** (no tags), pivot
at the cell center. `review.png` then shows the whole set side by side, each icon
labelled with its name.

- **Silhouette sheet**: fill each rendered frame with one color and look at the row.
  Every icon must be identifiable, and no two alike:

  ```python
  flat = Image.new("RGBA", frame.size, "#181425"); flat.putalpha(frame.getchannel("A"))
  ```
- At 1x: is the identifying feature still there? Features under 2px or one value step
  from their neighbor vanish.
- Margins, occupied area and light direction are consistent across the row.

## Variants and states

- Build tiers and flavors from one component with `recolor` (see the command in
  validation-and-export.md). Recolored variants share a silhouette, so color is their
  only cue: change a shape detail too (flask shape, a mark, a rune) when the game
  must not depend on hue alone.
- Selected, disabled and cooldown states belong to the engine (modulate, shader,
  overlay) unless the style needs drawn frames.
- A world pickup can animate with 2-4 frames: a 1px bob (layer `offset`) or a glint
  crossing the object, then a long hold. Give it a tag; the inventory icon stays a
  single frame.
