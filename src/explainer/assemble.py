"""Render scenes, then join picture, voice, music and captions into a video."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import soundfile as sf

from . import audio
from .captions import Caption, TimedWord, build_captions, write_ass, write_srt, write_vtt
from .project import FONTS, Project
from .script import load_script

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Quality:
    name: str
    size: tuple[int, int]
    fps: int
    crf: int
    preset: str


DRAFT = Quality("draft", (960, 540), 30, 23, "veryfast")
FINAL = Quality("final", (1920, 1080), 60, 16, "medium")


@dataclass(frozen=True)
class Timeline:
    """Everything that happens in the finished video, in absolute seconds."""

    seconds: float
    beats: list[dict]  # id, start, duration, cues, words
    effects: list[dict]
    warnings: list[str]
    clips: list[Path]


def run(command: list, **kwargs) -> subprocess.CompletedProcess:
    """Run a tool quietly, but show what it said if it fails."""
    result = subprocess.run([str(c) for c in command], capture_output=True, text=True, **kwargs)
    if result.returncode:
        output = (result.stdout + result.stderr)[-3500:]
        raise RuntimeError(f"{Path(str(command[0])).name} failed:\n{output}")
    return result


def scene_names(project: Project) -> list[str]:
    """Scenes in the order the script introduces them."""
    return list(dict.fromkeys(beat.scene for beat in load_script(project.script)))


def _render_scene(project: Project, scene: str, quality: Quality) -> None:
    out = project.build / "render" / quality.name
    media = out / "media" / scene
    media.mkdir(parents=True, exist_ok=True)
    width, height = quality.size
    command = [sys.executable, "-m", "manim", "render", "--disable_caching"]
    # Caching is off on purpose. For a cached animation Manim advances its clock
    # by the *requested* duration, not by the frames in the file, and the voice
    # slowly slides out of sync.
    command += ["-r", f"{width},{height}", "--fps", quality.fps, "--media_dir", media]
    # Near-lossless intermediates: the one lossy encode happens at the end.
    command += ["--encoder-option", "crf=8", "--encoder-option", "preset=veryfast"]
    command += ["--progress_bar", "none", "-v", "WARNING", project.scenes, scene]
    events = out / f"{scene}.json"
    run(command, cwd=project.root, env=os.environ | {"EXPLAINER_EVENTS": str(events)})
    clip = next(p for p in media.rglob(f"{scene}.mp4") if "partial_movie_files" not in p.parts)
    clip.replace(out / f"{scene}.mp4")
    log.info("rendered %s", scene)


def render(project: Project, quality: Quality, only: tuple[str, ...] = ()) -> None:
    """Render scenes in parallel, one process each."""
    names = scene_names(project)
    if unknown := set(only) - set(names):
        raise ValueError(f"not in the script: {', '.join(unknown)} (have: {', '.join(names)})")
    with ThreadPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as pool:
        list(pool.map(lambda name: _render_scene(project, name, quality), only or names))


def probe_seconds(path: Path) -> float:
    query = "stream=nb_frames,r_frame_rate"
    result = run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", query]
        + ["-of", "json", path]
    )
    stream = json.loads(result.stdout)["streams"][0]
    top, bottom = map(int, stream["r_frame_rate"].split("/"))
    return int(stream["nb_frames"]) * bottom / top


def timeline(project: Project, quality: Quality) -> Timeline:
    """Place every scene's events on the clock of the whole video."""
    folder = project.build / "render" / quality.name
    narration = json.loads(project.narration.read_text(encoding="utf-8"))
    offset, beats, effects, warnings, clips = 0.0, [], [], [], []
    for scene in scene_names(project):
        clip, log_file = folder / f"{scene}.mp4", folder / f"{scene}.json"
        if not clip.exists():
            raise FileNotFoundError(f"scene {scene} has no {quality.name} render yet")
        events = json.loads(log_file.read_text())
        for beat in events["beats"]:
            beats.append({**narration[beat["id"]], **beat, "start": beat["start"] + offset})
        effects += [{**e, "time": e["time"] + offset} for e in events["sfx"]]
        warnings += [f"{scene}: {warning}" for warning in events["warnings"]]
        clips.append(clip)
        offset += probe_seconds(clip)
    return Timeline(offset, beats, effects, warnings, clips)


def captions_for(line: Timeline) -> list[Caption]:
    return build_captions(
        [
            [
                TimedWord(w["text"], w["start"] + beat["start"], w["end"] + beat["start"])
                for w in beat["words"]
            ]
            for beat in line.beats
        ],
        total=line.seconds,
    )


def _master_audio(project: Project, line: Timeline, folder: Path) -> Path:
    """Mix, then bring to -14 LUFS, the level YouTube plays everything at."""
    voice = [(b["start"], project.narration.parent / b["wav"]) for b in line.beats]
    mixed = audio.mix(
        line.seconds, voice, line.effects, project.music, project.music_level, project.root
    )
    raw, mastered = folder / "mix.wav", folder / "master.wav"
    sf.write(raw, mixed, audio.RATE, subtype="FLOAT")
    target = "loudnorm=I=-14:TP=-1.5:LRA=11"
    measured = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            raw,
            "-af",
            f"{target}:print_format=json",
            "-f",
            "null",
            "-",
        ]
    ).stderr
    stats = json.loads(re.search(r"\{[^{}]*\}\s*$", measured).group())
    known = ":".join(
        f"measured_{ours}={stats[theirs]}"
        for ours, theirs in (
            ("I", "input_i"),
            ("TP", "input_tp"),
            ("LRA", "input_lra"),
            ("thresh", "input_thresh"),
        )
    )
    run(
        ["ffmpeg", "-y", "-i", raw, "-ar", audio.RATE, "-af"]
        + [f"{target}:{known}:offset={stats['target_offset']}:linear=true", mastered]
    )
    return mastered


def _next_version(folder: Path) -> Path:
    """dist/v1, dist/v2, ... Finished videos are never overwritten."""
    taken = [int(p.name[1:]) for p in folder.glob("v*") if p.name[1:].isdigit()]
    return folder / f"v{max(taken, default=0) + 1}"


def assemble(project: Project, quality: Quality) -> Path:
    """Write the deliverables and return the folder they are in."""
    line = timeline(project, quality)
    captions = captions_for(line)
    out = _next_version(project.dist) if quality is FINAL else project.build / "draft"
    work = project.build / "assemble" / quality.name
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    name = out / project.slug
    srt, vtt, ass = name.with_suffix(".srt"), name.with_suffix(".vtt"), work / "captions.ass"
    write_srt(captions, srt)
    write_vtt(captions, vtt)
    write_ass(captions, ass)
    playlist = work / "clips.txt"
    playlist.write_text("".join(f"file '{clip.resolve()}'\n" for clip in line.clips))
    sound = _master_audio(project, line, work)

    joined = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", playlist, "-i", sound]
    encode = ["-c:v", "libx264", "-crf", quality.crf, "-preset", quality.preset]
    encode += ["-tune", "animation", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    encode += ["-movflags", "+faststart", "-metadata", f"title={project.title}"]
    clean = [*joined, "-i", srt, "-map", "0:v", "-map", "1:a", "-map", "2:s", *encode]
    clean += ["-c:s", "mov_text", "-metadata:s:s:0", "language=eng", name.with_suffix(".mp4")]
    # Relative names via cwd: filter arguments would need several layers of escaping.
    (work / "fonts").unlink(missing_ok=True)
    (work / "fonts").symlink_to(FONTS)
    burned = [*joined, "-map", "0:v", "-map", "1:a", "-vf", "ass=captions.ass:fontsdir=fonts"]
    burned += [*encode, out / f"{project.slug}-captioned.mp4"]
    jobs = [burned] if quality is DRAFT else [clean, burned]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda command: run(command, cwd=work), jobs))
    return out
