"""Validate plan.json and print the timeline before spending minutes on a render.

Usage: python3 -I check_plan.py <project_dir> [--json]
Exit 0 when the plan is renderable, 1 with one line per problem otherwise.
Checks: known element/overlay/mark types, required fields, track shape and frame order,
shot and layer references, files on disk (shots, fonts, audio, images), boxes inside the
frame, scene overlaps and captions inside their scene. Run it after every plan edit.
"""
import json
import sys
from pathlib import Path

EASES = {"inOut", "in", "out", "linear"}
ANIM = {"opacity", "tx", "ty", "rx", "ry", "rz", "scale", "blur"}
ELEMENTS = {
    "backdrop": ({"shot", "z"}, ANIM | {"filter", "marks"}),
    "layer": ({"shot", "name", "z"}, ANIM | {"dx", "dy", "filter", "shadow", "marks"}),
    "image": ({"src", "x", "y", "w", "h", "z"}, ANIM | {"filter", "shadow"}),
    "text": ({"text", "x", "y", "z"}, ANIM | {"w", "font", "size", "color", "align", "letterSpacing", "weight"}),
    "fog": ({"z", "opacity"}, {"seed", "speed", "offset", "filter"}),
    "dust": (set(), {"count", "seed", "color", "zMin", "zMax", "focusZ", "opacity"}),
    "tendrils": ({"z", "rise"}, {"color", "glow", "count", "seed", "filter"}),
}
MARKS = {
    "pulse": ({"x", "y"}, {"color", "delay", "size", "period"}),
    "twinkles": (set(), {"box", "count", "seed", "color"}),
    "glow": ({"x", "y", "w", "h"}, {"color", "opacity"}),
}
CAPTION_STYLE = {"font", "color", "size", "y", "shade", "letterSpacing", "weight", "transform"}
OVERLAYS = {
    "lamp": (set(), {"x", "y", "color", "power", "flicker"}),
    "caption": ({"text", "start", "end"}, CAPTION_STYLE),
    "text": ({"text", "y"}, {"x", "w", "size", "font", "color", "align", "letterSpacing", "weight", "opacity", "blur"}),
    "black": ({"opacity"}, set()),
    "fill": ({"color", "opacity"}, set()),
}
TRACKS = {"z", "opacity", "tx", "ty", "rx", "ry", "rz", "scale", "blur", "rise"}
ENTERS = {"smoke": {"half", "peak", "seed", "filter", "at"}, "flash": {"half", "colors", "at"}}
SHOT_LAYER_KEYS = {"name", "box", "kind", "threshold", "softness", "invert", "radius", "notes"}
SCENE_KEYS = {"name", "dur", "overlap", "fadeIn", "background", "camera", "elements", "overlays", "enter", "notes"}
TOP_KEYS = {"title", "width", "height", "fps", "perspective", "background", "fonts", "look", "audio", "shots", "scenes", "notes"}


class Checker:
    def __init__(self, project: Path):
        self.p = project
        self.errors: list[str] = []
        self.plan = json.loads((project / "plan.json").read_text(encoding="utf-8"))
        self.W = self.plan.get("width", 1920)
        self.H = self.plan.get("height", 1080)

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def file(self, where: str, rel: str, base: str = "") -> None:
        if not (self.p / base / rel).is_file():
            self.err(where, f"file not found: {Path(base) / rel}")

    def value(self, where: str, v, allow_focus: bool) -> None:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return
        if allow_focus and isinstance(v, dict) and set(v) == {"focus"} and isinstance(v["focus"], list) and len(v["focus"]) == 3:
            return
        want = 'a number or {"focus": [px, py, z]}' if allow_focus else "a number"
        self.err(where, f"expected {want}, got {json.dumps(v)}")

    def track(self, where: str, t, dur: int | None, allow_focus: bool = False) -> None:
        if not isinstance(t, list):
            self.value(where, t, allow_focus)
            return
        last = None
        for i, key in enumerate(t):
            if not isinstance(key, list) or len(key) not in (2, 3) or not isinstance(key[0], (int, float)):
                self.err(where, f"key {i} must be [frame, value] or [frame, value, ease], got {json.dumps(key)}")
                continue
            self.value(f"{where}[{i}]", key[1], allow_focus)
            if len(key) == 3 and key[2] not in EASES:
                self.err(where, f"key {i}: unknown ease {key[2]!r} (use {sorted(EASES)})")
            if last is not None and key[0] <= last:
                self.err(where, f"key {i}: frames must increase ({key[0]} after {last})")
            if dur is not None and key[0] > dur:
                self.err(where, f"key {i}: frame {key[0]} is after the scene end ({dur})")
            last = key[0]

    def fields(self, where: str, obj: dict, required: set, optional: set, dur: int | None) -> None:
        for r in sorted(required - set(obj)):
            self.err(where, f"missing {r!r}")
        for key in sorted(set(obj) - required - optional - {"type", "notes"}):
            self.err(where, f"unknown field {key!r}")
        for key in TRACKS & set(obj):
            self.track(f"{where}.{key}", obj[key], dur)

    def box(self, where: str, b) -> None:
        if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)):
            self.err(where, f"box must be [x0, y0, x1, y1], got {json.dumps(b)}")
            return
        x0, y0, x1, y1 = b
        if not (0 <= x0 < x1 <= self.W and 0 <= y0 < y1 <= self.H):
            self.err(where, f"box {b} is empty or outside the {self.W}x{self.H} frame")

    def run(self) -> list[dict]:
        pl = self.plan
        for key in sorted(set(pl) - TOP_KEYS):
            self.err("plan", f"unknown field {key!r}")
        for i, font in enumerate(pl.get("fonts", [])):
            self.file(f"fonts[{i}]", font.get("file", ""), "public")
        for i, a in enumerate(pl.get("audio", [])):
            self.file(f"audio[{i}]", a.get("src", ""), "public")
        layers: dict[str, dict[str, str]] = {}
        for sid, shot in pl.get("shots", {}).items():
            self.file(f"shots.{sid}", shot.get("src", ""))
            names = {}
            for j, el in enumerate(shot.get("layers", [])):
                w = f"shots.{sid}.layers[{j}]"
                if "name" not in el:
                    self.err(w, "missing 'name'")
                    continue
                if el["name"] in names:
                    self.err(w, f"duplicate layer name {el['name']!r}")
                if el.get("kind", "rect") not in ("rect", "text", "keep"):
                    self.err(w, f"unknown kind {el.get('kind')!r}")
                for key in sorted(set(el) - SHOT_LAYER_KEYS):
                    self.err(w, f"unknown field {key!r}")
                names[el["name"]] = el.get("kind", "rect")
                self.box(w, el.get("box"))
            for j, b in enumerate(shot.get("mask", [])):
                self.box(f"shots.{sid}.mask[{j}]", b)
            layers[sid] = names
        timeline = []
        t = 0
        scenes = pl.get("scenes", [])
        if not scenes:
            self.err("plan", "no scenes")
        for i, sc in enumerate(scenes):
            w = f"scenes[{i}]({sc.get('name', '?')})"
            for key in sorted(set(sc) - SCENE_KEYS):
                self.err(w, f"unknown field {key!r}")
            dur = sc.get("dur")
            if not isinstance(dur, int) or dur <= 0:
                self.err(w, "dur must be a positive integer (frames)")
                dur = 1
            ov = sc.get("overlap", 0)
            if i and timeline and ov >= timeline[-1]["dur"]:
                self.err(w, f"overlap {ov} must be shorter than the previous scene ({timeline[-1]['dur']})")
            frm = 0 if i == 0 else t - ov
            t = frm + dur
            timeline.append({"name": sc.get("name", f"#{i}"), "from": frm, "to": t, "dur": dur})
            for ax, tr in (sc.get("camera") or {}).items():
                if ax not in ("x", "y", "z", "rx", "ry", "rz"):
                    self.err(f"{w}.camera", f"unknown axis {ax!r}")
                else:
                    self.track(f"{w}.camera.{ax}", tr, dur, allow_focus=ax in ("x", "y"))
            for j, e in enumerate(sc.get("elements", [])):
                ew = f"{w}.elements[{j}]({e.get('type')})"
                spec = ELEMENTS.get(e.get("type"))
                if not spec:
                    self.err(ew, f"unknown element type (use {sorted(ELEMENTS)})")
                    continue
                self.fields(ew, e, *spec, dur)
                if e["type"] in ("backdrop", "layer") and e.get("shot") not in layers:
                    self.err(ew, f"shot {e.get('shot')!r} is not in plan.shots")
                if e["type"] == "layer" and e.get("shot") in layers and e.get("name") not in layers[e["shot"]]:
                    self.err(ew, f"layer {e.get('name')!r} is not in shots.{e['shot']}.layers")
                if e["type"] == "image":
                    self.file(ew, e.get("src", ""), "public")
                for m, mk in enumerate(e.get("marks", [])):
                    mw = f"{ew}.marks[{m}]({mk.get('type')})"
                    mspec = MARKS.get(mk.get("type"))
                    if not mspec:
                        self.err(mw, f"unknown mark type (use {sorted(MARKS)})")
                        continue
                    self.fields(mw, mk, *mspec, dur)
            for j, o in enumerate(sc.get("overlays", [])):
                ow = f"{w}.overlays[{j}]({o.get('type')})"
                spec = OVERLAYS.get(o.get("type"))
                if not spec:
                    self.err(ow, f"unknown overlay type (use {sorted(OVERLAYS)})")
                    continue
                self.fields(ow, o, *spec, dur)
                if o["type"] == "caption" and not (0 <= o.get("start", 0) < o.get("end", 0) <= dur):
                    self.err(ow, f"caption needs 0 <= start < end <= dur ({dur})")
            en = sc.get("enter")
            if en:
                if i == 0:
                    self.err(w, "the first scene cannot have 'enter'")
                elif en.get("type") not in ENTERS:
                    self.err(w, f"enter.type must be one of {sorted(ENTERS)}")
                else:
                    self.fields(f"{w}.enter", en, set(), ENTERS[en["type"]], None)
        return timeline


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    c = Checker(Path(args[0]))
    tl = c.run()
    fps = c.plan.get("fps", 30)
    total = max((s["to"] for s in tl), default=0)
    if "--json" in sys.argv:
        print(json.dumps({"ok": not c.errors, "errors": c.errors, "fps": fps, "frames": total, "scenes": tl}, indent=1))
    else:
        for s in tl:
            print(f"{s['name']:<18} {s['from']:>5}-{s['to']:<5} {s['dur'] / fps:5.1f}s")
        print(f"{'total':<18} {total:>11} {total / fps:5.1f}s @ {fps} fps")
        for e in c.errors:
            print("ERROR", e)
        print("OK" if not c.errors else f"{len(c.errors)} problem(s)")
    return 1 if c.errors else 0


if __name__ == "__main__":
    sys.exit(main())
