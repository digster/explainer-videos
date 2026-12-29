import numpy as np
import pytest
import soundfile as sf

from explainer.audio import EFFECTS, RATE, ambient, mix


@pytest.mark.parametrize("name", EFFECTS)
def test_effects_are_finite_and_fade_out(name):
    sound = EFFECTS[name]()
    assert np.isfinite(sound).all() and np.abs(sound).max() > 0
    assert np.abs(sound[-20:]).max() < 0.05 * np.abs(sound).max()


def test_music_is_reproducible_and_differs_between_videos():
    assert np.array_equal(ambient(2, 1), ambient(2, 1))
    assert not np.array_equal(ambient(2, 1), ambient(2, 2))
    assert ambient(2, 1).shape == (2 * RATE, 2)


@pytest.fixture
def voice_file(tmp_path):
    t = np.arange(24_000) / 24_000
    path = tmp_path / "v.wav"
    sf.write(path, 0.3 * np.sin(2 * np.pi * 220 * t), 24_000)
    return path


def test_voice_lands_where_the_timeline_puts_it(voice_file, tmp_path):
    out = mix(4.0, [(2.0, voice_file)], [], "none", -21, tmp_path)
    assert out.shape == (4 * RATE, 2)
    assert np.abs(out[: int(1.95 * RATE)]).max() < 1e-6
    assert np.abs(out[int(2.1 * RATE) : int(2.9 * RATE)]).max() > 0.05


def test_music_ducks_under_the_voice(voice_file, tmp_path):
    with_music = mix(12.0, [(5.5, voice_file)], [], "ambient", -21, tmp_path)
    dry = mix(12.0, [(5.5, voice_file)], [], "none", -21, tmp_path)
    bed = with_music - dry

    def level(a, b):
        return np.sqrt((bed[int(a * RATE) : int(b * RATE)] ** 2).mean())

    assert level(5.7, 6.4) < 0.85 * level(3.0, 4.5)


def test_sounds_past_the_end_are_cut_not_crashed(voice_file, tmp_path):
    effects = [{"name": "chime", "time": 0.9}, {"name": "pop", "time": 5.0}]
    assert len(mix(1.0, [(0.5, voice_file)], effects, "none", -21, tmp_path)) == RATE


def test_unknown_effect_lists_the_real_ones(voice_file, tmp_path):
    with pytest.raises(ValueError, match="whoosh"):
        mix(1.0, [(0, voice_file)], [{"name": "boing", "time": 0}], "none", -21, tmp_path)
