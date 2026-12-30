# Learnings

Pitfalls that cost time once. Add to this file whenever something surprising turns up.

## Requests

- **"X, Y, etc." means "things like X and Y".** The first version of `CLAUDE.md` took the two channels named
  as examples for the whole standard and fixed one look for every video. Work out what the examples
  have in common, research more of the same kind, and write down the principle.

## Manim

- **An updater only runs if the mobject that carries it is in the scene.** Playing `FadeIn` on the
  children of a group adds the children, not the group, so the group's updater never fires and
  nothing moves. No error is raised. `self.add(group)` after the entrance.
- **`Text` wraps at the output width in pixels**, so a line can break in the draft and not in the
  final. `theme.label` lifts the limit; use it for all text and break lines with `\n`.
- **Cached animations distort the clock** (see ARCHITECTURE.md). Keep `--disable_caching`.
- **A font that is not found falls back silently.** The family name has to match what is inside the
  file: `fc-scan --format '%{family}' file.ttf`. Fontsource's Nunito calls itself "Nunito
  ExtraLight" in every weight; ours are cut from Google's variable font with corrected names.
- The fonts in `assets/fonts` are static on purpose: the same files serve Pango (scenes), libass
  (captions) and Pillow (contact sheets), which do not all handle variable fonts alike.

- **Images are slow.** Manim warps each one in full on every frame, which was 80% of a 1080p render.
  `FastCamera` avoids that for upright images; a *rotated* image still takes the slow path.

## Voice

- **Do not install `misaki[en]`.** The extra brings in torch (6 GB with CUDA), and its transformer
  dependency crashes with torch 2.16. The small spaCy model is enough.
- **`requires-python` must be exactly 3.12.** On 3.13, uv quietly resolves to ancient versions of the
  speech packages instead of failing.
- **The timestamped Kokoro export returns raw float durations** in an output named `durations`;
  kokoro-onnx looks for `duration`. Each has to be rounded to whole frames (minimum one).
- **Kokoro rushes past about 400 phonemes** and sounds odd below 20. One to three sentences per beat.
- **faster-whisper's file loader breaks with current PyAV.** Pass it 16 kHz samples instead of a path.

## Blender

- **Strong emission clips to white** with the Standard view transform (`glow=5` did). For a glowing
  line that keeps its color use `glow=1.0`.
- **To keep a marker in front of everything**, scale it toward the camera: it stays at the same place
  in the picture (see the ring in `videos/what-waves-carry/blender/swell.py`).
- **Blender uses every core.** With Manim rendering alongside, a frame took 17 s instead of 8 s.

## Reviewing

- **Look at the frames.** Static dots, a wrong typeface and a wave that had already left the frame
  when it was named all rendered without errors or warnings.

## Shell

- **`command | grep -q` under `set -o pipefail` fails at random**: grep exits on the first match and the
  command dies of a closed pipe. Capture the output first.
- **Test setup on a fresh clone.** That is what found the bug above; the working copy never showed it.
