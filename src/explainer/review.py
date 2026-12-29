"""Ways to inspect a video without a pair of eyes and ears on it.

`sheets` turns it into images that can be looked at, `check` measures what can
be measured, and `listen` transcribes the voiceover and compares it to the script.
"""

from __future__ import annotations

import difflib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import resample_poly

from .assemble import DRAFT, Quality, captions_for, probe_seconds, run, timeline
from .captions import lint
from .project import FONTS, Project
from .script import load_script

_COLUMNS, _ROWS, _THUMB = 3, 4, (640, 360)
# Including the silences. Explainers that let ideas land stay around 150.
_MAX_WORDS_PER_MINUTE = 165
# A picture that has not changed for this long has lost the viewer.
_FROZEN_SECONDS = 4.0


def video_path(project: Project, quality: Quality) -> Path:
    if quality is DRAFT:
        return project.build / "draft" / f"{project.slug}-captioned.mp4"
    versions = [p for p in project.dist.glob("v*") if p.name[1:].isdigit()]
    if not versions:
        raise FileNotFoundError(f"{project.slug} has no final build yet")
    return max(versions, key=lambda p: int(p.name[1:])) / f"{project.slug}-captioned.mp4"


def _moments(beats: list[dict]) -> list[tuple[str, float]]:
    """What to look at: just after every cue, and as each beat begins and ends."""
    moments = []
    for beat in beats:
        marks = {"start": 0.25, **{k: v + 0.45 for k, v in beat["cues"].items()}}
        marks["end"] = beat["duration"]
        for name, at in sorted(marks.items(), key=lambda item: item[1]):
            moments.append((f"{beat['id']} · {name}", beat["start"] + at))
    return moments


def sheets(project: Project, quality: Quality) -> list[Path]:
    """Contact sheets of the assembled video, captions included."""
    line = timeline(project, quality)
    return _tile(project, video_path(project, quality), _moments(line.beats), "sheet")


def peek(project: Project, scene: str) -> tuple[list[Path], list[str]]:
    """Contact sheets of one draft scene on its own, and its warnings."""
    clip = project.build / "render" / DRAFT.name / f"{scene}.mp4"
    narration = json.loads(project.narration.read_text(encoding="utf-8"))
    events = json.loads(clip.with_suffix(".json").read_text())
    beats = [{**narration[beat["id"]], **beat} for beat in events["beats"]]
    return _tile(project, clip, _moments(beats), scene), events["warnings"]


def _tile(project: Project, video: Path, moments: list[tuple[str, float]], stem: str) -> list[Path]:
    seconds = probe_seconds(video)
    out = project.build / "review"
    out.mkdir(parents=True, exist_ok=True)

    def grab(moment: tuple[str, float]) -> Image.Image:
        at = min(moment[1], seconds - 0.1)
        frame = out / f"{stem}-{at:08.3f}.png"
        run(["ffmpeg", "-y", "-ss", f"{at:.3f}", "-i", video, "-frames:v", 1]
            + ["-vf", f"scale={_THUMB[0]}:{_THUMB[1]}", frame])  # fmt: skip
        with Image.open(frame) as image:
            picture = image.convert("RGB")
        frame.unlink()
        return picture

    with ThreadPoolExecutor(4) as pool:
        pictures = list(pool.map(grab, moments))

    font = ImageFont.truetype(str(FONTS / "Nunito-700.ttf"), 20)
    bar, per_sheet, paths = 30, _COLUMNS * _ROWS, []
    for first in range(0, len(moments), per_sheet):
        batch = list(zip(moments, pictures, strict=True))[first : first + per_sheet]
        rows = -(-len(batch) // _COLUMNS)
        sheet = Image.new("RGB", (_COLUMNS * _THUMB[0], rows * (_THUMB[1] + bar)), "#000000")
        draw = ImageDraw.Draw(sheet)
        for index, ((name, at), picture) in enumerate(batch):
            x = index % _COLUMNS * _THUMB[0]
            y = index // _COLUMNS * (_THUMB[1] + bar)
            draw.text((x + 8, y + 3), f"{int(at // 60)}:{at % 60:04.1f}  {name}", "#FFC145", font)
            sheet.paste(picture, (x, y + bar))
        paths.append(out / f"{stem}-{first // per_sheet + 1:02}.png")
        sheet.save(paths[-1])
    return paths


def check(project: Project, quality: Quality) -> tuple[list[str], list[str]]:
    """Measure the finished video. Returns (problems, facts)."""
    video, line = video_path(project, quality), timeline(project, quality)
    problems = list(line.warnings)
    captions = captions_for(line)
    problems += [f"caption {problem}" for problem in lint(captions)]

    scan = run(
        ["ffmpeg", "-hide_banner", "-i", video, "-vf", f"freezedetect=n=0.0003:d={_FROZEN_SECONDS}"]
        + ["-af", "ebur128=peak=true", "-f", "null", "-"]
    ).stderr
    starts = re.findall(r"freeze_start: ([\d.]+)", scan)
    lengths = re.findall(r"freeze_duration: ([\d.]+)", scan) + [None] * len(starts)
    for start, length in zip(starts, lengths, strict=False):
        length = float(length) if length else line.seconds - float(start)
        problems.append(f"nothing moves for {length:.1f}s from {float(start):.1f}s")
    loudness = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", scan)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", scan)[-1])
    if abs(loudness + 14) > 1.5:
        problems.append(f"loudness is {loudness} LUFS (want -14)")
    if peak > -0.9:
        problems.append(f"audio peaks at {peak} dBTP (want below -1)")

    length = probe_seconds(video)
    if abs(length - line.seconds) > 0.1:
        problems.append(f"video is {length:.2f}s but the timeline is {line.seconds:.2f}s")
    spoken = sum(b["duration"] for b in line.beats)
    words = sum(len(b["words"]) for b in line.beats)
    pace = words / length * 60
    if pace > _MAX_WORDS_PER_MINUTE:
        problems.append(f"{pace:.0f} words per minute is rushed; add pauses or lower the speed")
    facts = [
        f"{length:.1f}s long, {len(line.beats)} beats, {len(captions)} captions",
        f"{words} words at {pace:.0f} per minute, {spoken / length:.0%} speech",
        f"{loudness} LUFS, peak {peak} dBTP",
    ]
    return problems, facts


def _plain(text: str) -> list[str]:
    """Words as a transcriber would write them, for a fair comparison."""
    from num2words import num2words

    text = re.sub(r"[’']", "", text.lower())
    text = re.sub(r"\d+", lambda m: f" {num2words(int(m.group()))} ", text)
    return re.findall(r"[a-z]+", text)


def listen(project: Project) -> list[str]:
    """Transcribe each beat and report where it differs from the script.

    A mismatch is either a mispronunciation (fix it with IPA) or a homophone the
    transcriber spelled another way (ignore it).
    """
    from faster_whisper import WhisperModel

    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    narration = json.loads(project.narration.read_text(encoding="utf-8"))
    findings = []
    for beat in load_script(project.script):
        # Decoded here rather than by faster-whisper, whose loader breaks with the
        # PyAV version that Manim needs. The model expects 16 kHz.
        audio, rate = sf.read(project.narration.parent / narration[beat.id]["wav"])
        segments, _ = model.transcribe(
            resample_poly(audio, 16_000, rate).astype(np.float32), beam_size=5
        )
        heard = _plain(" ".join(s.text for s in segments))
        said = _plain(" ".join(w.display if w.ipa else w.spoken for w in beat.words))
        matcher = difflib.SequenceMatcher(None, said, heard, autojunk=False)
        for kind, a, b, c, d in matcher.get_opcodes():
            if kind != "equal":
                wrote, got = " ".join(said[a:b]) or "∅", " ".join(heard[c:d]) or "∅"
                findings.append(f"{beat.id}: script “{wrote}”, heard “{got}”")
    return findings
