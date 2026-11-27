# Animation

Side-view key poses and timing. For 3/4-view walks see [top-down.md](top-down.md);
for tiles see [tiles-and-backgrounds.md](tiles-and-backgrounds.md).

## Setup

Use native-resolution cell coordinates. Frames and tag bounds are **zero-based**,
inclusive. A pivot is a native cell boundary coordinate, so `[16, 30]` is valid for a
32x32 cell; canvas coordinates grow right/down. The default pivot is `(width // 2,
height)`, the bottom edge; for grounded characters put it on the ground line under the
feet, so the lowest foot row is `pivot_y - 1`. Draw side views facing right; engines
usually mirror at runtime, which also mirrors the light. Draw a separate left-facing
set only when the light or an asymmetric detail must stay fixed.

Build a character from components (head, torso, arms, legs per pose, weapon, effects)
and place them per frame. Moving a part is then a coordinate change, and a redesign
is one component edit. Draw a new component when the silhouette of a part really
changes (bent knee, raised arm); 1px offsets alone read as sliding stickers.

Define key poses and timing before in-betweens. For a 32px character, 1px is a real
movement; 2-3px is large. Values below are starting points, not rules.

## Key poses

**Idle** (loop, 4 frames, ~700ms): rest 200-250ms; torso down 1px with head still
(120-150ms); head follows down (200-250ms); torso up while head is still down. Feet
never move. Hair, scarf or cape drift one frame behind the torso.

**Walk** (loop, 6 or 8 frames, 80-120ms each), per side:

| Pose | Legs | Body | Arms |
|---|---|---|---|
| Contact | widest stride, both feet down | middle | opposite to legs, widest |
| Down | front knee bends, back foot lifts | lowest (+1px) | passing |
| Passing | planted leg straight, other foot raised 1-2px | highest (-1px) | neutral |

Then mirror with the other leg in front. Draw leg components per pose and place them
from the hip; bob the upper body. The planted foot must travel backward evenly: its
total travel during contact divided by the frames is the in-engine speed (px/frame).
Check it numerically (heel x + speed x step should stay within ~0.5px) and render the
walk moving over a ground strip at that speed; a contact sheet alone cannot show
sliding against the world.

**Melee attack** (one-shot, 5-7 frames, ~550-700ms):

| Phase | Frames | Body | Timing |
|---|---|---|---|
| Anticipation | 1-2 | weight back 1-2px, chest leans back over the hips, crouch 1px, weapon cocked opposite to the strike | longest hold, 120-180ms |
| Action | 1 | lunge forward 2-3px, chest leans forward; weapon already at its new angle; smear | 40-60ms |
| Impact | 1 | full extension, hit spark at contact point | 80-120ms |
| Follow-through | 1 | weapon passes the target, body still forward | 100-140ms |
| Recovery | 1 | return to the idle pose exactly | 150-200ms |

If only the arm and weapon change between frames, the attack reads weightless: move
torso and head too, and let the head lag one frame. Keep the fist on the grip in every
frame; the guard and grip anchor to the same fist position.

**Smear**: one frame showing the arc swept since the previous frame, thin where the
swing began and thick at the blade, ending at or just behind the blade tip. Do not
leave a full arc on the impact frame; a separate arc beside an extended blade reads
like a bowstring.

**Hurt**: 1-3 frames: flash (`recolor` to a light palette color), whole body including
its base knocked back 1-2px horizontally, settle. Horizontal knockback is not a
baseline problem; keep the base on the ground row. **Jump**:
crouch, stretch on take-off, apex, fall, squash on landing. Baseline flags are
expected there; confirm them instead of "fixing" them.

**Secondary motion**: scarves, capes, hair, plumes and loose straps lag one frame
behind the body, overshoot when it stops and settle on the next frames. Keep their
volume constant between variants.

## Ground contact and cells

Planted feet must stay on the ground row. When the body crouches, lower the upper
body behind the legs or use bent-leg components; never translate whole legs down.
The validator flags `baseline_shift` when the lowest opaque row moves relative to
the pivot inside a tag. For a walk, at least one foot touches the ground every frame.

The helper rejects pixels outside a cell instead of silently cropping. If an attack
needs a wider cell, keep the same body origin relative to the pivot and record it.

## Inspection

Inspect keyframes, a consecutive sequence, and last-to-first for loops. Check volume
drift, disconnected limbs or weapons, disappearing details, palette flicker, pops
and foot contact. JSON records exact integer milliseconds. GIF uses centiseconds:
the exporter accepts multiples of 10ms, at least 20ms, and verifies encoded timing
and repeat policy. Report whether you checked static frames, measured timing, or
actually observed playback.
