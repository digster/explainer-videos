"""Parse a video's `script.md` into beats of narration.

The script is the single source of truth for a video: the voiceover, the captions
and the animation cues are all derived from it. Format::

    ## Pond                      <- a Manim scene class in scenes.py
    ### drop                     <- a beat: 1-3 sentences spoken in one breath
    > Visual note. Never spoken, never captioned.
    Drop a {splash} pebble in a pond. {pause 0.6} It ripples.

Inline marks:

- `{name}`       a cue; it fires when the *next* word starts being spoken
- `{pause 0.6}`  seconds of silence added after the previous word
- `[Euler](/ˈɔɪlɚ/)`          caption shows "Euler", voice uses the IPA
- `[E = mc²](E equals m c squared)`  caption shows the left, voice says the right
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

_MARK = re.compile(r"\{([^{}]*)\}")
_PAUSE = re.compile(r"pause\s+(\d*\.?\d+)$")
_NAME = re.compile(r"[a-z][a-z0-9_-]*$")
# A link may contain spaces, so it has to be matched before plain words. The \S*
# on either side keeps quotes and commas attached: “[Euler](/…/),”
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_TOKEN = re.compile(r"\S*\[[^\]]+\]\([^)]+\)\S*|\S+")


class ScriptError(ValueError):
    """The script cannot be narrated as written."""


@dataclass(frozen=True)
class Word:
    """One caption word and how it should be spoken."""

    display: str
    spoken: str
    ipa: str | None = None


@dataclass
class Beat:
    """The unit of narration: synthesized as one take, animated as one idea."""

    id: str
    scene: str
    words: list[Word]
    # Cue name -> index of the word it fires on. An index equal to len(words)
    # means "when the narration ends".
    cues: dict[str, int] = field(default_factory=dict)
    # Index of the word a silence follows -> seconds.
    pauses: dict[int, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        """The narration as a reader sees it."""
        return " ".join(word.display for word in self.words)


def _parse_word(token: str) -> Word:
    link = _LINK.search(token)
    if not link:
        return Word(display=token, spoken=token)
    before, after = token[: link.start()], token[link.end() :]
    shown, said = link.groups()
    display = f"{before}{shown}{after}"
    if said.startswith("/") and said.endswith("/"):
        return Word(display=display, spoken=display, ipa=said.strip("/"))
    return Word(display=display, spoken=f"{before}{said}{after}")


def parse_beat(beat_id: str, scene: str, text: str, notes: list[str] | None = None) -> Beat:
    """Turn one beat's marked-up narration into words, cues and pauses."""
    words: list[Word] = []
    cues: dict[str, int] = {}
    pauses: dict[int, float] = {}

    position = 0
    pieces: list[tuple[str, str]] = []
    for mark in _MARK.finditer(text):
        if text[: mark.start()][-1:].strip() and text[mark.end() :][:1].strip():
            raise ScriptError(f"{beat_id}: {mark.group()} splits a word; put it before the word")
        pieces += [("text", text[position : mark.start()]), ("mark", mark.group(1).strip())]
        position = mark.end()
    pieces.append(("text", text[position:]))

    for kind, piece in pieces:
        if kind == "text":
            words += [_parse_word(token) for token in _TOKEN.findall(piece)]
        elif pause := _PAUSE.match(piece):
            if not words:
                raise ScriptError(f"{beat_id}: a pause needs a word before it")
            pauses[len(words) - 1] = float(pause.group(1))
        elif _NAME.match(piece):
            if piece in cues:
                raise ScriptError(f"{beat_id}: cue {{{piece}}} is used twice")
            cues[piece] = len(words)
        else:
            raise ScriptError(f"{beat_id}: cannot read the mark {{{piece}}}")

    if not words:
        raise ScriptError(f"{beat_id}: the beat has no narration")
    return Beat(beat_id, scene, words, cues, pauses, notes or [])


def parse_script(source: str) -> list[Beat]:
    """Parse a whole script, in order. Text above the first `##` is ignored."""
    beats: list[Beat] = []
    seen: set[str] = set()
    scene = beat_id = None
    text: list[str] = []
    notes: list[str] = []

    def flush() -> None:
        nonlocal text, notes
        if beat_id is not None:
            beats.append(parse_beat(beat_id, scene, " ".join(text), notes))
        text, notes = [], []

    # Comments are for the author, whichever lines they span.
    for line in re.sub(r"<!--.*?-->", "", source, flags=re.S).splitlines():
        line = line.strip()
        if line.startswith("### "):
            flush()
            beat_id = line[4:].strip()
            if scene is None:
                raise ScriptError(f"beat '{beat_id}' appears before any '## Scene'")
            if not _NAME.match(beat_id):
                raise ScriptError(f"beat id '{beat_id}' must be lower-case-with-dashes")
            if beat_id in seen:
                raise ScriptError(f"beat id '{beat_id}' is used twice")
            seen.add(beat_id)
        elif line.startswith("## "):
            flush()
            beat_id, scene = None, line[3:].strip()
            if not scene.isidentifier():
                raise ScriptError(f"scene '{scene}' must be a valid Python class name")
        elif line.startswith(">"):
            notes.append(line.lstrip("> "))
        elif line and scene is not None:
            if beat_id is None:
                raise ScriptError(f"narration outside a '### beat' in {scene}: {line[:40]!r}")
            text.append(line)
    flush()

    if not beats:
        raise ScriptError("the script has no beats")
    return beats


def load_script(path: Path) -> list[Beat]:
    return parse_script(path.read_text(encoding="utf-8"))
