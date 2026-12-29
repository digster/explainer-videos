"""Everything you hear besides the voice, and the final mix.

The music bed and sound effects are synthesized, so there is nothing to license
and every video can be rebuilt from source. To use a real track instead, put it
in the video's `assets/` and set `audio.music` in video.toml to its path.
"""

from __future__ import annotations

import zlib
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

RATE = 48_000
_VOICE_RMS = -20.0  # dBFS while speaking; the master loudness is set by ffmpeg
_DUCK_DB = 5.0


def _db(value: float) -> float:
    return 10 ** (value / 20)


def _time(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def _hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _filter(audio: np.ndarray, kind: str, cutoff) -> np.ndarray:
    return sosfilt(butter(2, cutoff, kind, fs=RATE, output="sos"), audio, axis=0)


# --- Sound effects ----------------------------------------------------------


def _pop() -> np.ndarray:
    """Something small appears."""
    t = _time(0.16)
    pitch = 320 + 520 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t * 32)


def _tick() -> np.ndarray:
    """A counter or step advances."""
    t = _time(0.05)
    return np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 130)


def _chime() -> np.ndarray:
    """The insight lands. Once or twice per video."""
    t = _time(2.4)
    notes = [(76, 0.0), (83, 0.07), (88, 0.14)]
    out = np.zeros_like(t)
    for midi, delay in notes:
        local = np.clip(t - delay, 0, None)
        ring = np.sin(2 * np.pi * _hz(midi) * local) + 0.25 * np.sin(4 * np.pi * _hz(midi) * local)
        out += ring * np.exp(-local * 3.2) * (t >= delay)
    return out


def _whoosh() -> np.ndarray:
    """The camera or a large object moves."""
    t = _time(0.7)
    noise = np.random.default_rng(3).standard_normal(len(t))
    low, high = _filter(noise, "lowpass", 500), _filter(noise, "bandpass", (500, 2200))
    swell = np.sin(np.pi * t / 0.7) ** 2
    return (low * 1.5 + high * swell) * swell


def _thud() -> np.ndarray:
    """Something heavy lands."""
    t = _time(0.5)
    return np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t * 28)) / RATE) * np.exp(-t * 9)


def _drop() -> np.ndarray:
    """A water drop."""
    t = _time(0.35)
    pitch = 420 + 900 * (t / 0.35) ** 0.6
    return np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t * 17) * np.clip(t * 400, 0, 1)


EFFECTS: dict[str, Callable[[], np.ndarray]] = {
    "pop": _pop,
    "tick": _tick,
    "chime": _chime,
    "whoosh": _whoosh,
    "thud": _thud,
    "drop": _drop,
}


# --- Music ------------------------------------------------------------------

# Four-chord loops as MIDI notes, open voicings without strong pulls so that
# they can sit under speech for minutes without demanding attention.
_PROGRESSIONS = (
    ((38, 57, 64, 66, 73), (43, 55, 62, 66, 69), (35, 54, 62, 66, 69), (40, 55, 59, 64, 71)),
    ((41, 57, 60, 64, 67), (36, 55, 60, 62, 67), (38, 53, 60, 64, 69), (34, 53, 60, 62, 69)),
    ((40, 56, 63, 66, 71), (37, 56, 59, 63, 71), (33, 52, 59, 61, 68), (35, 54, 59, 61, 66)),
)


def ambient(seconds: float, seed: int) -> np.ndarray:
    """A slow pad with sparse soft plucks. Stereo; the seed picks key and notes."""
    rng = np.random.default_rng(seed)
    chords = _PROGRESSIONS[seed % len(_PROGRESSIONS)]
    hold, fade = 9.0, 4.0
    total = int((seconds + 1) * RATE)
    out = np.zeros((total, 2))

    for index in range(int(np.ceil(seconds / hold)) + 1):
        chord, offset = chords[index % len(chords)], int(index * hold * RATE)
        t = _time(hold + fade)
        envelope = np.minimum(np.clip(t / fade, 0, 1), np.clip((hold + fade - t) / fade, 0, 1))
        envelope = np.sin(envelope * np.pi / 2)
        pad = np.zeros((len(t), 2))
        for note in chord:
            for side, cents in enumerate((-4, 4)):  # detuned per ear: width
                base = _hz(note + cents / 100)
                sway = 1 + 0.25 * np.sin(
                    2 * np.pi * rng.uniform(0.05, 0.13) * t + rng.uniform(0, 6)
                )
                tone = sum(np.sin(2 * np.pi * base * k * t) / k**2.2 for k in (1, 2, 3, 4))
                pad[:, side] += tone * sway / len(chord)
        end = min(offset + len(t), total)
        if offset < total:
            out[offset:end] += (pad * envelope[:, None])[: end - offset]
        # Plucks: a few chord tones two octaves up, never on every beat.
        for step in range(8):
            if rng.random() > 0.42:
                continue
            at = offset + int((step * hold / 8 + rng.uniform(0, 0.03)) * RATE)
            t = _time(2.5)
            note = rng.choice(chord[1:]) + 12
            pluck = np.sin(2 * np.pi * _hz(note) * t) + 0.3 * np.sin(4 * np.pi * _hz(note) * t)
            pluck *= np.exp(-t * 2.6) * np.clip(t * 200, 0, 1) * 0.16
            pan = rng.uniform(0.3, 0.7)
            end = min(at + len(t), total)
            if at < total:
                out[at:end] += (pluck[:, None] * [1 - pan, pan])[: end - at]

    # A synthetic hall: exponentially decaying noise, different in each ear.
    t = _time(2.8)
    hall = rng.standard_normal((len(t), 2)) * np.exp(-t * 2.4)[:, None]
    hall = _filter(hall, "lowpass", 3500)
    hall /= np.sqrt((hall**2).sum(axis=0))
    wet = np.stack([fftconvolve(out[:, c], hall[:, c])[:total] for c in range(2)], axis=1)
    return _filter(out * 0.7 + wet * 0.5, "lowpass", 4500)[: int(seconds * RATE)]


def _track(path: Path, seconds: float) -> np.ndarray:
    audio, rate = sf.read(path, dtype="float64", always_2d=True)
    audio = resample_poly(audio, RATE, rate, axis=0)
    audio = np.repeat(audio, 2, axis=1) if audio.shape[1] == 1 else audio[:, :2]
    need = int(seconds * RATE)
    return np.tile(audio, (int(np.ceil(need / len(audio))), 1))[:need]


# --- Mix --------------------------------------------------------------------


def _rms(audio: np.ndarray) -> float:
    """Loudness while there is something to hear (ignores the silences)."""
    level = uniform_filter1d((audio**2).mean(axis=1), int(0.4 * RATE))
    active = level[level > level.max() * 1e-3]
    return float(np.sqrt(active.mean())) if len(active) else 1.0


def mix(
    seconds: float,
    voice: list[tuple[float, Path]],
    effects: list[dict],
    music: str,
    music_level: float,
    root: Path,
) -> np.ndarray:
    """Lay voice, effects and music on one stereo timeline."""
    total = int(np.ceil(seconds * RATE))
    speech = np.zeros((total, 2))
    for start, path in voice:
        audio, rate = sf.read(path, dtype="float64")
        audio = _filter(resample_poly(audio, RATE, rate), "highpass", 65)
        at = round(start * RATE)
        room = max(0, min(len(audio), total - at))
        speech[at : at + room] += audio[:room, None]
    speech *= _db(_VOICE_RMS) / _rms(speech)

    out = speech.copy()
    for effect in effects:
        if effect["name"] not in EFFECTS:
            raise ValueError(f"no sound effect '{effect['name']}' (have: {', '.join(EFFECTS)})")
        sound = EFFECTS[effect["name"]]()
        sound = sound / np.abs(sound).max() * _db(-19 + effect.get("gain", 0.0))
        at = round(effect["time"] * RATE)
        room = max(0, min(len(sound), total - at))
        out[at : at + room] += sound[:room, None]

    if music != "none":
        # Seeded by folder name: each video gets its own bed, every rebuild the same.
        seed = zlib.crc32(root.name.encode())
        bed = ambient(seconds, seed) if music == "ambient" else _track(root / music, seconds)
        bed = np.pad(bed, ((0, total - len(bed)), (0, 0)))
        bed *= _db(_VOICE_RMS + music_level) / _rms(bed)
        # Duck under speech: hold through the gaps between words, move slowly.
        talking = np.abs(speech).max(axis=1) > _db(_VOICE_RMS - 22)
        talking = maximum_filter1d(talking.astype(np.float64), int(0.5 * RATE))
        talking = uniform_filter1d(talking, int(0.6 * RATE))
        bed *= (_db(_DUCK_DB) ** (1 - talking))[:, None]
        t = np.arange(total) / RATE
        bed *= (np.clip(t / 2, 0, 1) * np.clip((seconds - t) / 3, 0, 1))[:, None]
        out += bed
    return out
