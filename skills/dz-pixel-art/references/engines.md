# Engine import: Godot 4 and Unity 6

Validate the asset first, then generate engine files from its `sheet.json`. The script
uses only the standard library; it prints JSON, refuses to overwrite without
`--overwrite` and never writes outside `--out`.

```sh
python3 "$SKILL_DIR/scripts/engine_export.py" godot art/pixel/slime/sheet.json [--atlas-textures]
python3 "$SKILL_DIR/scripts/engine_export.py" unity art/pixel/slime/sheet.json --ppu 16
# options: --out DIR (default <asset>/godot or <asset>/unity), --name NAME (default: folder name),
#          --dry-run, --overwrite
```

The output folder is self-contained (it gets a copy of `sheet.png`). Give each asset its
own folder in the game: point `--out` at it (`--out <game>/assets/items`) or copy the
folder there under the asset's name; every export contains a file called `sheet.png`.
Re-run with `--overwrite` after every re-export instead of hand-editing the files.

Keep authoring files out of the engine's import. If `art/pixel/` is inside a Godot
project, put an empty `.gdignore` file in `art/`, or Godot imports every preview and
review sheet. Unity imports only what is under `Assets/`.

## Godot 4 (verified on 4.7.2)

- Sprites: `<name>.sprite_frames.tres` (one animation per tag) and `<name>.tscn`, an
  AnimatedSprite2D using it. Instance the scene or assign the SpriteFrames to your own node.
- Timing: `speed = 1.0`, each frame `duration` = milliseconds / 1000. Tag `reverse` and
  `pingpong` are expanded into frame order, the tag `loop` becomes the animation loop. An
  untagged sheet becomes one non-looping `default` animation. A one-shot holds its last frame
  and emits `animation_finished`.
- Pivot: `centered = false`, `offset = -pivot`, so the node position is the pivot (feet on
  the ground line). `centered` would put odd sizes on half pixels. Godot has one offset per
  node: frames with different pivots produce a warning and the scene uses frame 0's pivot.
- Mirroring: set `scale.x = -1`. `flip_h` flips inside the drawn rectangle, so an off-centre
  pivot moves (the 56px attack jumped 31 screen px at 4x).
- Items, icons and backgrounds: `--atlas-textures` writes `frames/<frame>.tres`
  (AtlasTexture) for Sprite2D, TextureRect, Button icons or `load()` by name. Alternatively,
  enable `region_enabled` on a Sprite2D and copy `region_rect` from the frame in `sheet.json`.
- Tiles (`usage: tile`): `<name>.tileset.tres`, one TileSetAtlasSource whose margins and
  separation equal the atlas padding, tile size = cell size, and a String custom data layer
  `name` holding each frame name (`get_cell_tile_data(c).get_custom_data("name")`). Assign it
  to a TileMapLayer. Tile pivots and tags are ignored; there are no animated or terrain tiles.

Crisp pixels in a 1280x720 `canvas_items` project:

- Filter: the generated scene sets `texture_filter = Nearest`. Set Nearest on any other node
  that draws pixel art (TileMapLayer, Sprite2D, TextureRect) or on a parent whose children
  inherit it. Use the project setting Rendering > Textures > Canvas Textures > Default Texture
  Filter = Nearest only if all of the game's 2D art is pixel art.
- Import: keep the 2D defaults: `compress/mode` Lossless, mipmaps off (checked in `.import`;
  visible colors and alpha are identical to the PNG, while the default `fix_alpha_border`
  rewrites the hidden RGB of fully transparent pixels). Do not choose VRAM compression; a
  texture also used in 3D is switched to VRAM by `detect_3d`.
- Scale: use whole-number node scales (2x, 3x, 4x) and integer positions relative to the
  1280x720 base. For moving sprites, enable Rendering > 2D > Snap 2D Transforms to Pixel
  (recommended; not measured). At a 1920x1080 window the canvas scales by 1.5, so art pixels
  become 1 or 2 screen pixels wide. Colors stay exact, but pixel sizes are uneven. Choose
  `window/stretch/scale_mode = "integer"` (letterboxed) if uniform pixels matter more.
- Bleed: with Nearest filtering and the 1px transparent padding, no neighbour colour appeared
  at 4x, mirrored 4x or ~1.4x. Padding without extrusion does not protect linear
  filtering or mipmaps; if a node must use Linear, set `filter_clip = true` on the AtlasTexture.

## Unity 6 (verified on 6000.3.25f1, built-in render pipeline)

- Files: `sheet.png.meta` (Sprite Mode Multiple, Point filter, no compression on the Default
  platform, no mipmaps, Full Rect mesh, the given pixels per unit, one named slice per frame)
  and `<name>_<tag>.anim` per tag for sprites. Copy `sheet.png` and its `.meta` together; if
  Unity imported the PNG alone first, delete its generated `.meta` and copy again.
- Re-exporting into the same `--out` keeps the existing `.meta` GUID, so clips, prefabs and
  scenes keep their references.
- Pivots: Unity uses normalized bottom-left pivots, so `(x / w, 1 - y / h)` per slice;
  per-frame pivots are kept exactly. Tile slices get a centre pivot because the Tilemap
  anchors sprites at the cell centre.
- `--ppu` is required: use one value for all pixel art in the project (usually the tile
  size, so one tile = one unit). A project whose other art uses 100 or more needs the
  pixel-art PPU chosen on purpose; scale in whole numbers.
- Mirroring: `SpriteRenderer.flipX` (not part of the verified checks).
- Clips: one sprite key per frame at its start plus a hold key, so each frame lasts its exact
  duration; sample rate 1000; Loop Time from the tag; directions expanded. No Animator
  Controller is generated: drag a clip onto a SpriteRenderer object (Unity creates one) or add
  the clips to your controller. Untagged sheets and tiles produce no clips.
- Tiles: drag the slices into a Tile Palette (Tile assets are not generated). Make sure no
  Standalone/WebGL platform override re-enables compression.
- URP was not tested: Sprite-Lit-Default is tinted by 2D lights, so use
  Sprite-Unlit-Default or a white global light at intensity 1 to see source colors. For a
  Pixel Perfect Camera, set Assets PPU to `--ppu`.

## What was verified

In Godot 4.7.2 (headless import, playback at 1 ms ticks, Vulkan render at 1280x720) and
Unity 6000.3.25f1 (batchmode, OpenGL): animation names, frame counts, loop flags, exact
durations, regions, pivots, lossless import, and every rendered pixel equal to the atlas.
Not verified: URP, Animator Controller playback at runtime, Tile Palettes, Godot pixel
snapping. The checks live in the skills repository (`tests/pixel-art/test_engine_export.py`
and `tests/pixel-art/engine/`); re-run them there after changing the exporter.
