#!/usr/bin/env python3
"""Editable native pixel art: Python API and deterministic JSON-to-PNG atlas export.

Examples:
  python pixel_art.py render source.json --out art/slime --dry-run
  python pixel_art.py render source.json --out art/slime --gif --gif-tag idle
Color interpolation is adapted from Gamezxz/pixel-art-studio (MIT); see ../LICENSE.
"""
from __future__ import annotations

import argparse
import copy as copy_module
import io
import json
import math
import os
import re
import string
import sys
import textwrap
import warnings
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    raise SystemExit("Pillow is required. Install it in the project's Python environment: python -m pip install Pillow")

FORMAT = "dz-pixel-art/v2"
FORMATS = ("dz-pixel-art/v1", FORMAT)
ATLAS_VERSION = 3
NEAREST = Image.Resampling.NEAREST
SHAPES = {"pixel": 2, "line": 4, "rect": 4, "ellipse": 4}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
MAX_DEPTH = 32  # component nesting limit
MAX_CANVAS_SIDE = 4096
MAX_CANVAS_PIXELS = 4_194_304
BITMAP_ALPHABET = string.ascii_letters + string.digits
REVIEW_BUDGET = 1500
REVIEW_MAX_SCALE = 8
REVIEW_LABEL_SCALE = 2


def object_fields(value, required, where):
    """Check required JSON keys before indexing, with actionable diagnostics."""
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be an object; fix the source/build script or re-export the manifest")
    for key, kind in required.items():
        if key not in value:
            raise ValueError(f"Missing {where}.{key}; fix the source/build script or re-export the manifest")
        if kind is not None and type(value[key]) is not kind:
            raise ValueError(f"{where}.{key} must be {kind.__name__}; "
                             "fix the source/build script or re-export the manifest")


def canvas_size(width, height, where):
    integer(width, f"{where}.width", 1)
    integer(height, f"{where}.height", 1)
    if max(width, height) > MAX_CANVAS_SIDE or width * height > MAX_CANVAS_PIXELS:
        raise ValueError(f"{where}: canvas {width}x{height} exceeds limits "
                         f"({MAX_CANVAS_SIDE}px per side, {MAX_CANVAS_PIXELS} pixels); use smaller cells")


def bitmap_rows(rows, where):
    if not isinstance(rows, list) or not rows or not all(isinstance(r, str) for r in rows):
        raise ValueError(f"{where}: bitmap rows must be a non-empty list of strings; fix rows in the source/build script")
    expected = len(rows[0])
    for index, row in enumerate(rows):
        if len(row) != expected:
            raise ValueError(f"{where}: bitmap row {index}: expected length {expected}, actual {len(row)}; "
                             "fix rows in the source/build script")


def portable_name(value, kind, seen):
    """Tags and frames may become file names: 1-64 of [A-Za-z0-9_-], unique ignoring case."""
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"{kind} name {value!r} must be 1-64 characters of A-Z, a-z, 0-9, '_' or '-', "
                         "starting with a letter or digit")
    if value.lower() in seen:
        raise ValueError(f"Duplicate {kind} name {value!r} (names must differ ignoring case)")
    seen.add(value.lower())
    return value


def integer(value, name, minimum=0):
    if type(value) is not int or (minimum is not None and value < minimum):
        bound = "" if minimum is None else f" >= {minimum}"
        raise ValueError(f"{name} must be an integer{bound}: {value!r}")
    return value


def boolean(value, name):
    if type(value) is not bool:
        raise ValueError(f"{name} must be true or false: {value!r}")
    return value


def rgba(color):
    if color is None:
        return (0, 0, 0, 0)
    if not isinstance(color, str) or not color.startswith("#") or len(color) not in (7, 9):
        raise ValueError(f"Expected #RRGGBB or #RRGGBBAA: {color!r}")
    text = color[1:] + ("ff" if len(color) == 7 else "")
    if any(c not in "0123456789abcdefABCDEF" for c in text):
        raise ValueError(f"Invalid hex color: {color!r}")
    return tuple(int(text[i:i + 2], 16) for i in range(0, 8, 2))


def hex_color(color):
    values = rgba(color)
    return "#" + "".join(f"{v:02x}" for v in (values[:3] if values[3] == 255 else values))


def mix(first, second, amount=0.5):
    """Optional RGB interpolation, adapted from pixelstudio.mix; not palette snapping."""
    if not 0 <= amount <= 1:
        raise ValueError("mix amount must be between 0 and 1")
    a, b = rgba(first), rgba(second)
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * amount):02x}" for i in range(3))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def safe_write(target, data):
    """Replace a regular file without following links: symlinks are refused, a hardlinked
    target gets a new file (the other link keeps its content)."""
    target = Path(target)
    if target.is_symlink():
        raise ValueError(f"Refusing to write through a symlink: {target}; remove it first")
    if target.exists() and not target.is_file():
        raise ValueError(f"Target is not a regular file: {target}")
    temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()


def save_source(project, path):
    render_project(project)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_write(target, json_bytes(project))


def png_bytes(image):
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=False)
    return output.getvalue()


def pixels(image):
    """Support both installed Pillow and the newer nondeprecated pixel iterator."""
    return getattr(image, "get_flattened_data", image.getdata)()


def pivot_value(value, width, height):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("pivot must contain x and y")
    x, y = (integer(v, "pivot coordinate") for v in value)
    if x > width or y > height:
        raise ValueError(f"pivot {value} is outside cell boundaries {width}x{height}")
    return [x, y]


def point_value(value, name):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{name} must contain x and y")
    return [integer(v, f"{name} coordinate", None) for v in value]


def tag_indices(tag):
    indices = list(range(tag["from"], tag["to"] + 1))
    if tag["direction"] == "reverse":
        return indices[::-1]
    if tag["direction"] == "pingpong":
        return indices + indices[-2:0:-1]
    return indices


def check_tags(tags, count):
    names = set()
    if not isinstance(tags, list):
        raise ValueError("tags must be a list")
    for tag in tags:
        if not isinstance(tag, dict):
            raise ValueError("each tag must be an object")
        object_fields(tag, {"name": str, "from": int, "to": int, "direction": str, "loop": bool}, "source.tags[]")
        name = portable_name(tag.get("name"), "tag", names)
        start = integer(tag.get("from"), "tag.from")
        end = integer(tag.get("to"), "tag.to")
        if not start <= end < count:
            raise ValueError(f"Tag {name}: invalid inclusive range {start}..{end}")
        if tag.get("direction") not in ("forward", "reverse", "pingpong"):
            raise ValueError(f"Tag {name}: invalid direction")
        boolean(tag.get("loop"), f"Tag {name} loop")


def image_equal(a, b):
    """Compare visible RGBA; RGB under fully transparent pixels is immaterial."""
    if a.size != b.size:
        return False
    if a.mode == b.mode == "RGBA" and a.tobytes() == b.tobytes():
        return True
    return all((pa == pb if pa[3] or pb[3] else True)
               for pa, pb in zip(pixels(a.convert("RGBA")), pixels(b.convert("RGBA"))))


def place(canvas, image, xy, where):
    """Composite image at xy; reject placements that would crop visible pixels."""
    box = image.getchannel("A").getbbox()
    if box is None:
        return
    left, top = xy[0] + box[0], xy[1] + box[1]
    right, bottom = xy[0] + box[2], xy[1] + box[3]
    if left < 0 or top < 0 or right > canvas.width or bottom > canvas.height:
        raise ValueError(f"{where}: visible pixels at {left},{top}..{right - 1},{bottom - 1} "
                         f"leave the {canvas.width}x{canvas.height} canvas; move it or enlarge the cell")
    canvas.alpha_composite(image.crop(box), (left, top))


class Renderer:
    """Replay validated drawing commands. Component renders are cached per flip."""

    def __init__(self, project):
        components = project.get("components", {})
        if not isinstance(components, dict):
            raise ValueError("components must be an object")
        for name, component in components.items():
            if not isinstance(name, str) or not name or not isinstance(component, dict):
                raise ValueError(f"Invalid component {name!r}")
            object_fields(component, {"size": list, "commands": list}, f"source.components.{name}")
            size = component.get("size")
            if not isinstance(size, list) or len(size) != 2:
                raise ValueError(f"Component {name}: size must be [width, height]")
            canvas_size(*size, f"component {name}")
        self.components = components
        self.cache = {}
        self.check_graph()
        for name in components:  # validate the whole graph, not only parts in use
            self.component(name, False, False, ())

    def check_graph(self):
        """Iteratively reject unknown references, cycles and nesting deeper than MAX_DEPTH."""
        children = {}
        for name, component in self.components.items():
            commands = component["commands"]
            uses = []
            for command in commands:
                if isinstance(command, dict) and command.get("op") == "use":
                    object_fields(command, {"component": str}, f"source.components.{name}/use")
                    uses.append(command["component"])
            for child in uses:
                if child not in self.components:
                    raise ValueError(f"Component {name}: unknown component {child!r}")
            children[name] = uses
        depth, state = {}, {}
        for root in children:
            stack = [(root, iter(children[root]))]
            state[root] = "open"
            while stack:
                node, pending = stack[-1]
                child = next(pending, None)
                if child is None:
                    depth[node] = 1 + max((depth[c] for c in children[node]), default=0)
                    if depth[node] > MAX_DEPTH:
                        raise ValueError(f"Component nesting deeper than {MAX_DEPTH} at {node!r}")
                    state[node] = "done"
                    stack.pop()
                elif state.get(child) == "open":
                    path = [n for n, _ in stack] + [child]
                    raise ValueError(f"Component cycle: {' -> '.join(path[path.index(child):])}")
                elif child not in state:
                    state[child] = "open"
                    stack.append((child, iter(children[child])))

    def component(self, name, flip_x, flip_y, stack):
        if name not in self.components:
            raise ValueError(f"Unknown component: {name!r}")
        if name in stack:
            raise ValueError(f"Component cycle: {' -> '.join(stack + (name,))}")
        if len(stack) >= MAX_DEPTH:
            raise ValueError(f"Component nesting deeper than {MAX_DEPTH} at {name!r}")
        key = (name, flip_x, flip_y)
        if key not in self.cache:
            width, height = self.components[name]["size"]
            image = Image.new("RGBA", (width, height))
            self.draw(image, self.components[name].get("commands"), f"component {name}", stack + (name,))
            if flip_x:
                image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if flip_y:
                image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            self.cache[key] = image
        return self.cache[key]

    @staticmethod
    def bitmap(canvas, command, where):
        """Rows of single-character keys; '.' leaves pixels untouched."""
        x0, y0 = point_value(command.get("xy"), f"{where}/bitmap")
        rows, legend = command.get("rows"), command.get("legend")
        bitmap_rows(rows, where)
        if not isinstance(legend, dict) or "." in legend or any(
                not isinstance(k, str) or len(k) != 1 for k in legend):
            raise ValueError(f"{where}: bitmap legend maps single characters (not '.') to colors")
        colors = {key: rgba(value) for key, value in legend.items()}
        for dy, row in enumerate(rows):
            for dx, key in enumerate(row):
                if key == ".":
                    continue
                if key not in colors:
                    raise ValueError(f"{where}: bitmap key {key!r} at row {dy}, column {dx} is not in legend")
                x, y = x0 + dx, y0 + dy
                if not (0 <= x < canvas.width and 0 <= y < canvas.height):
                    raise ValueError(f"{where}: bitmap pixel {x},{y} exceeds {canvas.width}x{canvas.height} canvas")
                canvas.putpixel((x, y), colors[key])

    def draw(self, canvas, commands, where, stack=()):
        if not isinstance(commands, list):
            raise ValueError(f"{where}: commands must be a list")
        draw = ImageDraw.Draw(canvas)
        for command in commands:
            if not isinstance(command, dict):
                raise ValueError(f"{where}: each command must be an object")
            object_fields(command, {"op": str}, f"{where}.command")
            op = command["op"]
            required = {"xy": list}
            if op == "use":
                required["component"] = str
            elif op == "bitmap":
                required.update(rows=list, legend=dict)
            elif op == "recolor":
                required = {"from": str, "to": None}
            else:
                required["color"] = None
            object_fields(command, required, f"{where}/{op}")
            if op == "use":
                xy = point_value(command.get("xy"), f"{where}/use")
                flip_x = boolean(command.get("flip_x", False), f"{where}/use flip_x")
                flip_y = boolean(command.get("flip_y", False), f"{where}/use flip_y")
                name = command.get("component")
                place(canvas, self.component(name, flip_x, flip_y, stack), xy, f"{where}/use {name}")
                continue
            if op == "bitmap":
                self.bitmap(canvas, command, where)
                continue
            if op == "recolor":
                source, target = rgba(command.get("from")), rgba(command.get("to"))
                if not source[3]:
                    raise ValueError(f"{where}: recolor 'from' must be a visible color")
                canvas.putdata([target if p == source else p for p in pixels(canvas)])
                continue
            xy = command.get("xy")
            if op == "polygon":
                valid = isinstance(xy, list) and len(xy) >= 6 and len(xy) % 2 == 0
            else:
                valid = op in SHAPES and isinstance(xy, list) and len(xy) == SHAPES[op]
            if not valid:
                raise ValueError(f"{where}: invalid {op!r} coordinates {xy!r}")
            for i, value in enumerate(xy):
                integer(value, f"{where}/{op} coordinate")
                if value >= (canvas.width if i % 2 == 0 else canvas.height):
                    raise ValueError(f"{where}: {op} exceeds {canvas.width}x{canvas.height} canvas")
            if op in ("rect", "ellipse") and (xy[2] < xy[0] or xy[3] < xy[1]):
                raise ValueError(f"{where}: reversed {op} bounds")
            color = rgba(command.get("color"))
            if op == "pixel":
                draw.point(tuple(xy), fill=color)
            elif op == "polygon":
                draw.polygon(list(zip(xy[::2], xy[1::2])), fill=color)
            else:
                {"rect": draw.rectangle, "ellipse": draw.ellipse, "line": draw.line}[op](tuple(xy), fill=color)


def render_project(project):
    object_fields(project, {"format": str, "width": int, "height": int, "pivot": list,
                           "max_colors": int, "alpha_mode": str, "usage": str, "palette": list,
                           "frames": list, "tags": list}, "source")
    if project.get("format") not in FORMATS:
        raise ValueError(f"source format must be one of {', '.join(FORMATS)}")
    width = integer(project.get("width"), "width", 1)
    height = integer(project.get("height"), "height", 1)
    canvas_size(width, height, "source")
    pivot_value(project.get("pivot"), width, height)
    budget = integer(project.get("max_colors"), "max_colors", 1)
    if project.get("alpha_mode") not in ("binary", "rgba"):
        raise ValueError("alpha_mode must be binary or rgba")
    if project.get("usage") not in ("sprite", "tile"):
        raise ValueError("usage must be sprite or tile")
    palette = project.get("palette")
    if not isinstance(palette, list):
        raise ValueError("palette must be a list (empty means unconstrained)")
    colors = {rgba(c)[:3] for c in palette if rgba(c)[3]}
    if len(colors) > budget:
        raise ValueError("palette exceeds max_colors")
    frames = project.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("source must contain at least one frame")
    check_tags(project.get("tags"), len(frames))
    renderer = Renderer(project)
    images, names = [], set()
    for number, frame in enumerate(frames):
        if not isinstance(frame, dict):
            raise ValueError(f"Frame {number}: must be an object")
        object_fields(frame, {"name": str, "duration_ms": int, "layers": list}, f"source.frames[{number}]")
        name = portable_name(frame.get("name"), "frame", names)
        integer(frame.get("duration_ms"), f"frame {name} duration_ms", 1)
        pivot_value(frame.get("pivot", project["pivot"]), width, height)
        result = Image.new("RGBA", (width, height))
        layers = frame.get("layers")
        if not isinstance(layers, list):
            raise ValueError(f"Frame {name}: layers must be a list (empty means a blank frame)")
        layer_names = set()
        for layer in layers:
            object_fields(layer, {"name": str, "commands": list}, f"source.frames[{number}].layers[]")
            lname = layer.get("name") if isinstance(layer, dict) else None
            if not isinstance(lname, str) or not lname or lname in layer_names:
                raise ValueError(f"Frame {name}: invalid or duplicate layer name")
            layer_names.add(lname)
            where = f"Frame {name}, layer {lname}"
            canvas = Image.new("RGBA", (width, height))
            renderer.draw(canvas, layer.get("commands"), where)
            offset = point_value(layer.get("offset", [0, 0]), f"{where} offset")
            if offset != [0, 0]:
                shifted = Image.new("RGBA", (width, height))
                place(shifted, canvas, offset, f"{where} offset {offset}")
                canvas = shifted
            if not boolean(layer.get("visible", True), f"{where} visible"):
                continue
            layer_colors = {p[:3] for p in pixels(canvas) if p[3]}
            if colors and layer_colors - colors:
                raise ValueError(f"{where}: colors outside declared palette "
                                 f"{['#%02x%02x%02x' % c for c in sorted(layer_colors - colors)[:5]]}")
            result = Image.alpha_composite(result, canvas)
        images.append(result)
    used = {p[:3] for image in images for p in pixels(image) if p[3]}
    if colors and used - colors:
        raise ValueError("Compositing semi-transparent layers created colors outside the palette "
                         f"{['#%02x%02x%02x' % c for c in sorted(used - colors)[:5]]}; "
                         "flatten those overlaps or add the result colors to the palette")
    if len(used) > budget:
        raise ValueError(f"Rendered set uses {len(used)} RGB colors, budget is {budget}")
    if project["alpha_mode"] == "binary" and any(p[3] not in (0, 255) for image in images for p in pixels(image)):
        raise ValueError("binary alpha policy violated by semi-transparent pixels")
    return images


class Sprite:
    """Record editable drawing commands. Frames/tags are zero-based; bounds inclusive.

    Drawing goes to the selected frame layer, or to a component after component().
    Components are reusable parts: edit once, every use() updates.
    """

    def __init__(self, width, height, palette=None, max_colors=16, pivot=None,
                 alpha_mode="binary", usage="sprite"):
        canvas_size(width, height, "Sprite")
        self.last_import = None
        self.project = {"format": FORMAT, "width": width, "height": height,
                        "palette": [hex_color(c) for c in (palette or [])],
                        "max_colors": max_colors, "pivot": list(pivot or (width // 2, height)),
                        "alpha_mode": alpha_mode, "usage": usage, "components": {},
                        "frames": [], "tags": []}
        self._frame = None
        self._layer = None
        self._component = None

    def new_frame(self, name, duration_ms=100, copy=False, pivot=None):
        if copy and self._frame is None:
            raise ValueError("No current frame to copy")
        layers = copy_module.deepcopy(self._frame["layers"]) if copy else []
        frame = {"name": name, "duration_ms": duration_ms, "layers": layers}
        if pivot is not None:
            frame["pivot"] = list(pivot)
        self.project["frames"].append(frame)
        self._frame, self._component = frame, None
        self._layer = layers[-1]["name"] if layers else None
        return self

    def frame(self, index):
        integer(index, "frame index")
        if index >= len(self.project["frames"]):
            raise ValueError(f"Frame index {index} does not exist")
        self._frame, self._component = self.project["frames"][index], None
        layers = self._frame["layers"]
        self._layer = layers[-1]["name"] if layers else None
        return self

    def _current_layer(self, name=None):
        if self._frame is None:
            raise ValueError("Call new_frame() before drawing on a layer")
        name = name or self._layer or "main"
        for layer in self._frame["layers"]:
            if layer["name"] == name:
                return layer
        layer = {"name": name, "commands": []}
        self._frame["layers"].append(layer)
        return layer

    def layer(self, name, offset=None, visible=None):
        """Select or create a layer (composited in insertion order); leave component mode."""
        self._component = None
        layer = self._current_layer(name)
        self._layer = name
        if offset is not None:
            layer["offset"] = point_value(offset, "layer offset")
        if visible is not None:
            layer["visible"] = boolean(visible, "layer visible")
        return self

    def offset(self, dx, dy):
        """Set (not add to) the selected layer's offset, e.g. (0, 1) for a 1px bob. Cropping is rejected."""
        self._current_layer()["offset"] = point_value([dx, dy], "layer offset")
        return self

    def component(self, name, width, height):
        """Select (or create) a reusable part with its own local canvas."""
        canvas_size(width, height, f"component {name}")
        components = self.project.setdefault("components", {})
        if name in components and components[name]["size"] != [width, height]:
            raise ValueError(f"Component {name} already exists with size {components[name]['size']}")
        components.setdefault(name, {"size": [width, height], "commands": []})
        self._component = name
        return self

    def _commands(self):
        if self._component is not None:
            return self.project["components"][self._component]["commands"]
        return self._current_layer()["commands"]

    def _draw(self, op, xy, color):
        self._commands().append({"op": op, "xy": list(xy),
                                 "color": hex_color(color) if color is not None else None})
        return self

    def pixel(self, x, y, color):
        return self._draw("pixel", [x, y], color)

    def line(self, x0, y0, x1, y1, color):
        return self._draw("line", [x0, y0, x1, y1], color)

    def rect(self, x0, y0, x1, y1, color):
        return self._draw("rect", [x0, y0, x1, y1], color)

    def ellipse(self, x0, y0, x1, y1, color):
        return self._draw("ellipse", [x0, y0, x1, y1], color)

    def polygon(self, points, color):
        return self._draw("polygon", [coordinate for point in points for coordinate in point], color)

    def bitmap(self, x, y, rows, legend):
        """Paint text rows at x,y. rows: list or multi-line string; legend: {"a": "#rrggbb"}.

        '.' is transparent (leaves pixels untouched); map a key to None to erase.
        """
        if isinstance(rows, str):
            rows = [row.strip() for row in rows.strip().splitlines() if row.strip()]
        where = (f"component {self._component}" if self._component is not None else
                 f"Frame {self._frame['name']}, layer {self._layer or 'main'}" if self._frame else "Sprite")
        if isinstance(rows, tuple):
            rows = list(rows)
        bitmap_rows(rows, where)
        used = set("".join(rows))
        self._commands().append({"op": "bitmap", "xy": [x, y], "rows": list(rows),
                                 "legend": {k: hex_color(v) if v is not None else None
                                            for k, v in legend.items() if k in used}})
        return self

    def use(self, name, x=0, y=0, flip_x=False, flip_y=False):
        """Draw a component's top-left at x,y (may be negative if no visible pixel is cropped)."""
        command = {"op": "use", "component": name, "xy": [x, y]}
        if flip_x:
            command["flip_x"] = True
        if flip_y:
            command["flip_y"] = True
        self._commands().append(command)
        return self

    def recolor(self, source, target):
        """Replace one exact color in what this layer/component has drawn so far."""
        self._commands().append({"op": "recolor", "from": hex_color(source),
                                 "to": hex_color(target) if target is not None else None})
        return self

    def tag(self, name, start, end, direction="forward", loop=True):
        self.project["tags"].append({"name": name, "from": start, "to": end,
                                     "direction": direction, "loop": loop})
        return self

    def import_png(self, path, frame=None, *, box=None):
        """Import a cell into the selected layer/component without changing its pixels.

        box=(left, top, right, bottom) uses exclusive right/bottom edges. The region
        must match the selected canvas. last_import reports encoding/colors/commands;
        palettes larger than BITMAP_ALPHABET use lossless runs and emit a warning.
        """
        with Image.open(path) as opened:
            count = getattr(opened, "n_frames", 1)
            if count > 1 and frame is None:
                raise ValueError(f"{path} has {count} frames; pass frame=<index> to import one")
            if frame is not None:
                integer(frame, "import frame")
                if frame >= count:
                    raise ValueError(f"{path} has no frame {frame}")
                opened.seek(frame)
            if box is not None:
                if not isinstance(box, (list, tuple)) or len(box) != 4:
                    raise ValueError("import box must be (left, top, right, bottom), exclusive right/bottom")
                left, top, right, bottom = [integer(v, "import box coordinate") for v in box]
                if not (left < right <= opened.width and top < bottom <= opened.height):
                    raise ValueError(f"import box {box} must be a non-empty region inside {opened.size}")
                image = opened.crop((left, top, right, bottom)).convert("RGBA")
            else:
                image = opened.convert("RGBA")
        size = (self.project["components"][self._component]["size"] if self._component is not None else
                [self.project["width"], self.project["height"]])
        if image.size != tuple(size):
            raise ValueError(f"Import must already match selected native cell size {size}; no implicit resampling")
        colors = sorted({p for p in pixels(image) if p[3]})
        before = len(self._commands())
        if len(colors) <= len(BITMAP_ALPHABET):
            keys = dict(zip(colors, BITMAP_ALPHABET))
            rows = ["".join(keys.get(image.getpixel((x, y)), ".") for x in range(image.width))
                    for y in range(image.height)]
            legend = {key: "#" + "".join(f"{v:02x}" for v in color) for color, key in keys.items()}
            self.bitmap(0, 0, rows, legend)
            self.last_import = {"encoding": "bitmap", "colors": len(colors), "commands": 1}
            return self
        warnings.warn(f"Import has {len(colors)} colors, exceeding the {len(BITMAP_ALPHABET)}-character "
                      "bitmap legend; using lossless runs", RuntimeWarning, stacklevel=2)
        for y in range(image.height):
            x = 0
            while x < image.width:
                color, end = image.getpixel((x, y)), x + 1
                while end < image.width and image.getpixel((end, y)) == color:
                    end += 1
                if color[3]:
                    self.rect(x, y, end - 1, y, "#" + "".join(f"{v:02x}" for v in color))
                x = end
        self.last_import = {"encoding": "runs", "colors": len(colors), "commands": len(self._commands()) - before}
        return self


def tile_preview(image, repeats=3, scale=4):
    integer(repeats, "repeats", 1)
    integer(scale, "scale", 1)
    result = Image.new("RGBA", (image.width * repeats, image.height * repeats))
    for y in range(repeats):
        for x in range(repeats):
            result.paste(image, (x * image.width, y * image.height))
    return result.resize((result.width * scale, result.height * scale), NEAREST)


def render_named(project):
    """Rendered frames as {frame name: RGBA image}, in frame order."""
    return dict(zip([frame["name"] for frame in project["frames"]], render_project(project)))


def tile_map(tiles, rows, key):
    """Review map from rendered tiles: rows of single-character keys, key maps each to a tile name."""
    width, height = next(iter(tiles.values())).size
    result = Image.new("RGBA", (max(len(row) for row in rows) * width, len(rows) * height))
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char not in key or key[char] not in tiles:
                raise ValueError(f"tile_map: row {y}, column {x}: {char!r} has no tile; fix rows or key")
            result.alpha_composite(tiles[key[char]], (x * width, y * height))
    return result


def scene(base, sprites):
    """Review scene: a copy of base with sprites pasted in ground-row order (y-sorted).

    Each sprite is {"image", "at": (x, y)} plus optional "pivot" (default bottom centre),
    "flip_x" and "sort" (default True; False draws it first, e.g. a ground shadow).
    at is where the pivot lands on the base, so feet stand on that point.
    """
    result = base.convert("RGBA")
    for sprite in sorted(sprites, key=lambda s: (s.get("sort", True), s["at"][1])):
        image = sprite["image"]
        px, py = sprite.get("pivot", (image.width // 2, image.height))
        if sprite.get("flip_x", False):
            image, px = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT), image.width - px
        place(result, image, (sprite["at"][0] - px, sprite["at"][1] - py), "scene sprite")
    return result


def color_and_gray(image, scale=4):
    """Enlarged image above its grayscale copy: the value check for scenes and backgrounds."""
    integer(scale, "scale", 1)
    big = image.convert("RGBA").resize((image.width * scale, image.height * scale), NEAREST)
    both = Image.new("RGBA", (big.width, big.height * 2 + 8), (48, 48, 56, 255))
    both.paste(big, (0, 0))
    both.paste(big.convert("L").convert("RGBA"), (0, big.height + 8))
    return both


def contact_sheet(images, columns, scale):
    """Checkerboard review sheet (not a game asset); the validator rebuilds it exactly."""
    width, height = images[0].size
    rows = math.ceil(len(images) / columns)
    preview = Image.new("RGBA", (columns * (width + 2), rows * (height + 2)))
    preview.putdata([(shade, shade, shade + 4, 255)
                     for y in range(preview.height) for x in range(preview.width)
                     for shade in [47 if (x // 4 + y // 4) % 2 else 36]])
    for i, image in enumerate(images):
        preview.alpha_composite(image, ((i % columns) * (width + 2) + 1, (i // columns) * (height + 2) + 1))
    return preview.resize((preview.width * scale, preview.height * scale), NEAREST)


# 3x5 bitmap font so review labels render identically on every Pillow version.
GLYPHS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:/()", """
010101111101101 110101110101110 011100100100011 110101101101110 111100110100111
111100110100100 011100101101011 101101111101101 111010010010111 001001001101010
101101110101101 100100100100111 101111111101101 110101101101101 010101101101010
110101110100100 010101101111011 110101110110101 011100010001110 111010010010010
101101101101111 101101101101010 101101111111101 101101010101101 101101010010010
111001010100111 111101101101111 010110010010111 110001010100111 110001010001110
101101111001001 111100110001110 011100111101111 111001010010010 111101111101111
111101111001110 000000111000000 000000000000111 000000000000010 000010000010000
001001010100100 001010010010001 100010010010100""".split()))


def draw_label(image, x, y, text, color, scale=REVIEW_LABEL_SCALE):
    for char in text.upper():
        bits = GLYPHS.get(char, "0" * 15)
        for i, bit in enumerate(bits):
            if bit == "1":
                for dy in range(scale):
                    for dx in range(scale):
                        px, py = x + (i % 3) * scale + dx, y + (i // 3) * scale + dy
                        if 0 <= px < image.width and 0 <= py < image.height:
                            image.putpixel((px, py), color)
        x += 4 * scale


def review_groups(project, count):
    groups = [(f"{tag['name']} {'loop' if tag['loop'] else 'once'} {tag['direction']}", tag_indices(tag))
              for tag in project["tags"]]
    tagged = {i for _, indices in groups for i in indices}
    loose = [i for i in range(count) if i not in tagged]
    return groups + ([("frames", loose)] if loose else [])


def review_layout(project, images, scale, max_width, label_scale, grounds=3):
    """Cell width, chunks of (header lines, frame indices, named) and the sheet size.
    named chunks hold untagged frames, labelled by frame name instead of duration."""
    width, height = images[0].size
    groups = review_groups(project, len(images))
    longest = max(len(f"{i}:{frame['duration_ms']}") for i, frame in enumerate(project["frames"]))
    cell = max(width * scale, 4 * label_scale * longest) + 8
    columns = max(1, (max_width - 8) // cell)
    chunks = []
    for label, indices in groups:
        total = sum(project['frames'][i]['duration_ms'] for i in indices)
        for start in range(0, len(indices), columns):
            header = f"{label} {len(indices)}f {total}ms"
            if len(indices) > columns:
                header += f" row {start // columns + 1}/{math.ceil(len(indices) / columns)}"
            lines = textwrap.wrap(header, width=max(1, (max_width - 8) // (4 * label_scale)))
            chunks.append((lines, indices[start:start + columns], label == "frames"))
    sheet_width = max(8 + max(len(indices) for _, indices, _ in chunks) * cell,
                      8 + max(len(line) for lines, _, _ in chunks for line in lines) * 4 * label_scale)
    sheet_height = 8 + sum(len(lines) * 6 * label_scale + height + 8 +
                           grounds * (height * scale + 8) + 5 * label_scale + 8 for lines, _, _ in chunks)
    return cell, chunks, (sheet_width, sheet_height)


def review_parameters(project, images, scale=None, ground=None):
    """Default: the largest enlargement up to 8x that fits 1500x1500 with every tag on one
    row; if no scale does, the largest that fits with wrapped rows; otherwise 2x, wrapped.

    An explicit scale overrides the budget's height, but still wraps at its width.
    ground adds a row on that opaque color (the real level or UI slot color).
    """
    if ground is not None:
        if rgba(ground)[3] != 255:
            raise ValueError("review ground must be an opaque color")
        ground = hex_color(ground)
    rows = 3 + (ground is not None)
    if scale is None:
        groups = len(review_groups(project, len(images)))
        fits = []
        for candidate in range(min(REVIEW_MAX_SCALE, max(2, (REVIEW_BUDGET - 16) // images[0].width)), 1, -1):
            _, chunks, size = review_layout(project, images, candidate, REVIEW_BUDGET, REVIEW_LABEL_SCALE, rows)
            if max(size) <= REVIEW_BUDGET:
                fits.append((candidate, len(chunks) == groups))
        scale = next((c for c, unwrapped in fits if unwrapped), fits[0][0] if fits else 2)
    integer(scale, "review_scale", 2)
    return {"file": "review.png", "scale": scale, "max_width": REVIEW_BUDGET,
            "label_scale": REVIEW_LABEL_SCALE, "ground": ground}


def review_sheet(project, images, scale, *, max_width=REVIEW_BUDGET, label_scale=REVIEW_LABEL_SCALE, ground=None):
    """Wrapped playback rows: a 1x strip, then enlarged on light, mid and dark grounds.

    ground (opaque hex) adds a first enlarged row on the real background and puts the 1x
    strip on it. Tagged frames are labelled index:ms, untagged frames index:name.
    """
    integer(scale, "review.scale", 2)
    integer(max_width, "review.max_width", 64)
    integer(label_scale, "review.label_scale", 2)
    width, height = images[0].size
    grounds = [(232, 232, 232, 255), (122, 122, 122, 255), (20, 20, 24, 255)]
    strip = grounds[1]
    if ground is not None:
        if rgba(ground)[3] != 255:
            raise ValueError("review ground must be an opaque color")
        strip = rgba(ground)
        grounds.insert(0, strip)
    cell, chunks, size = review_layout(project, images, scale, max_width, label_scale, len(grounds))
    limit = (cell - 8) // (4 * label_scale)
    sheet = Image.new("RGBA", size, (48, 48, 56, 255))
    y = 4
    for lines, indices, named in chunks:
        for line in lines:
            draw_label(sheet, 4, y, line, (254, 174, 52, 255), label_scale)
            y += 6 * label_scale
        for n, i in enumerate(indices):
            x = 4 + n * cell
            sheet.paste(Image.new("RGBA", (width + 2, height + 2), strip), (x - 1, y - 1))
            sheet.alpha_composite(images[i], (x, y))
        y += height + 8
        for color in grounds:
            for n, i in enumerate(indices):
                tile = Image.new("RGBA", (width, height), color)
                tile.alpha_composite(images[i])
                sheet.paste(tile.resize((width * scale, height * scale), NEAREST), (4 + n * cell, y))
            y += height * scale + 8
        for n, i in enumerate(indices):
            frame = project["frames"][i]
            draw_label(sheet, 4 + n * cell, y, f"{i}:{frame['name'] if named else frame['duration_ms']}"[:limit],
                       (192, 203, 220, 255), label_scale)
        y += 5 * label_scale + 8
    return sheet


def gif_expected(images, durations, scale, background):
    if background is not None and rgba(background)[3] != 255:
        raise ValueError("GIF background must be opaque")
    expected = []
    for image, duration in zip(images, durations):
        if duration < 20 or duration % 10:
            raise ValueError("GIF durations require multiples of 10ms >=20ms; use PNG/JSON for exact timing")
        if background is not None:
            image = Image.alpha_composite(Image.new("RGBA", image.size, rgba(background)), image)
        elif any(p[3] not in (0, 255) for p in pixels(image)):
            raise ValueError("Semi-alpha requires --gif-background or PNG/JSON output")
        expected.append(image.resize((image.width * scale, image.height * scale), NEAREST))
    return expected


def check_gif(data, expected, durations, loop):
    # Pillow may coalesce adjacent identical frames: compare the timed image stream.
    elapsed, segments = 0, []
    with Image.open(io.BytesIO(data)) as gif:
        if gif.format != "GIF":
            raise ValueError(f"Expected a GIF file, found {gif.format}")
        if loop and gif.info.get("loop") != 0:
            raise ValueError("Looping animation must repeat forever (GIF loop=0)")
        if not loop and "loop" in gif.info:
            raise ValueError(f"One-shot animation must not repeat (GIF has loop={gif.info['loop']})")
        for n in range(gif.n_frames):
            gif.seek(n)
            duration = gif.info.get("duration", 0)
            if duration <= 0:
                raise ValueError("GIF contains a zero-duration frame")
            segments.append((elapsed, elapsed + duration, gif.convert("RGBA")))
            elapsed += duration
    if elapsed != sum(durations):
        raise ValueError("GIF total duration differs from source")
    start = 0
    for image, duration in zip(expected, durations):
        stop = start + duration
        for left, right, decoded in segments:
            if left < stop and right > start and not image_equal(image, decoded):
                raise ValueError("GIF pixels differ from source at its declared timing")
        start = stop


def encode_gif(images, durations, scale, background, loop):
    expected = gif_expected(images, durations, scale, background)
    colors = sorted({p[:3] for image in expected for p in pixels(image) if p[3]})
    transparent = any(p[3] == 0 for image in expected for p in pixels(image))
    if len(colors) + int(transparent) > 256:
        raise ValueError("GIF exceeds 256 palette slots; reduce colors explicitly or export PNG/JSON")
    mapping = {color: i for i, color in enumerate(colors)}
    trans_index = len(colors) if transparent else None
    palette = [channel for color in colors for channel in color]
    palette += [0] * (768 - len(palette))
    indexed = []
    for image in expected:
        frame = Image.new("P", image.size)
        frame.putpalette(palette)
        frame.putdata([mapping[p[:3]] if p[3] else trans_index for p in pixels(image)])
        indexed.append(frame)
    output = io.BytesIO()
    options = {"loop": 0} if loop else {}
    if transparent:
        options["transparency"] = trans_index
    indexed[0].save(output, format="GIF", save_all=True, append_images=indexed[1:],
                    duration=durations, disposal=2, optimize=False, **options)
    data = output.getvalue()
    check_gif(data, expected, durations, loop)
    return data


def export_asset(project, out, *, scale=4, columns=None, padding=1, gif=False,
                 gif_tag=None, gif_background=None, overwrite=False, dry_run=False, review_scale=None,
                 review_ground=None):
    images = render_project(project)
    integer(scale, "scale", 1)
    integer(padding, "padding")
    columns = math.ceil(math.sqrt(len(images))) if columns is None else integer(columns, "columns", 1)
    columns = min(columns, len(images))
    rows = math.ceil(len(images) / columns)
    width, height = images[0].size
    sheet = Image.new("RGBA", (columns * width + (columns + 1) * padding,
                               rows * height + (rows + 1) * padding))
    records = []
    for i, (image, frame) in enumerate(zip(images, project["frames"])):
        x, y = padding + (i % columns) * (width + padding), padding + (i // columns) * (height + padding)
        sheet.paste(image, (x, y))
        records.append({"filename": frame["name"], "frame": {"x": x, "y": y, "w": width, "h": height},
                        "duration": frame["duration_ms"], "pivot": frame.get("pivot", project["pivot"]),
                        "rotated": False, "trimmed": False,
                        "sourceSize": {"w": width, "h": height},
                        "spriteSourceSize": {"x": 0, "y": 0, "w": width, "h": height}})
    meta = {"app": "dz-pixel-art", "version": ATLAS_VERSION, "image": "sheet.png", "source": "source.json",
            "size": {"w": sheet.width, "h": sheet.height}, "scale": "1", "display_scale": scale,
            "preview": {"file": "preview.png", "columns": columns},
            "frameTags": project["tags"], "palette": project["palette"], "max_colors": project["max_colors"],
            "alpha_mode": project["alpha_mode"], "usage": project["usage"]}
    payload = {"source.json": json_bytes(project), "master.png": png_bytes(images[0]),
               "sheet.png": png_bytes(sheet), "display.png": png_bytes(images[0].resize((width * scale, height * scale), NEAREST)),
               "preview.png": png_bytes(contact_sheet(images, columns, scale))}
    tags = [gif_tag] if isinstance(gif_tag, str) else list(gif_tag or [])
    if tags and not gif:
        raise ValueError("--gif-tag requires --gif")
    if gif_background is not None and not gif:
        raise ValueError("--gif-background requires --gif")
    review = review_parameters(project, images, review_scale, review_ground)
    meta["review"] = review
    payload["review.png"] = png_bytes(review_sheet(project, images, review["scale"], max_width=review["max_width"],
                                                 label_scale=review["label_scale"], ground=review["ground"]))
    if gif:
        specs = []
        for name in tags or [None]:
            tag = next((tag for tag in project["tags"] if tag["name"] == name), None) if name else None
            if name and tag is None:
                raise ValueError(f"Unknown GIF tag: {name}")
            if tags.count(name) > 1:
                raise ValueError(f"Duplicate GIF tag: {name}")
            indices = tag_indices(tag) if tag else list(range(len(images)))
            times = [project["frames"][i]["duration_ms"] for i in indices]
            loop = tag["loop"] if tag else False
            file = "animation.gif" if len(tags) <= 1 else f"animation-{name}.gif"
            payload[file] = encode_gif([images[i] for i in indices], times, scale, gif_background, loop)
            specs.append({"file": file, "indices": indices, "durations": times,
                          "background": gif_background, "loop": loop, "tag": name})
        meta["gifs"] = specs
    payload["sheet.json"] = json_bytes({"frames": records, "meta": meta})
    out = Path(out)
    # Exact names: on case-sensitive disks a case variant (ANIMATION.GIF) is a separate stale
    # file; on case-insensitive disks it is the file about to be replaced. Removing it before
    # the swap is correct for both.
    stale = sorted(path.name for path in generated_gifs(out) if path.name not in payload)
    existing = [name for name in payload if (out / name).exists()] + stale
    if existing and not overwrite and not dry_run:
        raise ValueError(f"Outputs already exist in {out}: {', '.join(existing)}; use --overwrite to regenerate")
    artifacts = {name: str(out / name) for name in sorted(payload)}
    if out.exists() and not out.is_dir():
        raise ValueError(f"Output path is not a directory: {out}")
    for name in list(payload) + stale:  # check every target before writing anything
        target = out / name
        if Path(name).name != name or not (NAME_FILE.fullmatch(name) or name in stale):
            raise ValueError(f"Refusing to write unexpected output name: {name!r}")
        if target.is_symlink():
            raise ValueError(f"Refusing to write through a symlink: {target}; remove it first")
        if target.exists() and not target.is_file():
            raise ValueError(f"Output target is not a regular file: {target}")
    if not dry_run:
        out.mkdir(parents=True, exist_ok=True)
        temporary = {}
        try:  # write everything to fresh files, then swap them in; hardlinked targets are untouched
            for name, data in payload.items():
                temporary[name] = out / f".{name}.{os.getpid()}.tmp"
                temporary[name].write_bytes(data)
            for name in stale:
                (out / name).unlink()
            for name, path in temporary.items():
                os.replace(path, out / name)
        finally:
            for path in temporary.values():
                if path.exists():
                    path.unlink()
    return {"ok": True, "dry_run": dry_run, "frames": len(images), "native_size": [width, height],
            "artifacts": artifacts, "removed_stale": stale,
            "would_overwrite": sorted(name for name in payload if (out / name).exists()) if dry_run else [],
            "would_remove": stale if dry_run else []}


GIF_FILE = re.compile(r"animation(-[A-Za-z0-9][A-Za-z0-9_-]{0,63})?\.gif", re.IGNORECASE)
NAME_FILE = re.compile(r"(source\.json|sheet\.json|sheet\.png|master\.png|display\.png|preview\.png|"
                       r"review\.png|animation(-[A-Za-z0-9][A-Za-z0-9_-]{0,63})?\.gif)")


def generated_gifs(folder):
    """Top-level GIFs named like this exporter's output (animation.gif, animation-<tag>.gif)."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if GIF_FILE.fullmatch(path.name))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    render = sub.add_parser("render", help="Validate source and export PNG/atlas assets")
    render.add_argument("source", type=Path)
    render.add_argument("--out", type=Path, required=True)
    render.add_argument("--scale", type=int, default=4)
    render.add_argument("--review-scale", type=int, help="review enlargement >=2; default fits a 1500px budget")
    render.add_argument("--review-ground", help="opaque hex color of the real background; adds a review row on it")
    render.add_argument("--columns", type=int)
    render.add_argument("--padding", type=int, default=1)
    render.add_argument("--gif", action="store_true")
    render.add_argument("--gif-tag", action="append",
                        help="animation tag to export as GIF; repeat for several (animation-<tag>.gif)")
    render.add_argument("--gif-background")
    render.add_argument("--overwrite", action="store_true")
    render.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = export_asset(read_json(args.source), args.out, scale=args.scale,
                              columns=args.columns, padding=args.padding, gif=args.gif,
                              gif_tag=args.gif_tag, gif_background=args.gif_background,
                              overwrite=args.overwrite, dry_run=args.dry_run, review_scale=args.review_scale,
                              review_ground=args.review_ground)
    except Exception as error:  # report every failure as a diagnostic, never a traceback
        print(f"Error rendering {args.source}: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
