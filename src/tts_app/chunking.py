"""Split text into sentence-sized chunks for predictable CPU synthesis."""
from __future__ import annotations

import re

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?;])\s+|\n+")
_MIN_CHARS = 24
_MAX_CHARS = 180


def _find_break(text: str, max_chars: int) -> int:
    """Pick a natural cut point within ``max_chars`` characters."""
    window = text[:max_chars]
    for separator in (",", ":", ";", " "):
        index = window.rfind(separator)
        if index > max_chars // 2:
            return index + 1
    return max_chars


def split_into_chunks(text: str, max_chars: int = _MAX_CHARS) -> list[str]:
    """Split on sentence boundaries, then merge very short fragments."""
    text = text.strip()
    if not text:
        return []

    pieces: list[str] = []
    for sentence in _SENTENCE_BOUNDARY.split(text):
        sentence = sentence.strip()
        while len(sentence) > max_chars:
            cut = _find_break(sentence, max_chars)
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            pieces.append(sentence)

    chunks: list[str] = []
    for piece in pieces:
        if chunks and len(piece) < _MIN_CHARS:
            if len(chunks[-1]) + len(piece) + 1 <= max_chars:
                chunks[-1] = f"{chunks[-1]} {piece}"
                continue
        chunks.append(piece)
    return chunks
