"""Build readable captions from word timings.

Follows the Netflix English Timed Text guide: at most two lines of 42
characters, at most 20 characters per second, between 5/6 s and 7 s on screen,
line breaks at natural pauses with a bottom-heavy shape.
https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

MAX_LINE = 42
MAX_CPS = 20.0
MIN_SECONDS = 5 / 6
MAX_SECONDS = 7.0
# Two frames at 24 fps: enough of a blink to notice that the text changed.
GAP = 2 / 24
# How long a caption may linger after the last word when nothing follows.
LINGER = 0.6

_SENTENCE_END = (".", "?", "!", "…")
_CLAUSE_END = (",", ";", ":", "—", "–")
# Words that belong to what follows; ending a line on one reads badly.
_CLINGY = frozenset(
    "a an the of to in on at by for from with and or but so if as that which who "
    "is are was were be its it's his her their our your my this these those "
    "not no very just than into onto over under between i you he she we they".split()
)


@dataclass(frozen=True)
class TimedWord:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Caption:
    start: float
    end: float
    lines: tuple[str, ...]

    @property
    def text(self) -> str:
        return " ".join(self.lines)

    @property
    def cps(self) -> float:
        return len(self.text) / max(self.end - self.start, 1e-6)


def _bare(word: str) -> str:
    return word.strip("“”\"'‘’(),.;:!?…").lower()


def _break_cost(word: str) -> float:
    """How awkward it is to break right after this word (lower is better)."""
    tail = word.rstrip("”\"'’)")
    if tail.endswith(_SENTENCE_END):
        return 0.0
    if tail.endswith(_CLAUSE_END):
        return 1.5
    return 9.0 if _bare(word) in _CLINGY else 5.0


def split_lines(words: list[str]) -> tuple[str, ...] | None:
    """One line if it fits, otherwise the best two. None if it cannot fit."""
    whole = " ".join(words)
    if len(whole) <= MAX_LINE:
        return (whole,)
    best, best_cost = None, float("inf")
    for i in range(1, len(words)):
        top, bottom = " ".join(words[:i]), " ".join(words[i:])
        if max(len(top), len(bottom)) > MAX_LINE:
            continue
        lopsided = abs(len(bottom) - len(top)) / 8
        top_heavy = 1.0 if len(top) > len(bottom) else 0.0
        # One or two words alone on a line look like a mistake, even after a comma.
        orphan = 6.0 if min(i, len(words) - i) <= 2 else 0.0
        cost = _break_cost(words[i - 1]) + lopsided + top_heavy + orphan
        if cost < best_cost:
            best, best_cost = (top, bottom), cost
    return best


def _segment(words: list[TimedWord]) -> list[list[TimedWord]]:
    """Split one beat into captions, minimizing total awkwardness.

    Dynamic programming over break points: `best[i]` is the cheapest way to
    caption the first i words. Greedy filling leaves orphans such as a lone
    "itself?" on screen; looking at the whole beat avoids them.
    """
    best = [0.0] + [float("inf")] * len(words)
    came_from = [0] * (len(words) + 1)
    for end in range(1, len(words) + 1):
        for start in range(end - 1, -1, -1):
            chunk = words[start:end]
            seconds = chunk[-1].end - chunk[0].start
            texts = [w.text for w in chunk]
            if split_lines(texts) is None or (seconds > MAX_SECONDS and len(chunk) > 1):
                break  # longer chunks only get worse
            cost = 3.0 + _break_cost(chunk[-1].text)
            # Too brief to read, or an orphan of a word or two.
            cost += 8 * max(0.0, 1.2 - seconds) + (4 if len(chunk) < 3 else 0)
            # A caption should not give away what comes after a dramatic pause.
            cost += sum(12 * max(0.0, b.start - a.end - 0.45) for a, b in pairwise(chunk))
            # Two sentences may share a caption only if both are short.
            inner_stops = sum(_break_cost(w.text) == 0 for w in chunk[:-1])
            cost += inner_stops * (2 if sum(map(len, texts)) < MAX_LINE else 6)
            if best[start] + cost < best[end]:
                best[end], came_from[end] = best[start] + cost, start
    chunks, end = [], len(words)
    while end:
        chunks.append(words[came_from[end] : end])
        end = came_from[end]
    return chunks[::-1]


def build_captions(beats: list[list[TimedWord]], total: float = float("inf")) -> list[Caption]:
    """Caption a video of `total` seconds. Captions never straddle two beats."""
    chunks = [chunk for beat in beats if beat for chunk in _segment(beat)]
    captions = []
    for index, chunk in enumerate(chunks):
        start = chunk[0].start
        limit = chunks[index + 1][0].start - GAP if index + 1 < len(chunks) else total
        # Hold the text long enough to read, but never into the next caption.
        length = sum(len(w.text) + 1 for w in chunk) - 1
        wanted = max(chunk[-1].end + LINGER, start + MIN_SECONDS, start + length / MAX_CPS)
        end = max(min(wanted, limit), chunk[-1].start)
        captions.append(Caption(start, end, split_lines([w.text for w in chunk]) or ()))
    return captions


def lint(captions: list[Caption]) -> list[str]:
    """Readability problems, phrased so they can be fixed in the script."""
    problems = []
    for caption in captions:
        where = f"{caption.start:6.2f}s “{caption.text[:40]}”"
        if caption.cps > MAX_CPS + 0.5:
            problems.append(f"{where}: {caption.cps:.0f} chars/s (max {MAX_CPS:.0f})")
        if caption.end - caption.start < MIN_SECONDS - 0.01:
            problems.append(f"{where}: on screen only {caption.end - caption.start:.2f}s")
        if any(len(line) > MAX_LINE for line in caption.lines) or not caption.lines:
            problems.append(f"{where}: does not fit two lines of {MAX_LINE}")
    return problems


def _clock(seconds: float, separator: str) -> str:
    milliseconds = round(max(seconds, 0) * 1000)
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    whole, fraction = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{whole:02}{separator}{fraction:03}"


def write_srt(captions: list[Caption], path: Path) -> None:
    blocks = (
        f"{number}\n{_clock(c.start, ',')} --> {_clock(c.end, ',')}\n" + "\n".join(c.lines)
        for number, c in enumerate(captions, 1)
    )
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def write_vtt(captions: list[Caption], path: Path) -> None:
    blocks = (
        f"{_clock(c.start, '.')} --> {_clock(c.end, '.')}\n" + "\n".join(c.lines) for c in captions
    )
    path.write_text("WEBVTT\n\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")


_ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, \
Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: Default,Nunito SemiBold,62,&H00F1F6F8,&H00000000,&H59170E08,0,4,0,14,2,160,160,36

[Events]
Format: Layer, Start, End, Style, Text
"""


def write_ass(captions: list[Caption], path: Path) -> None:
    """Styled captions for burning in: soft white on a translucent dark plate.

    libass measures font size by line height, so 62 means letters about 45 px
    tall. Two lines plus margin and padding fill exactly `theme.CAPTION_ZONE`.
    BorderStyle 4 is libass's own: one plate (padded by Shadow) behind the whole
    caption, where the standard style 3 draws overlapping ones per line.
    """

    def clock(seconds: float) -> str:
        return _clock(seconds, ".")[1:-1]  # H:MM:SS.cc

    events = (
        f"Dialogue: 0,{clock(c.start)},{clock(c.end)},Default,{r'\N'.join(c.lines)}"
        for c in captions
    )
    path.write_text(_ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")
