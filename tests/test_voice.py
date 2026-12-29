import json

import numpy as np
import pytest

from explainer import voice
from explainer.project import Project
from explainer.script import parse_beat
from explainer.voice import Speech, cue_times, insert_pauses, narrate

RATE = 1000


def speech():
    return Speech(np.ones(3 * RATE, np.float32), RATE, [(0.0, 0.8), (1.0, 1.8), (2.0, 3.0)])


def test_pause_moves_later_words_and_lengthens_audio():
    result = insert_pauses(speech(), {0: 0.5})
    assert result.spans == [(0.0, 0.8), (1.5, 2.3), (2.5, 3.5)]
    assert len(result.audio) == 3.5 * RATE
    # Silence starts halfway through the gap between the words.
    assert result.audio[899] == 1 and result.audio[901] == 0 and result.audio[1401] == 1


def test_pause_after_the_last_word():
    result = insert_pauses(speech(), {2: 1.0})
    assert len(result.audio) == 4 * RATE and result.audio[-1] == 0


def test_cue_after_the_last_word_fires_when_the_beat_ends():
    beat = parse_beat("b", "S", "one {x} two {end}")
    assert cue_times(beat, [(0.1, 0.4), (0.5, 0.9)], 1.2) == {"x": 0.5, "end": 1.2}


class FakeProvider:
    version, calls = "1", 0

    def synthesize(self, words, voice, speed):
        FakeProvider.calls += 1
        spans = [(i * 0.4, i * 0.4 + 0.3) for i in range(len(words))]
        return Speech(np.zeros(int(len(words) * 0.4 * RATE), np.float32), RATE, spans)


@pytest.fixture
def project(tmp_path, monkeypatch):
    FakeProvider.calls = 0
    monkeypatch.setitem(voice._PROVIDERS, "fake", FakeProvider)
    monkeypatch.setenv("EXPLAINER_VOICE_PROVIDER", "fake")
    (tmp_path / "video.toml").write_text('title = "T"')
    (tmp_path / "script.md").write_text("## S\n### a\nHello {x} there.\n### b\nBye now.")
    return Project.open(tmp_path)


def test_narration_manifest(project):
    manifest = narrate(project)
    assert manifest["a"]["cues"] == {"x": 0.4}
    assert json.loads(project.narration.read_text()) == json.loads(json.dumps(manifest))
    assert (project.narration.parent / "a.wav").exists()


def test_moving_a_cue_does_not_cost_a_new_take_but_new_words_do(project):
    narrate(project)
    project.script.write_text("## S\n### a\n{x} Hello there.\n### b\nBye now.")
    assert narrate(project)["a"]["cues"] == {"x": 0.0}
    assert FakeProvider.calls == 2
    project.script.write_text("## S\n### a\nHello friend.\n### b\nBye now.")
    narrate(project)
    assert FakeProvider.calls == 3


def test_unknown_provider_is_named(monkeypatch):
    with pytest.raises(ValueError, match="nope"):
        voice.get_provider("nope")


@pytest.mark.slow
def test_kokoro_times_every_word():
    from explainer.voice.kokoro import Kokoro

    beat = parse_beat(
        "b", "S", "In 1807, [Fourier](/fˈʊɹiˌA/) wrote [E = mc²](E equals m c squared) — oddly."
    )
    result = Kokoro().synthesize(beat.words, "af_heart", 1.0)
    assert len(result.spans) == len(beat.words)
    starts = [start for start, _ in result.spans]
    assert starts == sorted(starts)
    assert all(0 <= a <= b <= len(result.audio) / result.sample_rate for a, b in result.spans)
