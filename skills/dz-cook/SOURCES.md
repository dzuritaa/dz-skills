# Source and adaptation record

Created 2026-11-19 for long reference-matching runs on Dzurita web projects.

## Upstream

- [Leonxlnx/cook](https://github.com/Leonxlnx/cook), MIT, Copyright (c) 2026 Leon Lin.
- Reviewed revision: `b23cac6fd9439dfddcab61b14808e7bf72549b46` (2026-10-31).
- File hashes and what each one informed: `reviews/cook-2026-11-19/source-map.json` (private source repository)
  in the repository. The full MIT notice is in [licenses/cook-MIT.txt](licenses/cook-MIT.txt).

## What was adapted

Rewritten, not copied: the loop structure (intake once, then build, capture, compare,
critique, fix), state files that survive context resets, references as the floor,
a bar per dimension, fresh-context critics with a median and a calibration offset from
the user's estimate, measured versus eyeballed numbers, the progress note, pacing, the
approval gate and the slop ban list (now a baseline that the project's identity overrides).

Written for this skill: the web scope and rubric, the blocking preflight (git, `ref/`,
dedicated branch, tools), the identity states, the unattended rules (Needs owner, no
permission prompts, no invented content), live-browser gates in `web_check.mjs`, and
`compare.py` in Python with Pillow. No upstream code is included.

## Not adopted

3D, film and launch-video rules; zero-external-assets; sound sourcing (music is
supplied by the owner); the video-for-X spec; public repo and post drafting; the 8-hour
floor as a default (a floor is opt-in); spending about 99% of every usage window; the
"never copy" list for third-party clip names (replaced by "never publish third-party
references"); the ffmpeg side-by-side script.
