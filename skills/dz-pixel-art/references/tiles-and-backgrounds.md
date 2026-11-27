# Tiles and backgrounds

Keep terrain, props and backgrounds at the project's pixel density, with the character
at its world scale. Decide the view first: side view, or top-down / 3/4
(see [top-down.md](top-down.md) for that projection).

## Tiles

Export tiles with `usage="tile"`, one frame per tile named by its role, usually with
`padding=0`. Game tile sheets contain only asset pixels: no checkerboard, grid or labels.

**Texture or transition set.** A tile that repeats against itself is a texture. A set
that joins two terrains (grass to dirt, floor to water) is a transition set. A grass
tile that repeats cleanly says nothing about its edge against dirt, a wall or a corner.

- *Texture*: fill with the base color, then scatter a few small motifs (tufts, pebbles,
  cracks) one or two value steps from the base. Seed the scatter so it is reproducible.
  Draw 2-3 variants with different motifs and mix them in the map; a strong motif in a
  single tile shows as a grid.
- *Transition*: decide the scheme before drawing, because it fixes the tile count:
  edges plus outer and inner corners for hand-placed maps, or the layout the engine's
  autotile mode expects (corner-matching and side-matching sets need 16 tiles, the full
  corner-and-side "blob" 47). Draw the smallest set that covers the maps actually
  planned. The upper terrain overlaps the lower with a broken edge and a 1px darker lip
  or shadow; a straight boundary reads as two rectangles.
- *Bond patterns* (brick, planks): the period divides the tile size, and half-units
  continue across the edge.

**Inspect** with real neighbors, not in isolation:

1. `tile_preview(image)` renders a 3x3 repetition of one tile: look at 1x and enlarged
   for seams, directional stripes and repeated motifs.
2. Build a small map with the intended neighbors (surface over fill, variants mixed,
   corners, walls) using `tile_map()`, place a character and props on it with `scene()`,
   and view it with `color_and_gray()` (all in validation-and-export.md). In `review.png`
   the three grounds say nothing about opaque tiles; use it to read the labelled set.

Matching opposite pixel columns is neither necessary nor sufficient for a seamless
tile. Atlas padding is separate from art; padding without extrusion does not prevent
bleeding under filtered sampling (see [engines.md](engines.md)).

**Local light** (torches, windows, lava): draw lit variants of the floor and wall tiles
for the cells around the source, warmer and one step lighter, with an irregular rounded
edge; a lit square reads as a different floor. An engine light can replace them.

## Backgrounds

A background must lose to the gameplay layer. Sprites and pickups own the widest
contrast, the darkest darks and the most saturated colors.

- **Value band**: give each depth layer a narrow value range, and keep the band behind
  the play area away from the sprites' main values. Farther layers are lighter, cooler
  and lower in contrast in daylight (darker and flatter in caves or at night).
- **Detail**: larger shapes and fewer colors with distance; no outlines on far layers.
  Keep busy silhouettes (tree lines, windows) out of the height where characters stand,
  or lower their contrast.
- **Sky**: a few wide bands with broken edges. A smooth many-step gradient bands and
  eats the palette; dithering is a style choice.
- **Build from parts**: large canvases are unreadable as text rows. Use `rect`,
  `polygon` and `ellipse` for masses, small `bitmap` components (cloud, tree, window)
  stamped with `use`, and a seeded random generator for placement.
- **Parallax**: one frame per depth layer in the same canvas size (`sky`, `far`, `mid`,
  `near`), each transparent where the layers behind show. For horizontal scrolling,
  make the canvas width the repeat period and check the wrap by placing two copies side
  by side.

**Check**: composite the layers, add the real gameplay sprites with `scene()`, and view
the result with `color_and_gray()`. Where a sprite's main value matches the layer
behind it, shift the layer, not the sprite. This composed scene, not `review.png`, is
the review of an opaque background.
