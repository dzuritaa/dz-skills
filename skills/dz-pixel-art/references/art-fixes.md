# Art fixes: symptom, cause, correction

Use this after each render pass. Look at the 1x row of `review.png` first, then the
enlarged rows.
Grids use `o` outline, `c` light, `b` mid, `d` shadow, `.` transparent.

## Form and value

**Pillow shading**: shading follows the outline inward instead of the light, so the
form looks inflated and flat. Pick a light direction and shade planes away from it.

```
before      after (light upper-left)
oooooooo    oooooooo
oddddddo    occbbbbo
odbbbbdo    ocbbbbdo
odbccbdo    obbbbbdo
odbbbbdo    obbbbddo
oddddddo    obdddddo
oooooooo    oooooooo
```

**Muddy or merged parts**: neighboring parts share one value, e.g. helmet, torso
and arm in the same blue. Check `image.convert("L")` at 1x. Give the focal part
(head, weapon) the lightest values, step the torso one shade darker, and darken
far-side limbs one step more (`recolor` chain: shadow -> deepest, mid -> shadow,
light -> mid; recolor darkest first).

**Uneven line steps (jaggies)**: step lengths jump around (1, 2, 1, 3), so the line
looks broken. Use equal steps or a smooth progression (1, 1, 2, 2, 3).

```
before      after
o.......    oo......
.oo.....    ..oo....
...o....    ....oo..
....ooo.    ......oo
```

**Banding**: parallel color stripes that copy the outline's steps make the form look
striped. Offset cluster edges, vary cluster sizes, or merge one band.

**Noise**: pixels with no role. Remove only those that are not eyes, glints,
sparks, rivets or intentional thin details. The validator flags only floating
specks (no opaque 4-neighbour); single off-color pixels inside a shape are your
call, so look for them in `review.png` at 1x.

**Outline lost on dark backgrounds**: a near-black contour vanishes on the game's
dark areas (check the dark row of `review.png`). Use a selective outline (darker
shade of the adjacent fill instead of one black), add a 1px rim light on the side
facing the light, or lighten the outline color slightly.

**Flat round forms** (slimes, heads, rocks): one fill with a darker ring reads as a
sticker. Shade by planes: shadow color on the whole shape, mid shape shifted 1px
toward the light, a smaller light shape shifted 2px, one highlight cluster; let the
terminator (light/shadow edge) be diagonal, not vertical. Each lighter tone is an
*inset* of the previous one, trimmed on the side away from the light, so it never
crosses the silhouette: draw tones as `bitmap` rows (as below), or as successively
smaller `ellipse` bounds pulled toward the light.

```
shadow first   + mid inset     + light inset   + highlight
..dddd..       ..bbbd..        ..ccbd..        ..cwbd..
.dddddd.       .bbbbdd.        .ccbbdd.        .ccbbdd.
dddddddd       bbbbbbdd        cbbbbbdd        cbbbbbdd
dddddddd       bbbbbbdd        bbbbbbdd        bbbbbbdd
.dddddd.       .bbbbdd.        .bbbbdd.        .bbbbdd.
..dddd..       ..dddd..        ..dddd..        ..dddd..
```

**Detail that dies at 1x**: features smaller than 2px or one step away from their
neighbor's value disappear at native size. Enlarge, raise contrast, or remove.

## Animation

**Weightless attack**: only the arm and weapon change between frames. Move the body,
and split the torso into chest and waist components so the chest (with head, shoulder
and arm) can lean 1-2px back in anticipation and forward on the strike:

| Frame | before: torso dx, dy | after: torso dx, dy | head lag |
|---|---|---|---|
| anticipation | 0, 0 | -1, +1 | 0 |
| cocked hold | 0, 0 | -2, +1 | +1 lower |
| smear | 0, 0 | +2, +1 | -1 (catches up) |
| impact | 0, 0 | +2, +1 | +1 |
| follow-through | 0, 0 | +1, +1 | +1 |
| recovery | 0, 0 | 0, 0 (idle pose) | 0 |

**Sinking or floating feet**: the whole leg moved with the body bob. Place legs from
the hip with per-pose leg parts, or keep legs fixed and lower only the upper body.
The validator's `baseline_shift` flag catches this; a build script can assert that the
lowest opaque row equals `pivot_y - 1` on every grounded frame.

**Detached weapon**: the grip sits 1-2px away from the fist after a pose change.
Anchor each weapon component to the fist coordinate of that frame's arm component.

**Floating smear or bowstring**: the arc does not reach the blade, or a full arc is
left beside an extended blade. Draw the smear only on the action frame, ending at the
blade tip and thickest there.

**Stiff loop**: everything moves on the same frame. Offset secondary parts (head,
scarf, cape) by one frame and give them their own variants.

**Sliding stickers**: a part is only translated where its shape should change
(knee bend, arm raise). Draw the new pose as its own component.

## Icons

**Uneven set**: one icon fills the cell and another is a thin sliver, or margins differ.
Fix the cell margin (1px) and bring every icon to a similar occupied area and center.

**Barred interior**: outline-colored lines inside a small icon (gem facets, seams) read
as bars. Redraw them with the darker shade of the same material.

**Twin silhouettes**: recolored variants are told apart by hue alone. Change one shape
detail per variant when the game cannot rely on color.

## Tiles and backgrounds

**Visible grid rhythm**: one strong motif repeats every tile. Spread motifs at
irregular positions, make 2-3 variants with different motifs, and mix them in a map.

**Floating surface**: a grass or snow cap has no transition into the fill below.
Add a darker root/shadow band and break its lower edge so it overlaps the fill.

**Mismatched bond**: bricks or planks change width at the tile edge. Keep the bond
period a divisor of the tile size and continue half-bricks across the edge.

**Sprite lost in the background**: in grayscale the character has the same value as
the layer behind it. Move that layer's values (lighter and flatter in daylight), keep
the darkest darks for gameplay, and clear busy shapes from the character's height.

## Top-down

**Squatting step**: the whole upper body drops 1px on a 16-24px character and the legs
almost vanish. Bob only the head; keep the torso in place.

**Flat wall**: top and front faces share one value, so the wall reads as floor. Make
the top face the lightest plane, the front one or two steps darker, and add a contact
shadow at the base.
