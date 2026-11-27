# plan.json format

One file drives layer cutting (`shots`) and the video (`scenes`). All positions are
composition pixels (`width` x `height`, default 1920x1080), whatever the screenshot size.
`check_plan.py` enforces everything below; unknown fields are errors, and any object may carry
a `"notes"` string for intent.

## Top level

| Field | Default | Meaning |
|---|---|---|
| `width`, `height`, `fps` | 1920, 1080, 30 | Composition. Shots must have the same aspect ratio. |
| `perspective` | 1600 | CSS perspective distance. Lower = stronger parallax and distortion. |
| `background` | `#000` | Scene fill behind the backdrop. |
| `fonts` | `[]` | `[{ "family": "Fell", "file": "fonts/x.ttf" }]`, files under `public/`. |
| `look` | | `grain` (0–0.15), `vignette` (0–1), `caption` style defaults (see Overlays). |
| `audio` | `[]` | `[{ "src": "audio/music.mp3", "from": 0, "volume": 0.8, "fadeIn": 15, "fadeOut": 45 }]`, files under `public/`. |
| `shots` | | Layer cutting, below. |
| `scenes` | | The timeline, below. |

## Shots (layer cutting)

```json
"shots": {
  "map": {
    "src": "shots/mid.png",
    "mask": [[1790, 1050, 1920, 1080]],
    "layers": [
      { "name": "panel", "box": [1433, 85, 1904, 939], "kind": "rect", "radius": 12 },
      { "name": "title", "box": [105, 355, 1005, 512], "kind": "text", "threshold": 60 }
    ]
  }
}
```

- `box`: `[x0, y0, x1, y1]`. Hug the element; include its border and outer glow,
  exclude neighbours. Check with `preview_boxes.py`.
- `kind`:
  - `rect`: an opaque crop, and the hole is filled in the backdrop. Use it for panels, cards, dialogs and bars.
  - `text`: a luminance key, with `threshold` (default 55) and `softness` (default 70). Bright pixels become opaque; `invert: true` handles dark text on a light background. Use it only where the text sits on a plain background, otherwise use `rect`.
  - `keep`: a crop with no hole, so the original stays in the backdrop. Use it to pop a copy forward.
- `radius`: rounded corners for `rect`/`keep`, matching the panel's own radius.
- `mask`: areas filled in the backdrop without making a layer (watermarks, cursors,
  "Development Build" labels, personal data).

Outputs `public/layers/<shot>_bg.png`, `<shot>_<name>.png` and `layers.json`. Rerun
`npm run layers` after any change to `shots`.

## Tracks (anything that moves)

A track is a number, or a list of keys `[frame, value]` / `[frame, value, ease]`:

```json
"opacity": [[10, 0], [40, 1], [135, 1], [160, 0]]
"z": [[0, 640], [55, 40, "out"], [150, 40], [195, 660, "in"]]
```

- Frames are scene-local, strictly increasing, and ≤ the scene's `dur`. Values hold before the first key and after the last.
- The ease shapes the segment that ends at that key: `inOut` (default), `in` (accelerate, for leaving), `out` (decelerate, for arriving), or `linear`.
- In camera `x`/`y` a value can be `{"focus": [px, py, z]}`, which centres the screenshot point (px, py) of a plane at depth z. Use it for "push into this panel".

## Scenes

```json
{ "name": "map", "dur": 195, "overlap": 35, "fadeIn": 30,
  "enter": { "type": "smoke", "half": 24, "peak": 0.9, "seed": 0 },
  "background": "#0b0907",
  "camera": { "x": ..., "y": ..., "z": ..., "rx": ..., "ry": ..., "rz": ... },
  "elements": [ ... ], "overlays": [ ... ] }
```

- Each scene starts at the previous scene's end minus `overlap`. Both scenes render during the overlap, and the new one fades in over `fadeIn` frames.
- `enter` is a transition centred on the overlap. Use `smoke` (`half`, `peak`, `seed`, `filter` to tint) or `flash` (`half`, `colors` as three CSS colours, centre to edge), and set `at` to move it.
- `camera` takes x, y (px), z (px toward the viewer: positive pushes in) and rx, ry, rz (degrees). A small `rx` (3–14) gives a tabletop tilt, and `ry` swings it.

## Elements (inside the 3D stage, back to front)

Depth `z`: negative is behind the screen plane, positive is toward the camera. Each plane is
pre-scaled so that at rest, with the camera at 0, it sits exactly where it was in the
screenshot. Keep z between −700 and 700. Planes nearer than the camera (z ≥ 1600 − cam.z)
vanish.

| type | Required | Optional |
|---|---|---|
| `backdrop` | `shot`, `z` | `filter`, `marks`, and the anim fields |
| `layer` | `shot`, `name`, `z` | `dx`, `dy` (move from the original spot), `filter`, `shadow` (default true for rect/keep), `marks`, and the anim fields |
| `image` | `src` (under public/), `x`, `y`, `w`, `h`, `z` | `filter`, `shadow`, and the anim fields |
| `text` | `text`, `x`, `y`, `z` | `w`, `font`, `size`, `color`, `align`, `letterSpacing`, `weight`, and the anim fields |
| `fog` | `z`, `opacity` | `seed` (0–2), `speed`, `offset`, `filter` (tint, e.g. `sepia(1) hue-rotate(220deg) saturate(3) brightness(0.65)`) |
| `dust` | | `count`, `seed`, `color` ("r,g,b"), `zMin`, `zMax`, `focusZ`, `opacity` |
| `tendrils` | `z`, `rise` (0–1 track) | `color`, `glow` ("r,g,b"), `count`, `seed`, `filter` |

The anim fields are all tracks, applied around the plane's own centre: `opacity`, `tx`, `ty`
(px), `rx`, `ry`, `rz` (deg), `scale`, `blur` (px). `z` is a track too, so a plane can rise from
depth.

**Marks** sit on a backdrop or layer and move with it. Coordinates are frame pixels of the
original screenshot.

- `pulse`: `x`, `y`, with optional `color`, `delay`, `size`, `period`. Expanding rings on a point.
- `twinkles`: optional `box`, `count`, `seed`, `color`. Twinkling points.
- `glow`: `x`, `y`, `w`, `h`, with optional `color` and `opacity`. A highlight frame around a button or number.

## Overlays (flat, on top of the stage)

| type | Fields |
|---|---|
| `lamp` | `x`, `y` (CSS %), `color` ("r,g,b"), `power` (0.1–0.3), `flicker` (0 = steady, 1 = candle) |
| `caption` | `text`, `start`, `end` (scene frames), plus style overrides: `font`, `color`, `size`, `y` (centre line), `shade` ("r,g,b" of the halo), `letterSpacing`, `weight`, `transform` |
| `text` | `text`, `y`, with optional `x`, `w`, `size`, `font`, `color`, `align`, `letterSpacing`, `weight`, `opacity` and `blur` tracks |
| `black` | `opacity` track (dip to or from black) |
| `fill` | `color`, `opacity` track |

The whole video gets `look.vignette` and `look.grain` on top.

## Beyond the format

If a shot needs something the format cannot express, add a component to `src/engine.tsx`,
a case in `src/Plan.tsx`, and its fields in `tools/check_plan.py`, in that project. If it is
reusable, port it back to the skill's template and scripts.
