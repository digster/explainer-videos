# Explainer videos

This repo turns a topic into a narrated, captioned explainer video. The standard is the best visual
explaining there is, wherever it comes from: 3Blue1Brown, Kurzgesagt, Veritasium, Primer, Steve Mould,
Branch Education, Vox, TED-Ed, CGP Grey, and older masters such as *Powers of Ten* and Hans Rosling. They
look nothing alike. What they share are the principles below, and those are what to aim for. A diagram
with a voice over it is a failure.

**When the user names a topic ("add a video on X", "explain Y", or just "Z"), run the whole
workflow below, from research to delivered video.** Do not stop for approval between steps.
Ask first only if the topic is so ambiguous that two readings would make different videos.
Otherwise pick the most interesting angle, say which one you picked, and go.

`videos/what-waves-carry/` is the reference for *how to use the toolkit*: a finished one-minute video
that touches every part of it. Read its `script.md` and `scenes.py` before your first video. Do not
imitate its look or structure; a different topic needs different ones.

## What great explainers share

1. **They make you love the question** before they answer it.
2. **They take on what you already believe.** Clear explanations alone leave wrong ideas in place and
   make people surer of them. Show the misconception, let it fail, then replace it.
3. **They show, then tell.** Picture, example or analogy first; the name, rule or equation after.
4. **They let the thing explain itself.** Run the mechanism, the simulation, the experiment, the story.
   What viewers see happen convinces them more than what they are told.
5. **They ask for a guess.** A viewer who has predicted something needs to know the answer.
6. **They link with "but" and "therefore"**, never "and then".
7. **They show how we know**: the evidence, the data, the wrong turns, and what is still open.
8. **They point.** At any moment it is obvious where to look, and why.
9. **They cut.** Whatever does not serve the one idea goes, however interesting.
10. **They let the topic choose the form**, and they have a voice: curious, warm, a little playful.

`docs/INFLUENCES.md` has the sources, and what to learn from whom. It is a starting set. Every topic has
its own great explainers, and finding them is part of the research.

## Before you start

```bash
./scripts/setup.sh        # system packages, Python, voice model; safe to re-run
```

Read `LEARNINGS.md` (mistakes already paid for) and the last two files in `memory/`.
`ARCHITECTURE.md` explains how the pipeline works inside.

## Workflow

| Step | Produces | Done when |
| --- | --- | --- |
| 1. Research | `research.md` | Every claim has a source; the one idea fits in a sentence |
| 2. Concept | `research.md`: approach, look, visual ideas | The topic chose the form, and one central image carries the video |
| 3. Script | `script.md` | It sounds like a person talking, and every beat says what moves |
| 4. Voice | `explainer voice`, `explainer listen` | No mispronounced words; cue times are known |
| 5. Scenes | `scenes.py`, `blender/`, `assets/` | Each contact sheet tells the story with the sound off |
| 6. Draft | `explainer build`, `review`, `check` | `check` is clean and you have looked at every sheet |
| 7. Final | `explainer build --final` | The final passes the same checks, and is sent to the user |

Start with `uv run explainer new <slug> --title "<Title>"`. The title is a question or a
promise ("What Does a Wave Actually Carry?"), not a label ("Waves").

### 1. Research

Search the web properly, even for topics you know well. Prefer primary sources, textbooks,
universities and review papers; use popular articles for stories and check their facts elsewhere.
Look for:

- **The one idea.** What would a viewer tell a friend tomorrow? Everything else is cut.
- **The misconception** most people hold. Showing it convincingly, then breaking it, is
  often the strongest hook.
- **The aha moment**: the single image after which the idea cannot be unseen.
- **A bridge from the familiar**, and the point where that analogy breaks.
- **Who explains this topic best**, in any medium: channels, books, lectures, museum exhibits, interactive
  pages. Find at least three that go beyond the names in this file. Note what makes each work, where
  it loses people, and what you will do that none of them does.
- **The true shape of the thing**: real formulas, proportions, directions, orders of magnitude.
  Animations are computed from these, not drawn to look about right.

Record each claim with its source in `research.md`, and every simplification with why it is fair.
If sources disagree, say so there and word the narration so that it stays true ("almost exactly
where it began"). Never state in the video something you could not source.

### 2. Concept

Read `docs/INFLUENCES.md`, then decide three things in this order. Write them in `research.md`.

**The approach.** Which way of explaining does this topic call for?

| Approach | Reach for it when the topic is |
| --- | --- |
| Build the intuition | Abstract structure: maths, algorithms, laws of nature |
| Run the simulation | Many simple parts with a surprising whole: evolution, markets, epidemics |
| Open it up | A machine, a building, a chip, a body |
| Do the experiment | A physical effect that intuition gets wrong |
| Follow one thing | A process or a system with many stages |
| Chase the mystery | A discovery, a dispute, an open question |
| Travel through scale | Bigger, smaller, older or faster than experience |
| Read the map | History, borders, trade, climate, war |
| Let the data move | Change over time, comparison, distribution |
| Take the work apart | Music, film, art, language, design |
| Tell a fable | Ethics, philosophy, psychology, anything people already have opinions on |
| Argue from the rules | Voting, law, money, power, games |

Or invent one. Say why it beats the runner-up. If it is the approach of the last two videos, make sure
the topic chose it and not habit.

**The central image.** Write down at least three different ways to *show* the core idea. Prefer the one
that works with the sound off, that moves because of the idea (the motion *is* the explanation, not
decoration on top of it), and that can grow from simple to complete without cutting away.

**The look.** Give the video its own world: a setting, a palette with fixed meanings, and something or
someone to follow. Choose from the whole range, for example:

- *Night glow*: luminous lines on deep color. Maths, space, waves.
- *Storybook*: rich flat places with characters. Biology, society, fables.
- *Paper and ink*: dark lines on warm paper, one accent. Ideas worked out by hand, history.
- *Blueprint*: section views, callouts, a drafting grid. Engineering.
- *Studio 3D*: real materials under soft light. Machines, molecules, planets.
- *Map room*: terrain, routes, borders. History, trade.
- *Toy world*: many small simple figures on a bright stage. Simulations.
- *Collage*: archive pictures, cut-outs, big type. Culture, history.

No two videos should look alike beyond type and polish.

### 3. Script

Write for the ear, then read it back as if speaking to one curious friend.

- **Hook in the first 10 seconds** with something concrete: a scene, a paradox, a wrong belief.
  No greetings, no "in this video", no title card before the hook.
- **Concrete before abstract, picture before word, question before answer.** Name a concept only
  after the viewer has seen it. An equation arrives as shorthand for something already understood,
  and each symbol is tied to its color on screen.
- **One new idea per beat.** A beat is 1 to 3 short sentences, about 4 to 9 seconds.
- **Let each beat create the next**: "but", "so", "and yet". If beats connect only with "also",
  the structure is a list; find the story.
- **Short words, active verbs, "you".** Vary sentence length. Leave silence after a big moment.
- **Never narrate what is plainly visible, and never show the narration as bullet points.**
- **End on the idea**, restated in a way that only makes sense now. No summary, no call to action.

Pick the story shape that fits the approach:

- **Belief, broken, rebuilt**: the naive view, where it fails, the real picture. The safest default.
- **Mystery**: a strange fact, clues in the order they were found, the answer that explains them all.
- **Reinvention**: the simplest version that could work, how it fails, the part that fixes it, repeat until
  the real thing stands there and every piece has a reason.
- **Journey**: one traveller, a chain of places, each one posing the problem that leads to the next.
- **Escalation**: one simple rule applied to ever bigger or stranger cases until it surprises.

All of them open with a hook, reach one clear aha, step back to why it matters, and stop. Length follows the idea: aim for 3 to 5 minutes (roughly
450 to 750 words) unless the user says otherwise. Shorter and complete beats longer and padded.

`script.md` is the single source for voice, captions and timing:

```markdown
## Pond                         a scene: a class of the same name in scenes.py
### drop                        a beat: spoken in one take
> A pebble falls. Ripples.      a visual note, never spoken; say what moves and where to look
Drop a {splash} pebble in a pond. {pause 0.5} It {ripple} ripples.
```

| Mark | Meaning |
| --- | --- |
| `{splash}` | A cue. Fires as the *next* word is spoken. Put one wherever a picture must land. |
| `{pause 0.5}` | Seconds of silence after the previous word. |
| `[Euler](/ˈɔɪlɚ/)` | Caption shows "Euler"; the voice uses the IPA. |
| `[E = mc²](E equals m c squared)` | Caption shows the left, the voice says the right. |

Write numbers and symbols the way the *caption* should show them, and use the last form when they
would be read out badly.

### 4. Voice

```bash
uv run explainer voice <slug>     # synthesizes what changed, prints the time of every cue
uv run explainer listen <slug>    # transcribes it and lists differences from the script
```

You cannot hear the result, so `listen` is your ear. Homophones and spelling variants are fine;
anything else is a mispronunciation to fix with IPA or a rewording. Do this *before* animating:
the voice sets the clock.

The default voice is `af_heart`, Kokoro's best-rated, at 0.9 speed: about 150 words per minute with
pauses, the pace at which new ideas can land. Set another in `video.toml` if the topic
calls for it; `uv run explainer audition "<line>" --voice af_heart --voice bf_emma --out <dir>`
makes samples to send to the user.

### 5. Scenes

Build one scene at a time and look at it before starting the next:

```bash
uv run explainer peek <slug> <Scene>   # draft-render one scene, make its contact sheet
```

Then **open the contact sheet with the Read tool and study it**. It shows a frame just after every
cue. For each frame ask: Where does my eye go first? Is that the thing being talked about? Would I
get the point without the words? Is anything cramped, tiny, static, off-balance or plain ugly?
Fix and repeat. Expect three or more rounds per scene; the first version is never good enough.

Rendering proves only that the code runs. Real bugs (dots that never moved, the wrong typeface)
have rendered without a single error and were caught only by looking.

### 6. Draft

```bash
uv run explainer build <slug>          # whole video at 540p, captions burned in
uv run explainer review <slug>         # contact sheets of the assembled video
uv run explainer check <slug>          # measures it; must print "no problems found"
```

Look at every sheet again, now with captions and in sequence: do scenes connect, does the look hold
together, does the story build? Go through the quality bar below. `check` reports late cues,
rushed narration, unreadable captions, text that is cut off, overlapping or hidden behind captions,
frozen pictures and wrong loudness. Fix the cause. If a warning is truly wrong, tell the user rather than
ignoring it silently. `check` cannot see everything: text over a busy or moving object, for example, is
only caught by looking.

### 7. Final and delivery

```bash
uv run explainer build <slug> --final
uv run explainer review <slug> --final
uv run explainer check <slug> --final
```

A final takes roughly 4 minutes per minute of video on 4 cores; run it in the background.

Finished videos go to `dist/v1/`, `dist/v2/`, … and are never overwritten:

- `<slug>-captioned.mp4`: 1080p60, captions burned in. Send this one to the user.
- `<slug>.mp4`: the same without burned-in text, with a caption track that can be switched on.
- `<slug>.srt`, `<slug>.vtt`: captions for uploading.

Send the captioned video to the user as a file. `build/` and `dist/` are not in git and this machine
may be temporary, so an unsent video is a lost video. Then commit the sources, and tell the user the
angle you took, the length, anything you simplified and anything `check` still reports.

If the user wants changes, edit the same folder and build again (a new `dist/v<N>`). If they want a
different take on the same topic, make a new folder, `<slug>-v2`. Never delete an earlier video.

## Visual language

These rules hold for every look.

**Motion**

- Something meaningful moves at all times, even if it is only water breathing. Never hold a frozen
  picture for more than about 3 seconds, except as a deliberate beat of silence.
- Transform, don't replace. When A becomes B, morph it or move the camera, so that the viewer keeps
  their bearings. Hard cuts are for changing the subject.
- Put the action *on* the word, using cues. Early spoils it, late confuses.
- One thing moves at a time when it matters. Dim or pause the rest.
- Ease everything except physical constant motion. Stagger groups with `LaggedStart`.
- Use the camera: push in on detail, pull back for the reveal.

**Composition**

- One focal point per moment, large. If the subject fills less than a third of the frame, zoom in.
- Fill the frame with a *place* (sky, ground, depth in layers), not shapes on an empty background.
- Text on screen is rare: a question, a name, a number, an equation. Six words at most, never what
  the captions already say. The exception is the closing line.
- Keep text and key action out of the bottom 1.3 units (captions) and 0.4 units from the edges.
- Label directly, next to the thing. No legends.

**Color and form**

- Give each color one meaning in the first scene and keep it to the end. Write it in the docstring of
  `scenes.py`. The strongest contrast belongs to what the viewer should follow.
- Commit to the look you chose. Line weight, corners, texture, light and motion should all belong to the
  same world.
- Give backgrounds some depth: a gradient, a pool of light, a grain. Never flat black or plain white.
- Characters earn their place by *doing* something in the explanation. When they do, give them a face.
- Highlight one important thing at a time (`glow` on dark looks; weight or color on light ones).
- Do not rely on red versus green alone.

**Truth**

- Compute animations from the real equation, and check directions, ratios and speeds against it.
- When something is not to scale, say so in the narration or in `research.md`.

## Choosing the medium

| Use | For |
| --- | --- |
| **Manim** (default) | Diagrams, maths, graphs, 2D illustration, characters, anything exact |
| **SVG in `assets/`** | Characters and props: draw them as layered paths, load with `SVGMobject` |
| **Blender** | Where light, material or depth carry the meaning: oceans, planets, molecules, machines |
| **`Narrated3DScene`** | Simple mathematical 3D: axes, surfaces, vectors |
| **Simulation** | Agents, particles, fluids, chance: compute with NumPy and a fixed seed, then draw the recorded states |
| **Maps** | [Natural Earth](https://www.naturalearthdata.com/) outlines (public domain), saved as GeoJSON in `assets/`, drawn as polygons |
| **Images, data** | Real photos or datasets when reality is the point. Only public-domain or openly licensed, credited in `research.md` |

Aim for one or two Blender shots in a longer video, at the moments that deserve awe. On a 4-core
CPU, one 720p frame takes 8 to 15 seconds, so: keep shots under 5 seconds, make motion periodic
and use `loop=True`, always check a still first, and render in the background while you write
other scenes.

## Toolkit

Everything shared lives in `src/explainer/`. Scene code looks like this:

```python
from manim import *
from explainer.scene import NarratedScene
from explainer.theme import SKY, SUN, backdrop, glow, label, math


class Pond(NarratedScene):  # same name as "## Pond" in script.md
    def construct(self):
        self.add(backdrop("#1A1B4B", "#E8768A", light="#FFE0A8", light_at=(0.7, 0.5)))
        with self.beat("drop") as beat:  # the voice starts here
            self.play(pebble.animate.shift(DOWN * 4), run_time=beat.until("splash"))
            self.sfx("drop")  # the pebble lands on the word
            beat.wait_until("ripple", lead=0.1)  # hold; updaters keep running
            self.play(Create(ripple), run_time=beat.remaining())
        # leaving the block waits for the narration, plus `tail` seconds (default 0.35)
```

- `beat.until(cue, lead=0)` is a `run_time` that ends on the cue. `beat.wait_until(cue, lead=0)`
  waits for it. `beat.remaining(spare=0)` lasts to the end of the narration.
- `self.sfx(name, gain=0, delay=0)`: `pop`, `tick`, `chime`, `whoosh`, `thud`, `drop`. Use them on
  physical events, sparingly; `chime` is for the aha, once or twice per video.
- `backdrop(top, …, bottom, light=…)` paints any background. The theme's colors suit dark looks; for light
  ones pass your own, and `INK` or another dark color to `label` and `math`, whose default is near white.
- `label(text, size, color, weight)` for all text and `math("e^(i pi) + 1 = 0")` for equations. The
  syntax is [Typst](https://typst.app/docs/reference/math/), not LaTeX. Mark a part with
  `{{ part : name }}` to reach it with `.select("name")`. Never use Manim's `Text` or `MathTex`
  directly: the first wraps differently in draft and final, the second needs LaTeX.
- `self.shot("name", loop=True)` returns Blender footage as a Manim object.
- `self.project.root / "assets" / "duck.svg"` finds the video's own files.

For motion that never stops, give the scene a clock and compute positions from it (see `WavesScene`
in the reference video). It is simpler and more truthful than chaining animations.

**Blender shots** are `blender/<shot>.py`: build the scene with `kit`, then pass a function of time to
`kit.render`. Blender needs no installation. See `src/explainer/blender/kit.py` for all helpers.

```bash
uv run explainer blender <slug> <shot> --still 12   # one frame, to check the look
uv run explainer blender <slug> <shot>              # all frames; resumes if interrupted
```

If a video needs a helper that others will want too, move it into `src/explainer/` with a test. Keep
one-off code in the video.

## Quality bar

Before `--final`, answer each of these honestly. One "no" means another round.

- [ ] Would someone who does not care about the topic keep watching after 10 seconds?
- [ ] Is there a moment where the idea clicks *visually*?
- [ ] Did the topic choose the approach and the look, or did habit? Is it clearly different from the last
      two videos, and a copy of nobody?
- [ ] Is the viewer invited to guess, at least once?
- [ ] Do the contact sheets tell the story without words?
- [ ] Is every claim in the script sourced in `research.md`?
- [ ] Does every picture land on its word?
- [ ] Does each color mean one thing throughout?
- [ ] Is every frame good enough to be the thumbnail, or at least not embarrassing?
- [ ] Is there nothing left that could be cut?
- [ ] `listen` shows no mispronunciations and `check` prints "no problems found"?

## Adding a hosted voice later

Implement `Provider` from `src/explainer/voice/__init__.py` (audio plus a start and end time per
word), add it to `_PROVIDERS`, document its key in `.env.example`, and select it with
`EXPLAINER_VOICE_PROVIDER`. Word times are mandatory: cues and captions hang off them. If the API
returns none, align the audio in the adapter. Nothing else changes; every video re-times itself.

## Working in this repo

- `uv` for everything Python. `uv run ruff check . && uv run ruff format .` before committing.
- `uv run pytest -m "not slow"` takes seconds. Run `uv run pytest` after touching `src/`.
- One commit per logical step: toolkit changes apart from videos. Sources only, never `build/` or
  `dist/`. Do not list Claude as author or co-author.
- A video must be rebuildable from git alone. Commit everything it uses that is not generated by the
  pipeline: downloaded images, datasets and music go in the video's `assets/`, with their source and
  license in `research.md`.
- Treat the examples in a request as samples of a kind, not as the full list. "Etc." asks you to extend it
  with your own research and judgment.
- When a video or a search turns up an explainer who teaches something new, add it to
  `docs/INFLUENCES.md`.
- With every change: append the prompt to `PROMPT.md`, a summary to `memory/YYYY-MM-DD.md`, new
  pitfalls to `LEARNINGS.md`, and add the video to the table in `README.md`.
