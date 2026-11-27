# Top-down and 3/4 view

Most "top-down" games use a 3/4 view: the camera looks down at an angle, so objects
show their **top face and front face**, and characters are drawn almost front-on.
True overhead (heads and shoulders only) is rare; isometric is a different grid
(2:1 line steps) and is not covered here. Record the choice in the visual contract and
hold it for every tile, prop and character.

## World rules

- **Faces**: the top face is the lightest plane, the front face one or two steps
  darker; side faces are hidden. A wall is a top-face tile above front-face tiles, with
  a 1-2px contact shadow on the ground at its base.
- **Light** from above (or above and slightly left). Avoid a strong side light: it
  breaks when sprites are mirrored and fights the top/front split.
- **Ground circles** (shadows, pits, rugs) are ellipses, wider than tall. Pick one
  ratio and reuse it.
- **Base and sorting**: an object touches the ground at its lowest rows; that is its
  footprint for collision, and tall parts overlap what is behind. Put the pivot at the
  bottom center (feet) so the engine can sort by y.
- **Shadow**: a small dark ellipse under the feet anchors a character to the ground.
  Keep it out of the sprite (engine-drawn or a separate frame) so it can stay put
  while the body bobs or jumps. A shadow frame with its own pivot raises the
  validator's `changing_pivots` flag; that is expected.
- **Outline**: sprites cross every terrain, so a full dark outline is the safe default
  for characters and pickups; terrain and far props take selective or no outline.

## Characters

Small characters are mostly head. At 16-24px tall: head about half the height, torso
and legs sharing the rest, eyes 1x2px, no neck. Give the legs at least 4 rows so a
step can be shown.

**Directions.** Draw `down` (facing the camera) first, then `side`, then `up` (the
back: hair or helmet, no face). "Four directions" is three drawn sets: mirror `side`
at runtime for the other one (see [engines.md](engines.md)) unless the character is
asymmetric. Eight directions double the work; add diagonals only if the game needs them.

Build each direction from components (head, torso, legs per pose) placed per frame:
the three heads share one outline shape, and the down and up bodies can share torso
and leg parts. At this size the side view tends toward a big head on a thin body;
widen the side torso or narrow the side head so the three views weigh the same.

**Walk** (loop, 4 frames per direction, 120-160ms each): step, stand, opposite step,
stand.

| Facing | Step frame | Opposite step |
|---|---|---|
| down / up | one leg full length, the other 1px shorter (foot lifted toward the camera axis); the arm on the lifted side swings | the same parts with `flip_x` |
| side | legs apart in a stride, front arm forward | same stride, arm back |

- Bob **the head only**, 1px down on step frames. On a sprite this small, lowering the
  whole upper body covers a quarter of the legs and the step reads as a squat.
- Keep the planted foot on the base row in every frame; lift the other foot instead of
  pushing one below the base. The validator's `baseline_shift` flag then stays quiet.
- Tag each direction (`walk_down`, `walk_up`, `walk_side`) and keep all directions in
  one sheet with the same cell and pivot. An idle can be the stand frame, or a
  2-frame head bob per direction.

## Check

Review the sheet, then place the character, props and a wall on a small map of the
real tiles with `tile_map()` and `scene()` (see
[tiles-and-backgrounds.md](tiles-and-backgrounds.md)): faces and light
agree, the character separates from grass and path in grayscale, and sorting by base
row looks right when the character stands in front of and behind a prop.
