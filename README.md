# Explainer videos

Narrated, captioned explainer videos that make a topic click visually. Give
[Claude Code](https://claude.com/claude-code) a topic, and it researches, writes, voices, animates
and checks the video, following the instructions in [CLAUDE.md](CLAUDE.md).

> Add a video on how noise-cancelling headphones work

| Video | Length | Idea |
| --- | --- | --- |
| [What Does a Wave Actually Carry?](videos/what-waves-carry/) | 1 min | A wave is movement, passed along; the water stays home |

Finished videos are not stored in git (they are large and can be rebuilt):

```bash
./scripts/setup.sh
uv run explainer blender what-waves-carry swell   # only for videos with 3D shots
uv run explainer build what-waves-carry --final   # writes videos/what-waves-carry/dist/v1/
```

## What it is made of

- **Animation**: [Manim](https://www.manim.community/), with equations set by
  [Typst](https://typst.app/) (no LaTeX needed)
- **3D**: [Blender](https://www.blender.org/), fetched automatically and rendered on the CPU
- **Voice**: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), a natural open model that runs
  locally; no API key, no cost. A hosted voice can be plugged in later
- **Captions**: built from the exact time of every spoken word, following Netflix's English style
  guide. Burned in, as a switchable track, and as `.srt` and `.vtt`
- **Music and effects**: synthesized, so there is nothing to license

Each topic gets its own approach and look, chosen from principles shared by many of the best visual
explainers. [docs/INFLUENCES.md](docs/INFLUENCES.md) lists them, with sources.

The voice comes first and sets the clock: animations are timed to words in the script, so changing a
sentence re-times the video. [ARCHITECTURE.md](ARCHITECTURE.md) explains how.

## Setup

You need [uv](https://docs.astral.sh/uv/) on Linux or macOS. `./scripts/setup.sh` installs the rest: about
1 GB of packages and a 330 MB voice model.

## Commands

| Command | Does |
| --- | --- |
| `explainer new <slug> --title "…"` | Start a video from the template |
| `explainer voice <slug>` | Synthesize the narration and print cue times |
| `explainer listen <slug>` | Transcribe the narration and compare it to the script |
| `explainer peek <slug> <Scene>` | Draft one scene and make its contact sheet |
| `explainer blender <slug> <shot> [--still N] [--draft]` | Render a 3D shot |
| `explainer build <slug> [--scene S] [--final]` | Render and assemble the video |
| `explainer review <slug> [--final]` | Contact sheets of the whole video |
| `explainer check <slug> [--final]` | Measure sync, captions, layout, motion and loudness |
| `explainer audition "…" --voice V --out DIR` | Compare voices |

Run them with `uv run`. Optional settings are listed in [.env.example](.env.example).

## Development

```bash
uv run pytest -m "not slow"   # seconds
uv run pytest                 # also renders a tiny video and loads the voice model
uv run ruff check . && uv run ruff format .
```

## License

[MIT](LICENSE). The Nunito typeface is under the [SIL Open Font License](assets/fonts/OFL.txt).
