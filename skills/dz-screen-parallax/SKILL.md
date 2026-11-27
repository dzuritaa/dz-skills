---
name: dz-screen-parallax
description: "Turn screenshots of a game, website or app into a 2.5D parallax video: capture clean screens, lift panels and titles into depth layers, add fog, dust, light and glow, move a camera through them and render with Remotion from a JSON scene plan. Use for trailers, teasers, devlog or documentary shots and feature explainers built from screens, when the user says parallax, 2.5D, animate these screenshots or make a video from captures. Not for editing recorded gameplay or footage, live UI recordings, or branded reels and podcasts that already have their own video kit."
---

# Screen parallax video

Flat screenshots become depth layers inside a CSS perspective stage, and a camera moves
through them. One `plan.json` per video drives both the layer cutting and the timeline, so the
video is data you can review, diff and hand off. Resolve `SKILL_DIR` to this file's directory.

The references cover the details:
- [plan-format.md](references/plan-format.md): every field.
- [capture.md](references/capture.md): getting clean shots from games, the web and apps.
- [directing.md](references/directing.md): camera grammar, depth, pacing, looks per identity and the frame review checklist.

## 0. Brief

Settle these, asking only what the request and the project do not answer:

- **Purpose and destination:** trailer, teaser, devlog shot, feature explainer; store page, social, presentation.
- **Length:** default 20–40 s at 1920×1080, 30 fps.
- **Screens and states to show,** and the message of each scene.
- **Identity:** fonts, palette and words (taglines, UI lines). Take them from the project (README, brand skill, game resources). Do not invent copy.
- **Audio:** files the user supplies or has the rights to. Without them the video is silent and you say so.
- **Output folder:** default `<product>/videos/<slug>/`, or `prototypes/` for tests. It is a working folder, not committed unless the user asks.

Load the project's brand or video skill if one exists, so the look
comes from there.

## 1. Project

```sh
python3 -I SKILL_DIR/scripts/new_project.py <dest>           # empty plan
python3 -I SKILL_DIR/scripts/new_project.py <dest> --demo    # synthetic shot + 2-scene example
```

This copies the Remotion template and the tools into `<dest>`. It also links `node_modules` to
a shared runtime in `~/.cache/dz-screen-parallax`, pinned to Remotion 4.0.487 and installed
once. Copy the fonts into `public/fonts/` and the audio into `public/audio/`.

## 2. Capture

Follow [capture.md](references/capture.md):

- Capture at 2× (3840×2160 for a 1080p plan), in clean states, one state per shot, into `shots/`.
- Prefer the game's own screenshot harness. For the web, use `scripts/capture_web.mjs`, which also writes element boxes.
- Never capture work, client or personal data.

## 3. Layers

1. Write `shots` in `plan.json`. List the panels, cards, dialogs and bars to lift (`rect`), the
   titles over plain backgrounds (`text`) and the watermarks (`mask`). Use exported or DOM
   boxes when they exist.
2. Run `python3 -I tools/preview_boxes.py .` and **look at every `out/boxes/*.jpg`**. Fix the
   boxes until each one hugs its element.
3. Run `npm run layers`. Open each `public/layers/*_bg.png` that had text lifted, to catch
   ghost glyphs.

## 4. Scenes

Write `scenes` following [directing.md](references/directing.md):

- One idea and one main camera move per scene.
- UI layers at z 60–230, the backdrop at −300 to −500.
- Effects that fit the identity.
- Captions taken from the product.

Run `npm run check` after every edit. It validates the plan and prints the timeline. Do not
render while it reports problems.

## 5. Draft, review, final

1. Run `npm run draft`, which renders at half scale (a 30 s video takes about 1–2 min).
2. Run `python3 -I tools/contact.py . out/draft.mp4` and **look at `out/contact.jpg`**.
3. Render full-resolution stills at the risky frames: push-ins, overlaps and pull-backs. Use
   `npx remotion still Video out/f<N>.jpg --frame=<N>`, then go through the checklist in
   directing.md.
4. Iterate on `plan.json`. Change `src/` only for what the format cannot express (see
   plan-format.md, "Beyond the format").
5. Run `npm run render` for `out/video.mp4` (CRF 18). A 30 s video takes about 4 min here.
   Then run the contact sheet on the final render as well.

## Report

Lead with the video path and its length, resolution and audio status. Then cover:

- **Scenes:** one line each.
- **What you looked at:** say which frames you viewed. Motion, timing and audio sync still need a human viewing, so say that.
- **Known weak spots:** for example a soft push-in, a smeared inpaint, or placeholder copy.
- **Changes outside the video folder,** such as a screenshot harness or a box export added to a
  game repo. Make those only with the user's approval, and never commit them silently.

## Rules

- `plan.json` is the source of truth. Do not hand-edit the generated `public/layers/`.
- Keep shots and renders out of git unless asked. `.gitignore` already excludes `out/` and `public/layers/`.
- Use only fonts, music and art whose license allows the video's use. Record the sources in the project README when they are not the product's own.
