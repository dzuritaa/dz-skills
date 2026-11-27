# Authoring, source schema and export

## Python authoring

A build script finds the skill through the `SKILL_DIR` environment variable (set it to
the skill folder when you run the script); do not hardcode an installation path.

```python
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["SKILL_DIR"]) / "scripts"))
from pixel_art import Sprite, export_asset

INK, GREEN, LIGHT, WHITE = "#181425", "#3e8948", "#63c74d", "#ffffff"
KEYS = {"o": INK, "g": GREEN, "l": LIGHT, "w": WHITE}
s = Sprite(16, 16, palette=[INK, GREEN, LIGHT, WHITE], max_colors=4, pivot=(8, 15))
s.component("body", 10, 7).bitmap(0, 0, """
..oooooo..
.ollggggo.
olwggggggo
olgggogggo
oggggggggo
oggggggggo
.oooooooo.
""", KEYS)
s.component("eye", 1, 1).pixel(0, 0, WHITE)
s.new_frame("idle_0", 160).layer("body").use("body", 3, 8)
s.layer("face").use("eye", 9, 11)
s.new_frame("idle_1", 120, copy=True).layer("face").offset(0, 1)  # eye dips; body stays planted
s.tag("idle", 0, 1, loop=True)
export_asset(s.project, Path("art/pixel/slime"), scale=4, gif=True, gif_tag="idle", overwrite=True)
```

Re-run after each art pass; `overwrite=True` replaces previous exports. The build script
is canonical and `source.json` is its generated record; hand-edit JSON only without a script.

- `Sprite(width, height, palette=None, max_colors=16, pivot=None, alpha_mode="binary",
  usage="sprite")`. `palette` empty means unconstrained; `max_colors` limits the distinct
  colors rendered across all frames (and the palette size). The default pivot is the
  bottom centre. Use `usage="tile"` for tile sheets.
- `new_frame(name, duration_ms=100, copy=False, pivot=None)`: no frame exists until it is
  called. `copy=True` duplicates the selected frame's layers (including offsets); `pivot`
  overrides the sprite pivot for that frame. `frame(index)` reselects a zero-based frame.
- `layer(name, offset=None, visible=None)` selects or creates a layer; layers composite
  in insertion order. `offset(dx, dy)` **sets** (does not add to) the selected layer's
  offset; a copied frame inherits it, so `offset(0, 0)` resets it.
- `component(name, w, h)` selects a reusable part with its own canvas; drawing calls
  go there until `layer()`, `frame()` or `new_frame()`. Editing a component later
  updates every frame that uses it.
- `use(name, x, y, flip_x=False, flip_y=False)` places a component's top-left at x,y.
  Flips mirror inside the component's box. Components may use other components.
  Every component is validated on render, even unused ones.
- `bitmap(x, y, rows, legend)` paints text rows (list or multi-line string). Each
  legend key is one character mapped to a color or `None` (erase); `.` leaves pixels
  untouched. Rows must have equal lengths. Rows are the easiest form to read and edit.
- `pixel`, `line`, `rect`, `ellipse`, `polygon` take integer coordinates;
  rect/ellipse bounds are **inclusive**. `None` color erases on that layer.
- `recolor(source, target)` replaces one exact color in what that layer/component has
  drawn so far: far-side limbs one shade darker, palette swaps, damage flashes.
- `tag(name, start, end, direction="forward", loop=True)`: zero-based, inclusive.
- `import_png(path, frame=None, *, box=None)` imports into the selected layer or
  component; `box=(left, top, right, bottom)` takes one region of a larger sheet
  (exclusive right/bottom). The region must equal that canvas size; animated files need
  a zero-based `frame`. Up to 62 colors become one editable bitmap; more fall back to
  lossless runs with a `RuntimeWarning` (`sprite.last_import` reports which). It never
  guesses a grid, removes a background, rescales or cleans pixels.
- `mix(a, b, amount=0.5)` interpolates two colors; add the result to the palette.
- `export_asset(project, out, *, scale=4, columns=None, padding=1, gif=False,
  gif_tag=None, gif_background=None, overwrite=False, dry_run=False, review_scale=None,
  review_ground=None)`. `gif_tag` is one tag name or a list; `padding=0` suits tile
  sheets; `review_ground` is the real background color (see `review.png` below).
- `save_source(project, path)` writes the JSON without exporting images.

Canvases are limited to 4096px per side. Drawing commands must stay inside their canvas.
`use` and layer offsets may extend past the edge only where the component is
transparent; cropping a visible pixel is an error that names the frame, layer and pixel
range. Colors outside a declared palette are errors that name the frame and layer.

Review helpers (they return Pillow images; save them next to the asset, they are not
game files):

- `render_project(project)` returns the frames as a list of RGBA images;
  `render_named(project)` returns `{frame name: image}`.
- `tile_preview(image, repeats=3, scale=4)`: one tile repeated, enlarged.
- `tile_map(tiles, rows, key)`: a map from named tile images, e.g.
  `tile_map(render_named(t.project), ["WWW", "ggp"], {"W": "wall", "g": "grass", "p": "path"})`.
- `scene(base, sprites)`: pastes sprites on a copy of `base`, sorted by ground row. Each
  sprite is `{"image": im, "at": (x, y)}`: the pivot (default bottom centre, or `"pivot"`)
  lands on `at`. Optional `"flip_x": True`, and `"sort": False` to draw it underneath
  (ground shadows).
- `color_and_gray(image, scale=4)`: the image above its grayscale copy, for value checks.

## Editable source

`source.json` uses `format: "dz-pixel-art/v2"` (v1 sources, which lack components,
still render): `width`, `height`, `palette`, `max_colors`, `alpha_mode`
(`binary`/`rgba`), `pivot`, `usage` (`sprite`/`tile`), `components`, `frames`, `tags`.

- `components`: `{name: {"size": [w, h], "commands": [...]}}`.
- Frame: `name`, `duration_ms`, optional `pivot`, `layers` (empty = blank frame).
- Layer: `name`, `commands`, optional `offset: [dx, dy]`, optional `visible: false`
  (kept for reference, not rendered).
- Commands:

```json
{"op": "pixel", "xy": [1, 2], "color": "#ffffff"}
{"op": "bitmap", "xy": [0, 0], "rows": [".oo.", "obbo"], "legend": {"o": "#181425", "b": "#4a82d6"}}
{"op": "use", "component": "arm", "xy": [12, 15], "flip_x": true}
{"op": "recolor", "from": "#4a82d6", "to": "#2b4f9e"}
```

`line`, `rect`, `ellipse` use four `xy` values; `polygon` uses at least three x/y
pairs. Colors are hex RGB/RGBA or null (erase). Nothing in the source is executed.
Frame and tag names may become file names: 1-64 characters of `A-Z a-z 0-9 _ -`,
starting with a letter or digit, unique ignoring case. Layer names are unique per
frame. Component nesting is limited to 32 levels. Tags have `name`, `from`, `to`
(zero-based, inclusive), `direction` (`forward`, `reverse`, `pingpong`) and `loop`.

## CLI

```sh
python3 "$SKILL_DIR/scripts/pixel_art.py" render source.json --out art/pixel/slime --dry-run
python3 "$SKILL_DIR/scripts/pixel_art.py" render source.json --out art/pixel/slime --scale 4 --gif --gif-tag idle --overwrite
python3 "$SKILL_DIR/scripts/validate_asset.py" art/pixel/slime/sheet.json
```

On Windows use `python` and a resolved path, e.g.
`python "$SkillDir/scripts/pixel_art.py" render source.json --out art/pixel/slime`.

The CLI prints JSON to stdout and diagnostics to stderr. Exit 0 = success,
1 = validation/runtime failure, 2 = invalid CLI arguments. `--dry-run` validates and
lists planned files without writing, even over existing outputs (`would_overwrite`,
`would_remove`). Options: `--columns`, `--padding`, `--scale`, `--review-scale`,
`--review-ground`, `--gif`, `--gif-tag` (repeatable), `--gif-background`, `--overwrite`.

The exporter owns exactly these names in `--out`: `source.json`, `sheet.json`,
`sheet.png`, `master.png`, `display.png`, `preview.png`, `review.png`, `animation.gif`
and `animation-<tag>.gif`. Re-export requires `--overwrite` if any exists; GIFs from an
earlier export that this one does not write are removed (`removed_stale`). Unrelated
files are preserved. Writes refuse symlinks and replace files only after every output
was produced, so a failed export leaves the previous one in place.

One GIF tag writes `animation.gif`; several write `animation-<tag>.gif` each. A GIF
honors its tag's direction and loop flag; untagged GIFs play all frames once. GIF frame
durations must be multiples of 10ms and at least 20ms; use PNG/JSON for other timings.
RGBA sources need `--gif-background` if any semi-alpha exists.

## Files and validation

- `source.json`: editable components, layers, commands, palette, frames and tags.
- `master.png`: first composited frame at native size.
- `sheet.png` / `sheet.json`: transparent native atlas and frame rectangles,
  durations, native pivots, tags, palette/budget and alpha policy (atlas version 3;
  older manifests must be re-exported).
- `display.png`: integer nearest-neighbor enlargement of the first frame.
- `preview.png`: enlarged contact sheet on a checker background; not a game asset.
- `review.png`: each tag in playback order as a 1x strip, then enlarged on light, mid
  and dark grounds. Tagged frames are labelled `index:ms`; untagged frames (icons,
  tiles) `index:name`. With `review_ground="#262b44"` / `--review-ground`, the first
  enlarged row and the 1x strip use that color: pass the level or UI slot color the
  art sits on. The enlargement is the largest from 8x down to 2x that keeps each tag
  on one row within 1500x1500, else wrapped rows; `review_scale` / `--review-scale`
  overrides it. Not a game asset.
- `animation.gif` or `animation-<tag>.gif`: optional display-scaled animations.

JSON frame records follow the common Aseprite atlas shape plus pivot and policy
fields. No engine imports it unchanged; `engine_export.py` converts it for Godot 4
and Unity 6 (see [engines.md](engines.md)).

The validator re-renders the source and checks referenced files, cells, bounds,
palette, alpha, atlas pixels, master/display, that the preview and review sheets match
the frames exactly, tags, and GIF pixels, timing and repeat policy. Problems become
errors in its JSON report (exit 1), never a traceback. It also reports review flags,
never automatic edits:

- `isolated_pixels`: opaque pixels with no opaque 4-neighbour (floating specks or
  diagonal-only joins such as a bowstring); a lone color inside a shape is not flagged.
- `changing_pivots`: lists frames by pivot. Expected when one frame, such as a ground
  shadow or an effect, needs its own pivot.
- `baseline_shift`: the lowest opaque row moves relative to the pivot within a tag.
- `empty_frame`, and `unreferenced_outputs` (GIFs not listed in the manifest).

Use nearest filtering and an integer display/camera scale. Native texture, display
copy and engine import scale are separate concepts.
