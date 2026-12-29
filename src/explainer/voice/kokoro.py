"""Kokoro-82M: a local, Apache-2.0 voice that runs faster than real time on CPU.

Pipeline: words -> misaki (context-aware phonemes) -> Kokoro via ONNX -> audio
plus the duration of every phoneme, which is folded back into word timings.
"""

from __future__ import annotations

import numpy as np
from huggingface_hub import hf_hub_download
from huggingface_hub.errors import LocalEntryNotFoundError
from kokoro_onnx import Kokoro as KokoroOnnx
from kokoro_onnx.session import create_session
from kokoro_onnx.tokenizer import Tokenizer
from misaki import en
from misaki.espeak import EspeakFallback

from ..script import ScriptError, Word
from . import Speech

# This export exposes phoneme durations; the plain `...-ONNX` one does not.
_REPO = "onnx-community/Kokoro-82M-v1.0-ONNX-timestamped"
# Pinned, so that rebuilding an old video gives the same voice and the same timing.
_REVISION = "dd4401a9add81ac692d20e240d22ec9dda82cc29"
# Past ~400 phonemes the model starts to rush (see VOICES.md on the model card).
_MAX_PHONEMES = 400


def _fetch(name: str) -> str:
    """A model file, from the local cache when possible so that work continues offline."""
    try:
        return hf_hub_download(_REPO, name, revision=_REVISION, local_files_only=True)
    except LocalEntryNotFoundError:
        return hf_hub_download(_REPO, name, revision=_REVISION)


class _TimedKokoro(KokoroOnnx):
    """kokoro-onnx, adapted to how this export reports durations."""

    def __init__(self, session) -> None:
        # The parent insists on one bundled file with every voice. We fetch
        # voices one by one, so set up only what `create_timed` relies on.
        self.sess = session
        self.tokenizer = Tokenizer()
        self.has_timings = True

    def _infer(self, tokens, style, speed):
        inputs = {
            "input_ids": np.array([[0, *tokens, 0]], dtype=np.int64),
            "style": np.asarray(style, dtype=np.float32).reshape(1, -1),
            "speed": np.array([speed], dtype=np.float32),
        }
        audio, durations = self.sess.run(["waveform", "durations"], inputs)
        # The graph rounds each duration to whole frames (at least one) before
        # generating audio but returns the raw floats. Repeating the rounding is
        # what makes the timings exact rather than slowly drifting.
        frames = np.maximum(np.round(durations.ravel()), 1).astype(np.int64)
        return audio.ravel(), frames


class Kokoro:
    version = "kokoro-v1.0"

    def __init__(self) -> None:
        self._model = _TimedKokoro(create_session(_fetch("onnx/model.onnx")))
        self._g2p: dict[bool, en.G2P] = {}

    def _phonemizer(self, british: bool) -> en.G2P:
        if british not in self._g2p:
            fallback = EspeakFallback(british=british)
            self._g2p[british] = en.G2P(trf=False, british=british, fallback=fallback)
        return self._g2p[british]

    def _voice(self, name: str) -> np.ndarray:
        return np.fromfile(_fetch(f"voices/{name}.bin"), dtype=np.float32).reshape(-1, 1, 256)

    def phonemize(self, words: list[Word], british: bool = False) -> tuple[str, list[int]]:
        """Phonemes for a beat, and the index of the word each one belongs to.

        The whole beat goes through at once because pronunciation depends on
        context ("read", "lead", "the" before a vowel).
        """
        source, owners = "", []
        for index, word in enumerate(words):
            spoken = word.spoken + " "
            source += spoken
            owners += [index] * len(spoken)

        phonemes, owner_of = "", []
        position = 0
        _, tokens = self._phonemizer(british)(source.rstrip())
        for token in tokens:
            position = source.find(token.text, position)
            if position < 0:
                raise ScriptError(f"cannot track '{token.text}' in the narration; spell it out")
            owner = owners[position]
            position += len(token.text)
            sound = (token.phonemes or "") + (" " if token.whitespace else "")
            phonemes += sound
            owner_of += [owner] * len(sound)
        return self._apply_ipa(words, phonemes, owner_of)

    @staticmethod
    def _apply_ipa(words: list[Word], phonemes: str, owner_of: list[int]) -> tuple[str, list[int]]:
        """Swap in the author's IPA, keeping the word's own punctuation."""
        for index, word in enumerate(words):
            if word.ipa is None:
                continue
            spoken = [i for i, o in enumerate(owner_of) if o == index and phonemes[i].isalpha()]
            if not spoken:
                raise ScriptError(f"cannot place the pronunciation of '{word.display}'")
            first, last = spoken[0], spoken[-1] + 1
            phonemes = phonemes[:first] + word.ipa + phonemes[last:]
            owner_of = owner_of[:first] + [index] * len(word.ipa) + owner_of[last:]
        return phonemes, owner_of

    def synthesize(self, words: list[Word], voice: str, speed: float) -> Speech:
        phonemes, owner_of = self.phonemize(words, british=voice.startswith("b"))

        style = self._voice(voice)
        vocab = self._model.tokenizer.vocab
        # Drop what the model cannot say *here*, so phonemes and timings stay 1:1.
        kept = [(p, o) for p, o in zip(phonemes, owner_of, strict=True) if p in vocab]
        phonemes, owner_of = "".join(p for p, _ in kept), [o for _, o in kept]
        if len(phonemes) > _MAX_PHONEMES:
            raise ScriptError(
                f"beat is too long to read naturally ({len(phonemes)} phonemes, max "
                f"{_MAX_PHONEMES}); split it: “{' '.join(w.display for w in words[:8])}…”"
            )

        audio, rate, timings = self._model.create_timed(phonemes, style, speed, is_phonemes=True)
        if len(timings) != len(owner_of):
            raise RuntimeError("phoneme timings do not line up with the text")

        spans: list[tuple[float, float] | None] = [None] * len(words)
        for timing, owner in zip(timings, owner_of, strict=True):
            # Spaces and punctuation carry the pause, not the word.
            if not timing.phoneme.isalpha():
                continue
            start, _ = spans[owner] or (timing.start, 0.0)
            spans[owner] = (start, timing.end)
        return Speech(audio.astype(np.float32), rate, _fill(spans, len(audio) / rate))


def _fill(spans: list[tuple[float, float] | None], duration: float) -> list[tuple[float, float]]:
    """Give silent words (a lone dash) the moment between their neighbours."""
    filled, last = [], 0.0
    for index, span in enumerate(spans):
        if span is None:
            later = next((s for s in spans[index:] if s), (duration, duration))
            span = (last, later[0])
        filled.append((float(span[0]), float(span[1])))
        last = span[1]
    return filled
