# Source and adaptation record

Created 2026-11-05 for editable game pixel art plus web/social exports.

## Selected upstream material

- [Gamezxz/pixel-art-studio](https://github.com/Gamezxz/pixel-art-studio), MIT.
- Reviewed engine revision: `0518e7bc871da68c0e6f4566f100df620c56dd67`.
- [Pinned engine](https://github.com/Gamezxz/pixel-art-studio/blob/0518e7bc871da68c0e6f4566f100df620c56dd67/scripts/pixelstudio.py).
- Reviewed file SHA-256: `f30e8e7dac8d8912da44ba051b07ecfd0319258d32d8cd593f97ee46eb917ee8`.
- Selected adaptation: RGB interpolation (`mix`) and its hex-color conversion
  pattern, rewritten with strict hex input and parameter validation.
- Workflow inspiration: regenerable artwork sources, layers, preview inspection
  and native PNG/atlas exports. Full MIT notice travels in `LICENSE`.

The drawing-command schema (including v2 components, text bitmaps, offsets, flips
and recolor), renderer/exporter, independent atlas checks, CLIs, fixtures and
demonstration artwork were written for this skill. Revised 2026-11-06 and 2026-11-07
through nine Codex review rounds, and on 2026-11-11 after an audit (engine export,
editable import, bounded review sheet, asset-type references); the review folders in
the repository record each round. The full upstream engine, learned-style persistence,
mandatory iteration counts, broad keyword triggers and machine-specific paths were not
imported.

## Comparative research

[Codixel](https://github.com/mankidev/codixel/blob/604a9dcbcc4e386bc48188b5f7f49099f5d04db7/SKILL.md)
informed the decision to inspect frame sheets and preserve thin intentional detail.
No Codixel engine or instructions were copied. Rigging and its effects engine are
outside this version. Astra Pixel Art, Pixel Anims, Pixel Art Fundamentals and
Retro Diffusion were assessed as alternatives; no code/assets were imported from them.

The skill does not depend on upstream runtime services, paid image APIs, browser
automation, Aseprite or an engine importer. User references retain their own rights.

## Demonstration palette

The demo knight and tiles (in the repository tests, not shipped as templates) use
colors from the free ENDESGA 32 palette by Endesga plus four custom blues/orange
(`#2b4f9e`, `#4a82d6`, `#9fd4ff`, `#c46a2a`). The icon, top-down and background cases
use ENDESGA 32 colors only, as does the gold ramp quoted in `visual-style.md`.
Projects should use their own palette.
