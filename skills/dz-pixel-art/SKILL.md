---
name: dz-pixel-art
description: "Create, edit, animate and review pixel-art sprites, items and icons, tilesets, backgrounds and small illustrations with editable sources, consistent project style, native PNG/spritesheet exports and Godot/Unity import files. Use for pixel art and retro game assets, including web/social exports of those assets. Not for unrelated raster art, vector icons or general game implementation."
---

# Dzurita Pixel Art

Produce editable assets that read at their native resolution. Prioritize game use;
also export integer-scaled images and GIFs for web/social when requested.

## Establish the visual contract

Read existing art, import settings and project instructions before choosing a style.
Reuse the project's canonical art brief. If a set needs one and none exists, keep
`art/pixel/style.json` in that project; a single icon does not require project setup.
[visual-style.md](references/visual-style.md) has its fields and how to choose a palette.

Resolve native size, perspective, palette/budget, outlines, light and intended
background together. Infer reversible choices and state them. Ask only when a
missing decision would cause substantial rework. If the user asks to approve the
static design before animation, stop after it.

Read the reference for the asset type before drawing:

| Asset | Reference |
|---|---|
| Items, icons, pickups | [items-and-icons.md](references/items-and-icons.md) |
| Tiles, transitions, backgrounds, parallax | [tiles-and-backgrounds.md](references/tiles-and-backgrounds.md) |
| Top-down or 3/4-view characters and props | [top-down.md](references/top-down.md) |
| Side-view character animation | [animation.md](references/animation.md) |

## Create and edit

Resolve `SKILL_DIR` to this file's directory; never hardcode a machine-specific path.
Authoring needs Python 3.10+ and Pillow 9.1+. If `python3 -c "import PIL"` fails, use
the project's environment or a local virtualenv rather than changing system Python.

Read [validation-and-export.md](references/validation-and-export.md) before authoring.
`scripts/pixel_art.py` records an editable JSON source: named layers, text `bitmap`
rows, shapes, reusable components placed with `use` (offset, `flip_x`/`flip_y`),
layer `offset`, `recolor`, per-frame timing and pivots. Draw each body part, prop or
tile once as a component; build frames by placing parts, so one edit updates every
frame.

Write one build script per asset or set and keep it in the project beside its output
(for example `art/pixel/<asset>/build.py`). The build script is the source of truth;
`source.json` is its generated record. Hand-edit `source.json` only when no build
script exists. To change existing art, import the PNG or a spritesheet cell
(`import_png`, with `box` for one cell) and keep the original file; use the user's
own layered documents or editor instead when that preserves their work better. No
paid service or image model is needed; if the host generates images, follow its tool
instructions and still deliver an editable source.

Work in passes: silhouette and pose, large value groups, then material clusters and
details. After each pass re-run the build with overwrite enabled, open `review.png`
(a 1x strip, then every frame enlarged on the real background and on light, mid and
dark grounds), compare against [art-fixes.md](references/art-fixes.md), and fix. Dither, hue shifting, antialiasing
and outlines are style choices, not defaults. Never run destructive cleanup just
because isolated pixels or thin lines were detected. Seed procedural variation. Keep
artwork and style decisions in the project, not in this skill.

## Animate

Define key poses and timing before in-betweens. Give anticipation, contact and
recovery visible body changes, not only a moving weapon. Keep planted feet on the
ground line. Use stable cells and pivots; widen the cell for weapons and effects
rather than cropping. Do not force one-shot actions to loop.

## Validate and deliver

Run `scripts/validate_asset.py <asset-dir>/sheet.json` after export. It verifies that
the atlas, previews, GIFs and source agree, and flags isolated pixels, changing pivots
and baseline shifts for review. `review.png` replaces watching a GIF when the host
shows only still images; tiles, props and backgrounds also need a composed scene. Technical validation cannot certify silhouette, foot contact,
consistency or animation quality: inspect, fix what you can see without an iteration
quota, and report which checks you ran and their limits, including when you could
not inspect images.

Export requested final assets without per-step approval gates: native PNG, sheet
and JSON for games; integer-scaled PNG/GIF for web/social. Preview and review sheets
are not game assets. Preserve frame durations and named animations.

For Godot 4 or Unity 6, run `scripts/engine_export.py godot|unity <asset-dir>/sheet.json`
and follow [engines.md](references/engines.md): `--atlas-textures` for icons in Godot,
one project-wide `--ppu` in Unity. Imports were verified in Godot 4.7 and Unity 6000.3
(built-in pipeline); for anything else, claim compatibility only after testing it.
Ask before changing project-wide engine settings.

Summarize native size, frame count, timings, palette, pivots, the build script and
source paths, and intentional exceptions to review flags. Mention provenance when
adapting third-party material; bundled code provenance is in [SOURCES.md](SOURCES.md).
