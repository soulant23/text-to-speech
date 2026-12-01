"""Persist crawled stories as JSONL (one JSON object per line)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .crawl import Story


def write_jsonl(
    stories: Iterable[Story | Mapping[str, Any]],
    path: str | Path,
) -> Path:
    """Overwrite ``path`` with the stories; create parent directories as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for story in stories:
            record = story.to_dict() if isinstance(story, Story) else dict(story)
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path
