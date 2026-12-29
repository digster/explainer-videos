"""Turn a script into speech, with the time every word is spoken.

`narrate` is the only entry point the rest of the pipeline uses. Providers are
swappable: a hosted API becomes available everywhere by implementing `Provider`
and adding one line to `_PROVIDERS`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Protocol

import numpy as np
import soundfile as sf

from ..project import Project
from ..script import Beat, Word, load_script

log = logging.getLogger(__name__)


@dataclass
class Speech:
    """One synthesized beat."""

    audio: np.ndarray  # mono float32 in [-1, 1]
    sample_rate: int
    spans: list[tuple[float, float]]  # (start, end) in seconds, one per word


class Provider(Protocol):
    """What a text-to-speech backend has to offer.

    Word timings are mandatory because animation cues and captions hang off
    them. An API that returns none needs a forced-alignment step in its adapter.
    """

    #: Changing this invalidates cached audio.
    version: str

    def synthesize(self, words: list[Word], voice: str, speed: float) -> Speech: ...


def _kokoro() -> Provider:
    from .kokoro import Kokoro

    return Kokoro()


# Factories, so a provider's (heavy) imports only happen when it is used.
_PROVIDERS: dict[str, Callable[[], Provider]] = {"kokoro": _kokoro}


def get_provider(name: str | None = None) -> Provider:
    name = name or os.environ.get("EXPLAINER_VOICE_PROVIDER") or "kokoro"
    if name not in _PROVIDERS:
        raise ValueError(f"unknown voice provider '{name}' (have: {', '.join(_PROVIDERS)})")
    return _PROVIDERS[name]()


def insert_pauses(speech: Speech, pauses: dict[int, float]) -> Speech:
    """Open up silence after the given words, moving later words along."""
    if not pauses:
        return speech
    parts, spans, cut, shift = [], [], 0, 0.0
    for index, (start, end) in enumerate(speech.spans):
        spans.append((start + shift, end + shift))
        seconds = pauses.get(index)
        if not seconds:
            continue
        # Splice halfway into the gap between the words: both edges are quiet
        # there, so the join does not click.
        following = speech.spans[index + 1][0] if index + 1 < len(speech.spans) else end
        at = int((end + following) / 2 * speech.sample_rate)
        parts += [speech.audio[cut:at], np.zeros(int(seconds * speech.sample_rate), np.float32)]
        cut, shift = at, shift + seconds
    parts.append(speech.audio[cut:])
    return Speech(np.concatenate(parts), speech.sample_rate, spans)


def cue_times(beat: Beat, spans: list[tuple[float, float]], duration: float) -> dict[str, float]:
    """When each cue fires, in seconds from the start of the beat."""
    return {
        name: spans[index][0] if index < len(spans) else duration
        for name, index in beat.cues.items()
    }


def narrate(project: Project) -> dict[str, dict]:
    """Synthesize every beat that changed and write the narration manifest."""
    beats = load_script(project.script)
    folder = project.narration.parent
    folder.mkdir(parents=True, exist_ok=True)
    provider: Provider | None = None
    provider_name = os.environ.get("EXPLAINER_VOICE_PROVIDER") or "kokoro"
    manifest: dict[str, dict] = {}

    for beat in beats:
        # Keyed on what is spoken, not on the cues: moving a cue must not cost a
        # new take (nor subtly change the performance).
        recipe = [provider_name, project.voice, project.speed, [asdict(w) for w in beat.words]]
        key = hashlib.sha256(json.dumps(recipe, ensure_ascii=False).encode()).hexdigest()[:16]
        take, meta = folder / f"{key}.wav", folder / f"{key}.json"
        if take.exists() and meta.exists():
            audio, rate = sf.read(take, dtype="float32")
            spans = [tuple(span) for span in json.loads(meta.read_text())]
            speech = Speech(audio, rate, spans)
        else:
            provider = provider or get_provider(provider_name)
            speech = provider.synthesize(beat.words, project.voice, project.speed)
            sf.write(take, speech.audio, speech.sample_rate, subtype="PCM_16")
            meta.write_text(json.dumps(speech.spans))
            log.info("voiced %s (%.1fs)", beat.id, len(speech.audio) / speech.sample_rate)

        speech = insert_pauses(speech, beat.pauses)
        duration = len(speech.audio) / speech.sample_rate
        wav = folder / f"{beat.id}.wav"
        sf.write(wav, speech.audio, speech.sample_rate, subtype="PCM_16")
        manifest[beat.id] = {
            "scene": beat.scene,
            "wav": wav.name,
            "duration": duration,
            "text": beat.text,
            "words": [
                {"text": word.display, "start": round(start, 3), "end": round(end, 3)}
                for word, (start, end) in zip(beat.words, speech.spans, strict=True)
            ],
            "cues": cue_times(beat, speech.spans, duration),
        }

    project.narration.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    return manifest
