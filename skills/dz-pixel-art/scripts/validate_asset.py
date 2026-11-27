#!/usr/bin/env python3
"""Validate exported pixel art without changing it. Emits a JSON evidence report.

Example: python validate_asset.py art/pixel/slime/sheet.json
Exit 0: technical checks passed (visual review still required); 1: invalid asset;
2: invalid CLI arguments. Review flags are informational, not automatic failures.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from pixel_art import (ATLAS_VERSION, check_gif, contact_sheet, generated_gifs, gif_expected, image_equal, integer,
                       object_fields, pivot_value, pixels, read_json, render_project, review_sheet, rgba, tag_indices)


def asset_path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError(f"Asset reference must be a relative file: {name!r}")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Asset reference escapes its directory: {name}")
    return path


def load_png(path):
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError(f"Expected PNG: {path}")
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError(f"Expected a single-image PNG, found {image.n_frames} frames: {path}")
        image.load()
        return image.convert("RGBA")


def same(value, expected):
    """Equality that also requires identical JSON types (3.0 and true are not 3 and 1)."""
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return value.keys() == expected.keys() and all(same(value[k], expected[k]) for k in expected)
    if isinstance(expected, list):
        return len(value) == len(expected) and all(same(a, b) for a, b in zip(value, expected))
    return value == expected


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(path):
    path = Path(path)
    report = {"ok": False, "manifest": str(path), "errors": [], "review_flags": [],
              "checks": {}, "visual_review": "required; technical checks do not establish artistic quality"}
    checks, flags = report["checks"], report["review_flags"]
    try:
        manifest = read_json(path)
        object_fields(manifest, {"meta": dict, "frames": list}, "manifest")
        meta, records = manifest["meta"], manifest["frames"]
        require(same(meta.get("app"), "dz-pixel-art") and same(meta.get("version"), ATLAS_VERSION),
                f"Unsupported atlas meta.app/meta.version; re-export with atlas version {ATLAS_VERSION}")
        object_fields(meta, {"source": str, "image": str, "size": dict, "display_scale": int,
                             "preview": dict, "review": dict, "frameTags": list,
                             "palette": list, "max_colors": int, "alpha_mode": str, "usage": str,
                             "scale": str}, "meta")
        object_fields(meta["size"], {"w": int, "h": int}, "meta.size")
        object_fields(meta["preview"], {"file": str, "columns": int}, "meta.preview")
        object_fields(meta["review"], {"file": str, "scale": int, "max_width": int, "label_scale": int}, "meta.review")
        root = path.parent
        project = read_json(asset_path(root, meta["source"]))
        expected = render_project(project)
        checks["source_render"] = True
        for key in ("palette", "max_colors", "alpha_mode", "usage"):
            require(same(meta.get(key), project[key]), f"Atlas {key} differs from source")
        require(same(meta.get("frameTags"), project["tags"]), "meta.frameTags differs from source")
        require(same(meta.get("scale"), "1"), "Game atlas must use native scale 1")
        require(len(records) == len(expected), "Atlas frame count differs from source")
        sheet = load_png(asset_path(root, meta["image"]))
        require(same(meta["size"], {"w": sheet.width, "h": sheet.height}), "Atlas dimensions differ from metadata")
        scale = integer(meta["display_scale"], "display_scale", 1)
        width, height = project["width"], project["height"]
        boxes, pivots, extracted = [], [], []
        occupied = Image.new("L", sheet.size)
        occupied_draw = ImageDraw.Draw(occupied)
        for i, (record, source, original) in enumerate(zip(records, project["frames"], expected)):
            object_fields(record, {"frame": dict, "rotated": None, "trimmed": None, "sourceSize": dict,
                                   "spriteSourceSize": dict, "filename": str, "duration": int, "pivot": list},
                          f"frames[{i}]")
            frame = record["frame"]
            object_fields(frame, {"x": int, "y": int, "w": int, "h": int}, f"frames[{i}].frame")
            object_fields(record["sourceSize"], {"w": int, "h": int}, f"frames[{i}].sourceSize")
            object_fields(record["spriteSourceSize"], {"x": int, "y": int, "w": int, "h": int},
                          f"frames[{i}].spriteSourceSize")
            x, y = integer(frame["x"], "frame.x"), integer(frame["y"], "frame.y")
            w, h = integer(frame["w"], "frame.w", 1), integer(frame["h"], "frame.h", 1)
            require((w, h) == (width, height), f"Frame {i}: wrong native cell size")
            require(x + w <= sheet.width and y + h <= sheet.height, f"Frame {i}: rectangle outside atlas")
            require(record["rotated"] is False and record["trimmed"] is False,
                    f"Frame {i}: rotated/trimmed must be false (not supported)")
            require(same(record["sourceSize"], {"w": width, "h": height}), f"Frame {i}: wrong sourceSize")
            require(same(record["spriteSourceSize"], {"x": 0, "y": 0, "w": width, "h": height}),
                    f"Frame {i}: wrong spriteSourceSize")
            box = (x, y, x + w, y + h)
            for previous in boxes:
                require(not (box[0] < previous[2] and box[2] > previous[0] and
                             box[1] < previous[3] and box[3] > previous[1]), f"Frame {i}: overlapping atlas cells")
            boxes.append(box)
            occupied_draw.rectangle((x, y, x + w - 1, y + h - 1), fill=255)
            image = sheet.crop(box)
            extracted.append(image)
            require(image_equal(image, original), f"Frame {i}: exported pixels differ from editable source")
            require(record["filename"] == source["name"], f"Frame {i}: wrong name")
            require(type(record["duration"]) is int and record["duration"] == source["duration_ms"],
                    f"Frame {i}: duration differs from source")
            pivot = pivot_value(record["pivot"], width, height)
            require(pivot == list(source.get("pivot", project["pivot"])), f"Frame {i}: pivot differs from source")
            pivots.append(tuple(pivot))
            opaque = {(px, py) for py in range(height) for px in range(width) if image.getpixel((px, py))[3]}
            isolated = sorted((px, py) for px, py in opaque if not any(
                (px + dx, py + dy) in opaque for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
            if isolated:
                flags.append({"frame": i, "kind": "isolated_pixels", "count": len(isolated),
                              "sample": isolated[:12], "action": "inspect; eyes, sparks and thin diagonals may be intentional"})
            if not opaque:
                flags.append({"frame": i, "kind": "empty_frame", "action": "confirm intentional hold/blank"})
        require(ImageChops.multiply(sheet.getchannel("A"), ImageChops.invert(occupied)).getbbox() is None,
                "Visible pixels outside declared atlas cells")
        checks["atlas_cells_and_source_pixels"] = True
        if project["usage"] == "sprite":
            for tag in project["tags"]:
                bottoms = {}
                for i in range(tag["from"], tag["to"] + 1):
                    box = extracted[i].getchannel("A").getbbox()
                    if box:
                        bottoms[i] = box[3] - pivots[i][1]
                if len(set(bottoms.values())) > 1:
                    flags.append({"kind": "baseline_shift", "tag": tag["name"],
                                  "lowest_row_minus_pivot": bottoms,
                                  "action": "check feet for sinking/floating; jumps and hops may be intentional"})
        if len(set(pivots)) > 1:
            groups = {}
            for i, pivot in enumerate(pivots):
                groups.setdefault(f"{pivot[0]},{pivot[1]}", []).append(i)
            flags.append({"kind": "changing_pivots", "frames_by_pivot": groups,
                          "action": "confirm per-frame pivots are intentional (a shadow or effect may need its own)"})
        colors = {p[:3] for image in extracted for p in pixels(image) if p[3]}
        require(len(colors) <= project["max_colors"], "Exported color budget exceeded")
        declared = {rgba(c)[:3] for c in project["palette"] if rgba(c)[3]}
        require(not declared or colors <= declared, "Exported pixels outside palette")
        require(project["alpha_mode"] != "binary" or all(
            p[3] in (0, 255) for image in extracted for p in pixels(image)), "Exported binary alpha violated")
        checks["palette_and_alpha"] = {"colors_used": len(colors), "budget": project["max_colors"],
                                       "alpha_mode": project["alpha_mode"]}
        master = load_png(asset_path(root, "master.png"))
        require(image_equal(master, expected[0]), "master.png differs from first native frame")
        display = load_png(asset_path(root, "display.png"))
        require(image_equal(display, master.resize((width * scale, height * scale), Image.Resampling.NEAREST)),
                "display.png is not the declared integer nearest-neighbor enlargement")
        checks["master_and_display"] = True
        spec = meta["preview"]
        columns = integer(spec["columns"], "preview.columns", 1)
        preview = load_png(asset_path(root, spec["file"]))
        require(image_equal(preview, contact_sheet(expected, columns, scale)),
                "preview.png is stale or differs from the exported frames; re-export before visual review")
        checks["preview_matches_frames"] = True
        review_spec = meta["review"]
        review = load_png(asset_path(root, review_spec["file"]))
        require(image_equal(review, review_sheet(project, expected, review_spec["scale"],
                                                max_width=review_spec["max_width"],
                                                label_scale=review_spec["label_scale"],
                                                ground=review_spec.get("ground"))),
                "review.png is stale or differs from the exported frames; re-export before visual review")
        checks["review_matches_frames"] = True
        gifs = meta.get("gifs", [])
        require(isinstance(gifs, list) and all(isinstance(s, dict) for s in gifs), "meta.gifs must be a list of objects")
        for i, spec in enumerate(gifs):
            object_fields(spec, {"file": str, "indices": list, "durations": list, "loop": bool,
                                 "tag": None, "background": None}, f"meta.gifs[{i}]")
            require(spec["tag"] is None or isinstance(spec["tag"], str), f"meta.gifs[{i}].tag must be a string or null")
            require(spec["background"] is None or isinstance(spec["background"], str),
                    f"meta.gifs[{i}].background must be a hex color or null")
        require(len({s.get("file") for s in gifs}) == len(gifs) and len({s.get("tag") for s in gifs}) == len(gifs),
                "Duplicate GIF file or tag in manifest")
        for spec in gifs:
            require(isinstance(spec.get("indices"), list) and all(type(i) is int for i in spec["indices"]) and
                    isinstance(spec.get("durations"), list) and all(type(d) is int for d in spec["durations"]) and
                    type(spec.get("loop")) is bool and (spec.get("tag") is None or isinstance(spec.get("tag"), str)),
                    f"Malformed GIF metadata: {spec.get('file')!r}")
            require(isinstance(spec.get("file"), str) and
                    re.fullmatch(r"animation(-[A-Za-z0-9][A-Za-z0-9_-]{0,63})?\.gif", spec["file"]),
                    f"Unexpected GIF file name in manifest: {spec.get('file')!r}")
            tag = next((tag for tag in project["tags"] if tag["name"] == spec["tag"]), None) if spec["tag"] else None
            require(not spec["tag"] or tag is not None, "GIF refers to unknown tag")
            indices = tag_indices(tag) if tag else list(range(len(expected)))
            times = [project["frames"][i]["duration_ms"] for i in indices]
            loop = tag["loop"] if tag else False
            require(spec["indices"] == indices and spec["durations"] == times and spec["loop"] == loop,
                    f"{spec['file']}: selection, durations or loop differ from source")
            frames = gif_expected([expected[i] for i in indices], times, scale, spec["background"])
            check_gif(asset_path(root, spec["file"]).read_bytes(), frames, times, loop)
        listed = {spec["file"] for spec in meta.get("gifs", [])}
        stray = [path.name for path in generated_gifs(root) if path.name not in listed]  # exact names
        stray += [f"{path.name}/" for path in root.iterdir()
                  if path.is_dir() and path.name.lower().startswith("animation")]  # legacy nested output
        if stray:
            flags.append({"kind": "unreferenced_outputs", "files": stray,
                          "action": "stale GIFs from an earlier export; re-export with --overwrite or delete"})
        if meta.get("gifs"):
            checks["gif_pixels_timing_and_loop"] = [spec["file"] for spec in meta["gifs"]]
        checks["frame_count"] = len(records)
        checks["native_size"] = [width, height]
        report["ok"] = True
    except (ValueError, OSError, KeyError, TypeError, AttributeError, OverflowError) as error:
        message = str(error)
        if "re-export" not in message:
            message += "; fix the source/build script or re-export the asset"
        report["errors"].append(message)
    except Exception as error:  # corrupt files can raise anything inside Pillow
        report["errors"].append(f"Unreadable or corrupt asset ({type(error).__name__}: {error})")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path, help="Exported sheet.json")
    args = parser.parse_args(argv)
    report = validate(args.manifest)
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    if not report["ok"]:
        print(f"Validation failed for {args.manifest}: {'; '.join(report['errors'])}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
