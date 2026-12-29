"""Rendering, sync and layout checks on a tiny throwaway video."""

import json
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf
from manim import DOWN, LEFT, RIGHT, UP, Dot, Scene, tempconfig

from explainer.assemble import DRAFT, _next_version, assemble, probe_seconds, render, timeline
from explainer.layout import audit
from explainer.project import Project
from explainer.review import check, sheets
from explainer.theme import label

SCENES = """
from manim import *
from explainer.scene import NarratedScene
from explainer.theme import label

class One(NarratedScene):
    def construct(self):
        dot = Dot(radius=1)
        with self.beat("a") as beat:
            self.play(GrowFromCenter(dot), run_time=beat.until("hit"))
            self.sfx("pop")
            self.play(dot.animate.shift(RIGHT), run_time=beat.remaining())

class Two(NarratedScene):
    def construct(self):
        with self.beat("b") as beat:
            self.play(FadeIn(label("Hi")), run_time=beat.until("late") + 0.5)
            beat.wait_until("late")
"""


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    root = tmp_path_factory.mktemp("video") / "tiny"
    (root / "build" / "voice").mkdir(parents=True)
    (root / "video.toml").write_text('title = "Tiny"\n[audio]\nmusic = "none"')
    (root / "script.md").write_text(
        "## One\n### a\nReady {hit} go.\n## Two\n### b\nToo {late} late."
    )
    (root / "scenes.py").write_text(SCENES)
    tone = 0.3 * np.sin(np.arange(28_800) * 0.06)
    manifest = {}
    for beat, scene, cue in (("a", "One", "hit"), ("b", "Two", "late")):
        sf.write(root / "build" / "voice" / f"{beat}.wav", tone, 24_000)
        manifest[beat] = {
            "scene": scene, "wav": f"{beat}.wav", "duration": 1.2, "text": "Ready go.",
            "words": [
                {"text": "Ready", "start": 0, "end": 0.6},
                {"text": "go.", "start": 0.7, "end": 1.2},
            ],
            "cues": {cue: 0.7},
        }  # fmt: skip
    (root / "build" / "voice" / "narration.json").write_text(json.dumps(manifest))
    return Project.open(root)


@pytest.fixture(scope="module")
def built(project):
    render(project, DRAFT)
    assemble(project, DRAFT)
    return project


@pytest.mark.slow
def test_timeline_matches_the_picture(built):
    line = timeline(built, DRAFT)
    assert [b["id"] for b in line.beats] == ["a", "b"]
    # Effects fire on the cue, to within a frame.
    assert line.effects[0]["time"] == pytest.approx(0.7, abs=1.5 / DRAFT.fps)
    # The second scene's narration starts where the first scene's picture ends.
    assert line.beats[1]["start"] == pytest.approx(1.2 + 0.35, abs=2 / DRAFT.fps)
    video = built.build / "draft" / "tiny-captioned.mp4"
    assert probe_seconds(video) == pytest.approx(line.seconds, abs=1 / DRAFT.fps)


@pytest.mark.slow
def test_late_animations_are_reported(built):
    problems, _ = check(built, DRAFT)
    assert any("late for cue 'late'" in p for p in problems)


@pytest.mark.slow
def test_contact_sheets(built):
    assert all(path.exists() for path in sheets(built, DRAFT))


@pytest.mark.slow
def test_a_beat_that_is_never_spoken_fails_the_render(project, tmp_path):
    copy = tmp_path / "tiny"
    shutil.copytree(
        project.root, copy, ignore=shutil.ignore_patterns("render", "assemble", "draft")
    )
    (copy / "scenes.py").write_text(SCENES.replace('self.beat("b")', 'self.beat("b_typo")'))
    with pytest.raises(RuntimeError, match="b_typo"):
        render(Project.open(copy), DRAFT, ("Two",))


def test_finished_videos_are_never_overwritten(tmp_path):
    assert _next_version(tmp_path).name == "v1"
    (tmp_path / "v1").mkdir()
    (tmp_path / "v10").mkdir()
    (tmp_path / "vault").mkdir()
    assert _next_version(tmp_path).name == "v11"


@pytest.fixture
def stage():
    from manim import MovingCameraScene

    return MovingCameraScene()


def test_audit_accepts_a_clean_layout(stage):
    stage.add(label("One").shift(UP), label("Two").shift(DOWN), Dot().shift(DOWN * 3.9))
    assert audit(stage) == []


@pytest.mark.parametrize(
    ("build", "expected"),
    [
        (lambda: [label("Far").shift(RIGHT * 7)], "cut off"),
        (lambda: [label("Low").shift(DOWN * 3.2)], "caption zone"),
        (lambda: [label("Tiny", 5)], "too small"),
        (lambda: [label("Here"), label("There").shift(LEFT * 0.2)], "overlaps"),
    ],
)
def test_audit_finds(stage, build, expected):
    stage.add(*build())
    assert any(expected in problem for problem in audit(stage))


def test_audit_ignores_invisible_text(stage):
    stage.add(label("Here"), label("Gone").set_opacity(0))
    assert audit(stage) == []


def test_labels_do_not_wrap_at_low_resolution():
    text = "A long line that must stay on one line at any size"
    with tempconfig({"pixel_width": 480}):
        small = label(text, 60)
    assert small.height == pytest.approx(label(text, 60).height, rel=0.02)
    assert small.width > 10 * small.height


def test_house_font_is_really_used():
    from explainer.theme import FONT

    fallback = label("Ragged quay").width
    from manim import Text

    assert fallback != pytest.approx(
        Text("Ragged quay", font_size=36, font="DejaVu Sans").width, rel=0.03
    )
    import manimpango

    assert FONT in manimpango.list_fonts()


def test_scene_needs_manim_scene():
    assert issubclass(__import__("explainer.scene", fromlist=["x"]).NarratedScene, Scene)


def test_ffmpeg_can_burn_captions():
    filters = subprocess.run(
        ["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True
    ).stdout
    assert " ass " in filters and " loudnorm " in filters
