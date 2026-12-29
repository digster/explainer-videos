"""Manim scenes that follow the narration.

    class Pond(NarratedScene):
        def construct(self):
            with self.beat("drop") as beat:
                self.play(FadeIn(pond), run_time=beat.until("splash"))
                self.play(Create(ripple))
            # leaving the block waits for the rest of the sentence

The voice sets the clock. Animations are timed against cues in the script, so
rewriting a line or switching voices re-times the video instead of breaking it.
"""

from __future__ import annotations

import inspect
import json
import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from manim import ImageMobject, MovingCameraScene, ThreeDScene, config
from PIL import Image

from .camera import FastCamera
from .layout import audit
from .project import Project

log = logging.getLogger(__name__)

# Shorter than this, motion reads as a glitch.
_SHORTEST = 0.15


class BeatClock:
    """Time inside one beat of narration."""

    def __init__(self, scene: Narrated, beat_id: str, spec: dict) -> None:
        self._scene, self.id, self._spec = scene, beat_id, spec
        self._start = scene.time

    @property
    def now(self) -> float:
        """Seconds since the beat began."""
        return self._scene.time - self._start

    @property
    def duration(self) -> float:
        return self._spec["duration"]

    def _left(self, cue: str, lead: float) -> float:
        if cue not in self._spec["cues"]:
            known = ", ".join(self._spec["cues"]) or "none"
            raise KeyError(f"beat '{self.id}' has no cue '{cue}' (cues: {known})")
        left = self._spec["cues"][cue] - lead - self.now
        # One frame of lateness is rounding; more is an animation that overran.
        if left < -1.5 / config.frame_rate:
            self._scene.warn(f"{self.id}: {-left:.2f}s late for cue '{cue}'")
        return left

    def until(self, cue: str, lead: float = 0.0) -> float:
        """A `run_time` that ends as the cue is spoken (or `lead` seconds before)."""
        return max(self._left(cue, lead), _SHORTEST)

    def wait_until(self, cue: str, lead: float = 0.0) -> None:
        """Hold (updaters keep running) until the cue."""
        left = self._left(cue, lead)
        if left >= 1 / config.frame_rate:
            self._scene.wait(left)

    def remaining(self, spare: float = 0.0) -> float:
        """A `run_time` that lasts until the narration ends, minus `spare`."""
        return max(self.duration - self.now - spare, _SHORTEST)


class Footage(ImageMobject):
    """A rendered frame sequence (Blender) that plays while it is on screen."""

    def __init__(self, frames: list[Path], fps: float, loop: bool = False) -> None:
        self._frames, self._fps, self._loop = frames, fps, loop
        self._clock, self._shown = 0.0, 0
        super().__init__(self._load(0))
        self.height = config.frame_height
        self.add_updater(lambda mobject, dt: mobject.advance(dt))

    @property
    def seconds(self) -> float:
        return len(self._frames) / self._fps

    def _load(self, index: int) -> np.ndarray:
        with Image.open(self._frames[index]) as image:
            return np.asarray(image.convert("RGBA"))

    def advance(self, dt: float) -> None:
        self._clock += dt
        index = int(self._clock * self._fps + 1e-6)
        index = index % len(self._frames) if self._loop else min(index, len(self._frames) - 1)
        if index != self._shown:
            alpha = self.pixel_array[..., 3].copy()  # keep any fade in progress
            self.pixel_array = self._load(index).copy()
            self.pixel_array[..., 3] = alpha
            self._shown = index


class Narrated:
    """Mixin that adds narration to any Manim scene class."""

    def setup(self) -> None:
        super().setup()
        self.project = Project.open(Path(inspect.getfile(type(self))).resolve().parent)
        if not self.project.narration.exists():
            raise FileNotFoundError(f"run `explainer voice {self.project.slug}` first")
        beats = json.loads(self.project.narration.read_text(encoding="utf-8"))
        name = type(self).__name__
        self._beats = {k: v for k, v in beats.items() if v["scene"] == name}
        self._events: dict[str, list] = {"beats": [], "sfx": [], "warnings": []}

    def warn(self, message: str) -> None:
        """Record a problem for `explainer check`."""
        if message not in self._events["warnings"]:
            log.warning(message)
            self._events["warnings"].append(message)

    @contextmanager
    def beat(self, beat_id: str, tail: float = 0.35) -> Iterator[BeatClock]:
        """Speak a beat. `tail` is the breath of silence left after it."""
        if beat_id not in self._beats:
            raise KeyError(f"{type(self).__name__} has no beat '{beat_id}' in script.md")
        clock = BeatClock(self, beat_id, self._beats[beat_id])
        self._events["beats"].append({"id": beat_id, "start": self.time})
        yield clock
        left = clock.duration - clock.now
        if left < -1.0:
            self.warn(f"{beat_id}: animation runs {-left:.1f}s past the narration")
        rest = max(left, 0.0) + tail
        if rest >= 1 / config.frame_rate:
            self.wait(rest)
        for problem in audit(self):
            self.warn(f"{beat_id}: {problem}")

    def sfx(self, name: str, gain: float = 0.0, delay: float = 0.0) -> None:
        """Play a sound effect now (see `audio.EFFECTS`). `gain` is in dB."""
        self._events["sfx"].append({"name": name, "time": self.time + delay, "gain": gain})

    def shot(self, name: str, loop: bool = False) -> Footage:
        """Footage rendered by `explainer blender <slug> <name>`."""
        index = self.project.build / "blender" / name / "latest.json"
        if not index.exists():
            raise FileNotFoundError(f"run `explainer blender {self.project.slug} {name}` first")
        spec = json.loads(index.read_text())
        frames = sorted((index.parent / spec["folder"]).glob("*.png"))
        return Footage(frames, spec["fps"], loop)

    def tear_down(self) -> None:
        super().tear_down()
        spoken = {beat["id"] for beat in self._events["beats"]}
        if missing := [beat for beat in self._beats if beat not in spoken]:
            # Silently dropping narration would be far worse than failing.
            raise RuntimeError(f"beats never spoken in {type(self).__name__}: {missing}")
        if target := os.environ.get("EXPLAINER_EVENTS"):
            Path(target).write_text(json.dumps(self._events, indent=1))


class NarratedScene(Narrated, MovingCameraScene):
    """The default: 2D with a camera that can pan and zoom (`self.camera.frame`)."""

    def __init__(self, **kwargs) -> None:
        super().__init__(camera_class=FastCamera, **kwargs)


class Narrated3DScene(Narrated, ThreeDScene):
    """For simple mathematical 3D. Use Blender when light and material matter."""
