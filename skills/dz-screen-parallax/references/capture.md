# Capturing screens

Capture quality sets the ceiling of the video. The rules for every source:

- **2× resolution.** Capture at 3840×2160 for a 1920×1080 plan, so push-ins stay sharp. Plan
  boxes stay in 1920 space, and `make_layers.py` scales them.
- **Same aspect ratio as the plan.** Crop or pad anything else before cutting.
- **A clean state.** No cursor, no tooltips half-open, no debug overlays. List any watermark,
  such as Unity's "Development Build", under the shot's `mask`.
- **One state per shot.** For "the panel opens", capture before and after as two shots and
  cross the cut. Do not animate the inside of a screenshot.
- **Only content the owner may publish.** Never capture screens with work data, client data,
  credentials or private messages, even for a draft. Mask anything personal that slips in.

## Games

Prefer the project's own screenshot harness over manual captures, because it gives
reproducible states.

- **Existing harness.** Look for scripts such as `shots.sh` or `screenshot`, or a `--shot`
  flag. For example, one Unity project uses
  `WIDTH=3840 HEIGHT=2160 unity/shots.sh <scenario>`, which builds the dev player and writes
  one PNG per scenario. Use `SKIP_BUILD=1` to reuse the build.
- **Unity, no harness.** In a dev-only script:
  - Call `ScreenCapture.CaptureScreenshot(path, superSize)` after the frame renders, or read a `RenderTexture`.
  - Start the player with `-screen-width/-screen-height`.
  - A player needs a graphics context. On a Linux machine without a display, try `xvfb-run`.
- **Godot.** Use `get_viewport().get_texture().get_image().save_png(path)` after `await RenderingServer.frame_post_draw`.
- **Export the UI boxes** from the engine instead of picking them by eye:
  - **Unity UI Toolkit:** `VisualElement.worldBound`, in panel pixels; scale it by the screen/panel ratio. A layout checker that already walks `worldBound`, like a `LayoutCheck.cs`, can write a JSON file next to the PNG.
  - **Unity uGUI:** `RectTransform.GetWorldCorners` together with `RectTransformUtility.WorldToScreenPoint`. Remember that screen y is measured from the bottom.
  - **Godot:** `Control.get_global_rect()`.

  Convert the result to `[x0, y0, x1, y1]` in plan pixels, top-left origin. Adding the export
  is a change to the game repo, so ask before committing it.

## Websites and web apps

Run `scripts/capture_web.mjs <spec.json> <project>`. The spec lists URL, waits, clicks,
elements to hide and CSS selectors. It writes `shots/<id>.png` at `scale`× and
`shots/<id>.boxes.json` with each selector's box in plan pixels, ready to paste as `box`.

- Use a local or preview server. Log in only with test accounts.
- Hide cookie banners, chat widgets and live counters with `hide`.
- For a long page, take several shots with `scrollY` rather than one tall image.

## Desktop apps and supplied images

- Use the OS screenshot tool at native HiDPI, or the user's images.
- Crop to the plan's aspect ratio with Pillow; do not stretch.
- Pick boxes by eye, then confirm them with `preview_boxes.py`. For hard edges, sample pixel
  colours with Pillow to find the exact border.
