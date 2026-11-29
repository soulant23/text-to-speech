"""Single-instance VieNeu-TTS engine wrapper for CPU synthesis."""
from __future__ import annotations

import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from vieneu import Vieneu

from .chunking import split_into_chunks
from .text_normalize import normalize

SAMPLE_RATE = 48_000
DEFAULT_VOICE = "Minh Quân"
TEMPERATURE = 0.8
PAUSE_SECONDS = 0.08

# CPU handles roughly one real-time stream; serialize all inference calls.
_infer_lock = threading.Lock()


@lru_cache(maxsize=1)
def get_engine() -> Vieneu:
    """Create the one Vieneu instance on first use, then reuse it."""
    return Vieneu()


def preset_voices() -> list[str]:
    """Return voice IDs usable by ``infer`` (SDK yields ``(label, id)`` pairs)."""
    voices = get_engine().list_preset_voices()
    result: list[str] = []
    for item in voices:
        if isinstance(item, (tuple, list)):
            result.append(str(item[1] if len(item) > 1 else item[0]))
        else:
            result.append(str(item))
    return result


def default_voice(available: list[str] | None = None) -> str:
    voices = preset_voices() if available is None else available
    if DEFAULT_VOICE in voices:
        return DEFAULT_VOICE
    return voices[0] if voices else DEFAULT_VOICE


def _trim_silence(audio: np.ndarray, threshold: float = 1e-3, keep: float = 0.01) -> np.ndarray:
    """Remove leading/trailing silence so chunks join without dead air."""
    loud = np.flatnonzero(np.abs(audio) > threshold)
    if loud.size == 0:
        return audio
    margin = int(keep * SAMPLE_RATE)
    return audio[max(0, loud[0] - margin) : min(len(audio), loud[-1] + margin + 1)]


def synthesize(
    text: str,
    voice: str | None = None,
    temperature: float = TEMPERATURE,
    *,
    chunk: bool = True,
) -> np.ndarray:
    """Normalize, split, synthesize and concatenate into 48 kHz float32 audio."""
    prepared = normalize(text)
    pieces = split_into_chunks(prepared) if chunk else ([prepared] if prepared else [])
    pieces = [piece for piece in pieces if piece.strip()]
    if not pieces:
        return np.zeros(0, dtype=np.float32)

    chosen_voice = voice or default_voice()
    parts: list[np.ndarray] = []
    with _infer_lock:
        tts = get_engine()
        for index, piece in enumerate(pieces):
            audio = np.asarray(
                tts.infer(piece, voice=chosen_voice, temperature=temperature),
                dtype=np.float32,
            )
            if index:
                parts.append(np.zeros(int(PAUSE_SECONDS * SAMPLE_RATE), dtype=np.float32))
            parts.append(_trim_silence(audio))
    return np.concatenate(parts)


def save_wav(audio: np.ndarray, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, audio, SAMPLE_RATE, subtype="PCM_16")
    return path
