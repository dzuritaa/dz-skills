#!/usr/bin/env python3
"""Turn an exported dz-pixel-art sheet.json into engine resources. Standard library only.

Examples:
  python engine_export.py godot art/pixel/slime/sheet.json --dry-run
  python engine_export.py godot art/pixel/icons/sheet.json --atlas-textures
  python engine_export.py unity art/pixel/slime/sheet.json --ppu 16 --out Assets/Art/slime

The output folder (default: <asset>/godot or <asset>/unity) is self-contained: it gets a
copy of the atlas PNG and is meant to be copied as a whole into res:// or Assets/.
Godot 4: <name>.sprite_frames.tres + <name>.tscn (AnimatedSprite2D) for sprites,
<name>.tileset.tres for tiles, optional frames/<frame>.tres (AtlasTexture) per frame.
Unity 6: sheet.png.meta (Sprite Multiple, point filter, uncompressed, slices + pivots)
and one <name>_<tag>.anim per tag for sprites.
Prints a JSON result on stdout, diagnostics on stderr. Exit 0 ok, 1 failure, 2 bad CLI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import uuid
from pathlib import Path

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
DIRECTIONS = ("forward", "reverse", "pingpong")
UNITY_RATE = 1000  # AnimationClip sample rate: one sample per millisecond


def fail(message):
    raise ValueError(message)


def integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        fail(f"{name} must be an integer >= {minimum}: {value!r}")
    return value


def portable(value, kind, seen):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        fail(f"{kind} name {value!r} must be 1-64 characters of A-Z a-z 0-9 _ - starting with a letter or digit")
    if value.lower() in seen:
        fail(f"Duplicate {kind} name {value!r} (names must differ ignoring case)")
    seen.add(value.lower())
    return value


def png_size(path):
    with open(path, "rb") as stream:
        head = stream.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        fail(f"Not a PNG file: {path}")
    return struct.unpack(">II", head[16:24])


def tag_order(tag):
    """Frame indices in playback order; engines have no direction field, so expand it."""
    indices = list(range(tag["from"], tag["to"] + 1))
    if tag["direction"] == "reverse":
        return indices[::-1]
    if tag["direction"] == "pingpong":
        return indices + indices[-2:0:-1]
    return indices


def load_sheet(path):
    """Read and check the fields engines need; unknown fields are ignored."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"Cannot read manifest {path}: {error}")
    if not isinstance(data, dict) or not isinstance(data.get("meta"), dict) or not isinstance(data.get("frames"), list):
        fail("Manifest must be an object with 'frames' (list) and 'meta' (object)")
    meta = data["meta"]
    image = meta.get("image")
    if not isinstance(image, str) or not image or Path(image).name != image or image in (".", ".."):
        fail(f"meta.image must be a file name next to the manifest: {image!r}")
    image_path = path.parent / image
    if not image_path.is_file():
        fail(f"Atlas image not found: {image_path}")
    width, height = png_size(image_path)
    size = meta.get("size")
    if isinstance(size, dict) and (size.get("w"), size.get("h")) != (width, height):
        fail(f"meta.size {size} does not match {image} ({width}x{height})")
    usage = meta.get("usage", "sprite")
    if usage not in ("sprite", "tile"):
        fail(f"meta.usage must be 'sprite' or 'tile': {usage!r}")
    if not data["frames"]:
        fail("Manifest has no frames")
    frames, names = [], set()
    for i, record in enumerate(data["frames"]):
        if not isinstance(record, dict) or not isinstance(record.get("frame"), dict):
            fail(f"frames[{i}] must be an object with a 'frame' rectangle")
        if record.get("rotated", False) is not False or record.get("trimmed", False) is not False:
            fail(f"frames[{i}]: rotated or trimmed frames are not supported")
        rect = record["frame"]
        x, y = integer(rect.get("x"), f"frames[{i}].frame.x"), integer(rect.get("y"), f"frames[{i}].frame.y")
        w, h = integer(rect.get("w"), f"frames[{i}].frame.w", 1), integer(rect.get("h"), f"frames[{i}].frame.h", 1)
        if x + w > width or y + h > height:
            fail(f"frames[{i}] rectangle {x},{y} {w}x{h} lies outside the {width}x{height} atlas")
        pivot = record.get("pivot", [w // 2, h])
        if not isinstance(pivot, list) or len(pivot) != 2:
            fail(f"frames[{i}].pivot must be [x, y]")
        px, py = integer(pivot[0], f"frames[{i}].pivot x"), integer(pivot[1], f"frames[{i}].pivot y")
        if px > w or py > h:
            fail(f"frames[{i}].pivot {pivot} is outside the {w}x{h} cell")
        frames.append({"name": portable(record.get("filename"), "frame", names), "x": x, "y": y, "w": w, "h": h,
                       "duration": integer(record.get("duration"), f"frames[{i}].duration", 1), "pivot": (px, py)})
    tags, tag_names = [], set()
    raw_tags = meta.get("frameTags", [])
    if not isinstance(raw_tags, list):
        fail("meta.frameTags must be a list")
    for tag in raw_tags:
        if not isinstance(tag, dict):
            fail("each frameTag must be an object")
        name = portable(tag.get("name"), "tag", tag_names)
        start, end = integer(tag.get("from"), f"tag {name} from"), integer(tag.get("to"), f"tag {name} to")
        if not start <= end < len(frames):
            fail(f"tag {name}: invalid inclusive range {start}..{end} for {len(frames)} frames")
        if tag.get("direction", "forward") not in DIRECTIONS:
            fail(f"tag {name}: direction must be one of {', '.join(DIRECTIONS)}")
        if type(tag.get("loop", True)) is not bool:
            fail(f"tag {name}: loop must be true or false")
        tags.append({"name": name, "from": start, "to": end, "direction": tag.get("direction", "forward"),
                     "loop": tag.get("loop", True)})
    return {"dir": path.parent, "image": image, "image_path": image_path, "size": (width, height),
            "usage": usage, "frames": frames, "tags": tags}


def animations(sheet):
    """(name, frame indices in playback order, loop). Untagged sheets play every frame once."""
    if not sheet["tags"]:
        return [("default", list(range(len(sheet["frames"]))), False)]
    return [(tag["name"], tag_order(tag), tag["loop"]) for tag in sheet["tags"]]


def tile_grid(sheet):
    """Godot/Unity tile atlases need one cell size on a regular grid (margin + separation)."""
    frames = sheet["frames"]
    w, h = frames[0]["w"], frames[0]["h"]
    if any((f["w"], f["h"]) != (w, h) for f in frames):
        fail("Tile frames must all have the same size")

    def axis(values, cell, label):
        values = sorted(set(values))
        margin = values[0]
        gap = values[1] - values[0] - cell if len(values) > 1 else margin
        if gap < 0 or any((v - margin) % (cell + gap) for v in values):
            fail(f"Tile frames are not on a regular {label} grid")
        return margin, gap

    (mx, sx), (my, sy) = axis([f["x"] for f in frames], w, "column"), axis([f["y"] for f in frames], h, "row")
    coords = [((f["x"] - mx) // (w + sx), (f["y"] - my) // (h + sy)) for f in frames]
    if len(set(coords)) != len(coords):
        fail("Two tile frames share one atlas cell")
    return {"cell": (w, h), "margin": (mx, my), "separation": (sx, sy), "coords": coords}


def pivot_warnings(sheet):
    pivots = {f["pivot"] for f in sheet["frames"]}
    if len(pivots) == 1:
        return []
    return [f"frames use {len(pivots)} different pivots; Godot takes one offset per node, "
            "so the generated scene uses the first frame's pivot"]


# --- Godot 4 ---------------------------------------------------------------------------

def gd_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def gd_rect(frame):
    return f"Rect2({frame['x']}, {frame['y']}, {frame['w']}, {frame['h']})"


def godot_sprite_frames(sheet, image_ref):
    lines = ["[gd_resource type=\"SpriteFrames\" format=3]", "",
             f"[ext_resource type=\"Texture2D\" path={gd_string(image_ref)} id=\"1_sheet\"]", ""]
    for frame in sheet["frames"]:
        lines += [f"[sub_resource type=\"AtlasTexture\" id=\"AtlasTexture_{frame['name']}\"]",
                  "atlas = ExtResource(\"1_sheet\")", f"region = {gd_rect(frame)}", ""]
    entries = []
    for name, order, loop in animations(sheet):
        # A frame lasts duration / speed seconds: speed 1.0 makes each duration its time in seconds.
        frames = ", ".join("{\n\"duration\": %r,\n\"texture\": SubResource(\"AtlasTexture_%s\")\n}"
                           % (sheet["frames"][i]["duration"] / 1000, sheet["frames"][i]["name"]) for i in order)
        entries.append("{\n\"frames\": [%s],\n\"loop\": %s,\n\"name\": &%s,\n\"speed\": 1.0\n}"
                       % (frames, "true" if loop else "false", gd_string(name)))
    lines += ["[resource]", "animations = [" + ", ".join(entries) + "]", ""]
    return "\n".join(lines)


def godot_scene(sheet, name, frames_file):
    px, py = sheet["frames"][0]["pivot"]
    first = animations(sheet)[0][0]
    return "\n".join([
        "[gd_scene format=3]", "",
        f"[ext_resource type=\"SpriteFrames\" path={gd_string(frames_file)} id=\"1_frames\"]", "",
        f"[node name={gd_string(name)} type=\"AnimatedSprite2D\"]",
        "texture_filter = 1",  # CanvasItem.TEXTURE_FILTER_NEAREST
        "sprite_frames = ExtResource(\"1_frames\")",
        f"animation = &{gd_string(first)}",
        "centered = false",  # centered halves odd sizes; an explicit offset puts the pivot on the origin
        f"offset = Vector2({-px}, {-py})", ""])


def godot_atlas_texture(frame, image_ref):
    return "\n".join(["[gd_resource type=\"AtlasTexture\" format=3]", "",
                      f"[ext_resource type=\"Texture2D\" path={gd_string(image_ref)} id=\"1_sheet\"]", "",
                      "[resource]", "atlas = ExtResource(\"1_sheet\")", f"region = {gd_rect(frame)}", ""])


def godot_tileset(sheet, image_ref):
    grid = tile_grid(sheet)
    (w, h), (mx, my), (sx, sy) = grid["cell"], grid["margin"], grid["separation"]
    lines = ["[gd_resource type=\"TileSet\" format=3]", "",
             f"[ext_resource type=\"Texture2D\" path={gd_string(image_ref)} id=\"1_sheet\"]", "",
             "[sub_resource type=\"TileSetAtlasSource\" id=\"TileSetAtlasSource_sheet\"]",
             "texture = ExtResource(\"1_sheet\")", f"margins = Vector2i({mx}, {my})",
             f"separation = Vector2i({sx}, {sy})", f"texture_region_size = Vector2i({w}, {h})"]
    for frame, (cx, cy) in zip(sheet["frames"], grid["coords"]):
        lines += [f"{cx}:{cy}/0 = 0", f"{cx}:{cy}/0/custom_data_0 = {gd_string(frame['name'])}"]
    lines += ["", "[resource]", f"tile_size = Vector2i({w}, {h})",
              "custom_data_layer_0/name = \"name\"", "custom_data_layer_0/type = 4",  # TYPE_STRING
              "sources/0 = SubResource(\"TileSetAtlasSource_sheet\")", ""]
    return "\n".join(lines), grid


def godot_outputs(sheet, name, atlas_textures=False):
    files, info = {}, {"engine": "godot4"}
    if sheet["usage"] == "tile":
        text, grid = godot_tileset(sheet, sheet["image"])
        files[f"{name}.tileset.tres"] = text
        info["tiles"] = {f["name"]: list(c) for f, c in zip(sheet["frames"], grid["coords"])}
    else:
        files[f"{name}.sprite_frames.tres"] = godot_sprite_frames(sheet, sheet["image"])
        files[f"{name}.tscn"] = godot_scene(sheet, name, f"{name}.sprite_frames.tres")
        info["warnings"] = pivot_warnings(sheet)
        px, py = sheet["frames"][0]["pivot"]
        info["node"] = {"centered": False, "offset": [-px, -py], "texture_filter": "nearest"}
        info["animations"] = {a: {"frames": len(order), "loop": loop} for a, order, loop in animations(sheet)}
    if atlas_textures:
        for frame in sheet["frames"]:
            files[f"frames/{frame['name']}.tres"] = godot_atlas_texture(frame, f"../{sheet['image']}")
    return files, info


# --- Unity 6 ---------------------------------------------------------------------------

def unity_ids(name):
    digest = hashlib.md5(f"dz-pixel-art:{name}".encode(), usedforsecurity=False).digest()
    return digest.hex(), int.from_bytes(digest[:7], "big") or 1  # spriteID, positive int64 internalID


def existing_guid(path):
    try:
        found = re.search(r"^guid: ([0-9a-f]{32})$", path.read_text(encoding="utf-8"), re.MULTILINE)
    except (OSError, UnicodeDecodeError):
        return None
    return found.group(1) if found else None


def unity_number(value):
    return format(value, ".9g")  # 9 significant digits round-trip Unity's 32-bit floats


def unity_meta(sheet, guid, ppu):
    width, height = sheet["size"]
    max_size = 2048
    while max_size < max(width, height):
        max_size *= 2
    if max_size > 16384:
        fail(f"Atlas {width}x{height} exceeds Unity's 16384 texture limit")
    sprites, table = [], []
    for frame in sheet["frames"]:
        sprite_id, internal_id = unity_ids(frame["name"])
        if sheet["usage"] == "tile":  # Tilemap anchors the sprite pivot at the cell centre
            alignment, pivot = 0, (0.5, 0.5)
        else:  # Unity pivots are normalized with a bottom-left origin
            alignment, pivot = 9, (frame["pivot"][0] / frame["w"], 1 - frame["pivot"][1] / frame["h"])
        sprites.append(f"""    - serializedVersion: 2
      name: {frame['name']}
      rect:
        serializedVersion: 2
        x: {frame['x']}
        y: {height - frame['y'] - frame['h']}
        width: {frame['w']}
        height: {frame['h']}
      alignment: {alignment}
      pivot: {{x: {unity_number(pivot[0])}, y: {unity_number(pivot[1])}}}
      border: {{x: 0, y: 0, z: 0, w: 0}}
      customData:
      outline: []
      physicsShape: []
      tessellationDetail: -1
      bones: []
      spriteID: {sprite_id}
      internalID: {internal_id}
      vertices: []
      indices:
      edges: []
      weights: []""")
        table.append(f"      {frame['name']}: {internal_id}")
    return f"""fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: {max_size}
  textureSettings:
    serializedVersion: 2
    filterMode: 0
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 1
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 50
  spriteMode: 2
  spriteExtrude: 1
  spriteMeshType: 0
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: {ppu}
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationDetail: -1
  textureType: 8
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  ignorePngGamma: 0
  applyGammaDecoding: 0
  swizzle: 50462976
  cookieLightType: 0
  platformSettings:
  - serializedVersion: 4
    buildTarget: DefaultTexturePlatform
    maxTextureSize: {max_size}
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 0
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  spriteSheet:
    serializedVersion: 2
    sprites:
{chr(10).join(sprites)}
    outline: []
    customData:
    physicsShape: []
    bones: []
    spriteID:
    internalID: 0
    vertices: []
    indices:
    edges: []
    weights: []
    secondaryTextures: []
    spriteCustomMetadata:
      entries: []
    nameFileIdTable:
{chr(10).join(table)}
  mipmapLimitGroupName:
  pSDRemoveMatte: 0
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def unity_clip(sheet, clip_name, order, loop, guid):
    """Sprite keys at each frame start, plus a hold key so the last frame lasts its duration
    (Unity ends a clip one sample after its last key)."""
    keys, time = [], 0
    for i in order:
        keys.append((time, i))
        time += sheet["frames"][i]["duration"]
    if sheet["frames"][order[-1]]["duration"] > 1:
        keys.append((time - 1, order[-1]))
    ref = lambda i: f"{{fileID: {unity_ids(sheet['frames'][i]['name'])[1]}, guid: {guid}, type: 3}}"
    curve = "\n".join(f"    - time: {unity_number(t / 1000)}\n      value: {ref(i)}" for t, i in keys)
    mapping = "\n".join(f"    - {ref(i)}" for _, i in keys)
    return f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!74 &7400000
AnimationClip:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {clip_name}
  serializedVersion: 7
  m_Legacy: 0
  m_Compressed: 0
  m_UseHighQualityCurve: 1
  m_RotationCurves: []
  m_CompressedRotationCurves: []
  m_EulerCurves: []
  m_PositionCurves: []
  m_ScaleCurves: []
  m_FloatCurves: []
  m_PPtrCurves:
  - serializedVersion: 2
    curve:
{curve}
    attribute: m_Sprite
    path:
    classID: 212
    script: {{fileID: 0}}
    flags: 2
  m_SampleRate: {UNITY_RATE}
  m_WrapMode: 0
  m_Bounds:
    m_Center: {{x: 0, y: 0, z: 0}}
    m_Extent: {{x: 0, y: 0, z: 0}}
  m_ClipBindingConstant:
    genericBindings:
    - serializedVersion: 2
      path: 0
      attribute: 0
      script: {{fileID: 0}}
      typeID: 212
      customType: 23
      isPPtrCurve: 1
      isIntCurve: 0
      isSerializeReferenceCurve: 0
    pptrCurveMapping:
{mapping}
  m_AnimationClipSettings:
    serializedVersion: 2
    m_AdditiveReferencePoseClip: {{fileID: 0}}
    m_AdditiveReferencePoseTime: 0
    m_StartTime: 0
    m_StopTime: {unity_number(time / 1000)}
    m_OrientationOffsetY: 0
    m_Level: 0
    m_CycleOffset: 0
    m_HasAdditiveReferencePose: 0
    m_LoopTime: {1 if loop else 0}
    m_LoopBlend: 0
    m_LoopBlendOrientation: 0
    m_LoopBlendPositionY: 0
    m_LoopBlendPositionXZ: 0
    m_KeepOriginalOrientation: 0
    m_KeepOriginalPositionY: 1
    m_KeepOriginalPositionXZ: 0
    m_HeightFromFeet: 0
    m_Mirror: 0
  m_EditorCurves: []
  m_EulerEditorCurves: []
  m_HasGenericRootTransform: 0
  m_HasMotionFloatCurves: 0
  m_Events: []
"""


def unity_outputs(sheet, name, ppu, guid):
    integer(ppu, "--ppu", 1)
    files = {f"{sheet['image']}.meta": unity_meta(sheet, guid, ppu)}
    info = {"engine": "unity6", "guid": guid, "pixels_per_unit": ppu}
    if sheet["usage"] == "sprite" and sheet["tags"]:
        for clip, order, loop in animations(sheet):
            files[f"{name}_{clip}.anim"] = unity_clip(sheet, f"{name}_{clip}", order, loop, guid)
        info["clips"] = sorted(f"{name}_{tag['name']}" for tag in sheet["tags"])
    return files, info


# --- Writing ---------------------------------------------------------------------------

def plan_writes(out, files):
    """Check every target before writing: inside out, no links, regular files only."""
    root = out.resolve()
    if out.exists() and not out.is_dir():
        fail(f"Output path is not a directory: {out}")
    targets = {}
    for relative in files:
        target = out / relative
        parts = Path(relative).parts
        if Path(relative).is_absolute() or ".." in parts or not parts:
            fail(f"Refusing unexpected output path: {relative!r}")
        for parent in [out / Path(*parts[:n]) for n in range(1, len(parts))]:
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                fail(f"Refusing to write through {parent}: not a plain directory")
        if target.is_symlink():
            fail(f"Refusing to write through a symlink: {target}; remove it first")
        if target.exists() and not target.is_file():
            fail(f"Output target is not a regular file: {target}")
        if not target.resolve().is_relative_to(root):
            fail(f"Output escapes {out}: {relative}")
        targets[relative] = target
    return targets


def write_files(targets, files):
    temporary = {}
    try:  # fresh temporary files swapped in, so hardlinked targets are not modified
        for relative, target in targets.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary[relative] = target.with_name(f".{target.name}.{os.getpid()}.tmp")
            data = files[relative]
            temporary[relative].write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        for relative, path in temporary.items():
            os.replace(path, targets[relative])
    finally:
        for path in temporary.values():
            if path.exists():
                path.unlink()


def export(manifest, engine, out=None, name=None, *, ppu=None, atlas_textures=False,
           overwrite=False, dry_run=False):
    sheet = load_sheet(manifest)
    name = name or sheet["dir"].resolve().name
    if not isinstance(name, str) or not NAME.fullmatch(name):
        fail(f"Asset name {name!r} is not a portable identifier; pass --name")
    out = Path(out) if out is not None else sheet["dir"] / engine
    if engine == "godot":
        if ppu is not None:
            fail("--ppu applies to unity only")
        files, info = godot_outputs(sheet, name, atlas_textures)
    elif engine == "unity":
        if atlas_textures:
            fail("--atlas-textures applies to godot only")
        if ppu is None:
            fail("unity export requires --ppu (pixels per unit; use one value for the whole project)")
        guid = existing_guid(out / f"{sheet['image']}.meta") or uuid.uuid4().hex
        files, info = unity_outputs(sheet, name, ppu, guid)
    else:
        fail(f"Unknown engine: {engine!r}")
    if out.resolve() != sheet["dir"].resolve():
        files[sheet["image"]] = sheet["image_path"].read_bytes()  # self-contained folder
    targets = plan_writes(out, files)
    existing = sorted(relative for relative, target in targets.items() if target.exists())
    if existing and not overwrite:
        fail(f"Outputs already exist in {out}: {', '.join(existing)}; use --overwrite to regenerate")
    if not dry_run:
        write_files(targets, files)
    return {"ok": True, "dry_run": dry_run, "engine": engine, "name": name, "usage": sheet["usage"],
            "out": str(out), "artifacts": sorted(str(target) for target in targets.values()),
            "warnings": [], **info}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", choices=("godot", "unity"))
    parser.add_argument("manifest", type=Path, help="sheet.json written by pixel_art.py")
    parser.add_argument("--out", type=Path, help="output folder (default: <asset>/<engine>)")
    parser.add_argument("--name", help="resource/node/clip base name (default: the asset folder name)")
    parser.add_argument("--ppu", type=int, help="unity: pixels per unit")
    parser.add_argument("--atlas-textures", action="store_true", help="godot: one AtlasTexture per frame")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.engine == "unity" and args.ppu is None:
        parser.error("unity export requires --ppu (pixels per unit; use one value for the whole project)")
    if args.engine == "godot" and args.ppu is not None:
        parser.error("--ppu applies to unity only")
    if args.engine == "unity" and args.atlas_textures:
        parser.error("--atlas-textures applies to godot only")
    try:
        result = export(args.manifest, args.engine, args.out, args.name, ppu=args.ppu,
                        atlas_textures=args.atlas_textures, overwrite=args.overwrite, dry_run=args.dry_run)
    except Exception as error:  # report every failure as a diagnostic, never a traceback
        print(f"Error exporting {args.manifest}: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
