# Architecture

## The idea: the voice is the clock

Most pipelines animate first and fit a voiceover on top. Here the narration is synthesized first,
the time of every word is known, and animations are written against named cues in the text. Change a
sentence or the voice and the video re-times itself.

```
script.md ──► voice ──► narration.json ──► Manim scenes ──► clip + events.json ─┐
 (words,      (audio,    (word times,       (play until       (when each beat   │
  cues)        cached)    cue times)         a cue)            and sfx started) │
                                                 ▲                              ▼
                              blender/*.py ──► frames          timeline ──► audio mix
                                                                  │             │
                                                                  ├─► captions  │
                                                                  ▼             ▼
                                                                 ffmpeg ──► dist/v<N>/
```

The scenes decide when each beat *starts* (they may linger), so the final position of the voice is
only known after rendering. That is why scenes write an events file and audio is mixed last.
Captions come from the same word times and cannot drift from the voice.

## Modules (`src/explainer/`)

| Module | Responsibility |
| --- | --- |
| `script.py` | Parses `script.md` into beats: words, cues, pauses |
| `voice/` | `Provider` protocol, caching, pauses, manifest. `kokoro.py` is the local voice |
| `scene.py` | `NarratedScene`: `beat()`, cue timing, `sfx()`, Blender footage |
| `camera.py` | Draws upright images without Manim's slow perspective warp |
| `theme.py` | Colors, type, backgrounds, glow, the caption zone |
| `layout.py` | Finds text that is cut off, overlapping, tiny or behind the captions |
| `blender/` | Runs shots in an isolated Python; `kit.py` is the helper library inside Blender |
| `audio.py` | Synthesized music and effects, ducking, the mix |
| `captions.py` | Splits words into readable captions; SRT, VTT, ASS |
| `assemble.py` | Parallel rendering, the timeline, mastering, the final encode |
| `review.py` | Contact sheets, measurements, transcription check |
| `project.py`, `cli.py` | Paths and settings per video; the `explainer` command |

## A video (`videos/<slug>/`)

Sources in git: `video.toml`, `research.md`, `script.md`, `scenes.py`, `blender/`, `assets/`.
Generated and ignored: `build/` (voice, renders, frames, sheets) and `dist/v<N>/` (deliverables, never
overwritten).

## Decisions

- **Kokoro via ONNX, without torch.** Natural for its size, Apache-2.0, faster than real time on a
  CPU, and one export reports phoneme durations, which gives exact word times without a separate
  aligner. The `kokoro` package needs torch and breaks with current versions.
- **Typst instead of LaTeX.** Manim supports it natively. It is a small wheel instead of a
  multi-gigabyte TeX installation, and still sets maths in Computer Modern.
- **Blender in its own environment.** `bpy` needs Python 3.13, the phonemizer at most 3.12. `uv run
  --no-project --with bpy` gives each its own without anyone installing Blender.
- **Cycles, not EEVEE.** EEVEE needs a graphics context. Without a GPU it fell back to software and took
  5 s for a 720p frame of a single torus, against 8 s for Cycles at much better light and with no extra
  system libraries.
- **Manim's cache is off.** For cached animations Manim advances its clock by the requested duration
  rather than the frames actually in the file, and the voice slides out of sync. Scenes render in
  parallel instead.
- **Music and effects are synthesized.** Nothing to license, and every build is reproducible.
- **Two encodes per video, one lossy step.** Scenes are kept nearly lossless; dark gradients band
  badly if they are compressed twice.

## Workflows

- Tests: `uv run pytest -m "not slow"` (seconds) or `uv run pytest` (also renders a tiny video and
  loads the voice model).
- Debug a scene: `uv run explainer peek <slug> <Scene>`, then look at `build/review/<Scene>-01.png`.
- Timing problems: `uv run explainer voice <slug>` prints cue times; `build/render/<quality>/<Scene>.json`
  holds what the scene actually did, including warnings.
