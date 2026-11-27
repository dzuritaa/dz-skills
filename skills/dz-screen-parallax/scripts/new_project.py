"""Create a screen-parallax video project from the skill template.

Usage: python3 -I new_project.py <dest_dir> [--demo] [--node-modules PATH] [--no-install]

- Copies the Remotion template and the skill's tools into <dest_dir> (refuses a non-empty dir).
- Links node_modules to a shared runtime so each project does not install Remotion again:
  --node-modules PATH, else $DZ_SCREEN_PARALLAX_RUNTIME/node_modules, else
  ~/.cache/dz-screen-parallax/node_modules, which is installed on first use (needs npm and
  network once; --no-install skips that and leaves node_modules missing).
- --demo also draws a synthetic screenshot and copies a two-scene example plan, so
  `npm run layers && npm run draft` works right away.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TOOLS = ["make_layers.py", "make_fog.py", "check_plan.py", "preview_boxes.py", "contact.py"]
RUNTIME_PKG = {
    "name": "dz-screen-parallax-runtime",
    "private": True,
    "description": "Shared Remotion runtime for dz-screen-parallax projects (node_modules is symlinked into each project).",
    "dependencies": {"@remotion/cli": "4.0.487", "remotion": "4.0.487", "react": "19.2.3", "react-dom": "19.2.3"},
    "devDependencies": {"@types/react": "19.2.7", "typescript": "5.9.3"},
}
EMPTY_PLAN = {
    "title": "",
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "background": "#000000",
    "fonts": [],
    "look": {"grain": 0.08, "vignette": 0.7, "caption": {"font": "serif", "color": "#ffffff", "size": 88}},
    "shots": {},
    "scenes": [],
}


def runtime(explicit: str | None, install: bool) -> Path | None:
    if explicit:
        return Path(explicit).expanduser().resolve()
    root = Path(os.environ.get("DZ_SCREEN_PARALLAX_RUNTIME", Path.home() / ".cache" / "dz-screen-parallax")).expanduser()
    nm = root / "node_modules"
    if (nm / "remotion").is_dir() and (nm / "@remotion" / "cli").is_dir():
        return nm
    if not install:
        return None
    root.mkdir(parents=True, exist_ok=True)
    (root / "package.json").write_text(json.dumps(RUNTIME_PKG, indent=2) + "\n", encoding="utf-8")
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found: install Node 18+ or pass --node-modules")
    print(f"installing the shared Remotion runtime in {root} (one time)...")
    subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=root, check=True)
    return nm


def link(target: Path, link_path: Path) -> None:
    try:
        link_path.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        # Windows without symlink rights: a directory junction works the same for Node
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link_path), str(target)], check=True, capture_output=True)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = sys.argv[1:]
    nm_arg = None
    if "--node-modules" in flags:
        nm_arg = flags[flags.index("--node-modules") + 1]
        args.remove(nm_arg)
    if len(args) != 1:
        print(__doc__)
        return 2
    dest = Path(args[0]).resolve()
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty; pick a new folder")
    shutil.copytree(SKILL / "template", dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("plan.demo.json"))
    for d in ("shots", "public/fonts", "public/layers", "tools", "out"):
        (dest / d).mkdir(parents=True, exist_ok=True)
    for t in TOOLS:
        shutil.copy2(SKILL / "scripts" / t, dest / "tools" / t)
    (dest / "public" / "layers" / "layers.json").write_text(json.dumps({"scale": {}, "layers": {}, "bg": {}}), encoding="utf-8")
    if "--demo" in flags:
        shutil.copy2(SKILL / "template" / "plan.demo.json", dest / "plan.json")
        subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "demo_shot.py"), str(dest / "shots" / "demo.png")], check=True)
    else:
        (dest / "plan.json").write_text(json.dumps(EMPTY_PLAN, indent=2) + "\n", encoding="utf-8")
    nm = runtime(nm_arg, "--no-install" not in flags)
    if nm:
        link(nm, dest / "node_modules")
        print(f"node_modules -> {nm}")
    else:
        print("node_modules not linked (--no-install); pass --node-modules or run npm install")
    print(f"project ready: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
