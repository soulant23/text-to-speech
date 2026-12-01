"""Fetch Reddit posts via the public ``.json`` listings, then filter locally.

No OAuth or credentials are used. Reddit rate-limits unauthenticated clients,
so every request carries a descriptive User-Agent and retries 429/5xx with
backoff. Use ``REDDIT_USER_AGENT`` to override the default agent.
"""
from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

import requests

BASE_URL = "https://www.reddit.com"
PULLPUSH_URL = "https://api.pullpush.io/reddit/search/submission/"
SOURCES = ("reddit", "pullpush")
VALID_SORTS = ("top", "new", "hot", "rising")
VALID_TIMEFRAMES = ("hour", "day", "week", "month", "year", "all")
_TIMEFRAME_SECONDS = {
    "hour": 3600,
    "day": 86400,
    "week": 7 * 86400,
    "month": 30 * 86400,
    "year": 365 * 86400,
    "all": 0,
}
MAX_PAGE_SIZE = 100  # Reddit's per-request limit
DEFAULT_USER_AGENT = "vietnamese-tts-crawler/0.1.0 (read-only research tool)"
TIMEOUT = (5, 15)
MAX_RETRIES = 3
RETRYABLE_STATUS = (429, 500, 502, 503, 504)

# Defaults from the original Shorts-oriented scratch script.
SHORTS_MIN_SCORE = 500
SHORTS_MIN_CHARS = 300
SHORTS_MAX_CHARS = 1500


class CrawlError(RuntimeError):
    """Reddit was unreachable or returned an unusable response."""


@dataclass(frozen=True)
class Story:
    id: str
    title: str
    content: str
    score: int
    url: str
    subreddit: str
    created_utc: float
    nsfw: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _get_json(
    session: requests.Session,
    url: str,
    params: dict[str, Any],
) -> Mapping[str, Any]:
    headers = {"User-Agent": os.environ.get("REDDIT_USER_AGENT", DEFAULT_USER_AGENT)}
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = session.get(url, params=params, timeout=TIMEOUT, headers=headers)
        except requests.RequestException as exc:
            if attempt == MAX_RETRIES:
                raise CrawlError(f"request failed: {exc}") from exc
            time.sleep(2**attempt)
            continue

        if response.status_code == 200:
            try:
                return response.json()
            except ValueError as exc:
                raise CrawlError("Reddit returned a non-JSON response") from exc

        if response.status_code == 403:
            raise CrawlError(
                f"{url} blocked the request (HTTP 403); from this network the "
                "Reddit public .json endpoint is blocked — try --source pullpush"
            )

        if response.status_code in RETRYABLE_STATUS and attempt < MAX_RETRIES:
            retry_after = response.headers.get("Retry-After", "")
            try:
                delay = float(retry_after) if retry_after else 2**attempt
            except ValueError:
                delay = 2**attempt
            time.sleep(min(delay, 60))
            continue

        raise CrawlError(f"Reddit returned HTTP {response.status_code}")
    raise CrawlError("retries exhausted")  # pragma: no cover


def _timeframe_cutoff(timeframe: str) -> int:
    """Epoch seconds for the start of ``timeframe``; 0 means no cutoff."""
    seconds = _TIMEFRAME_SECONDS[timeframe]
    return int(time.time() - seconds) if seconds else 0


def _to_story(child: Mapping[str, Any]) -> Story | None:
    data = child.get("data") or {}
    if not data.get("id"):
        return None
    permalink = data.get("permalink") or ""
    url = f"{BASE_URL}{permalink}" if permalink else str(data.get("url") or "")
    return Story(
        id=str(data["id"]),
        title=str(data.get("title") or ""),
        content=str(data.get("selftext") or ""),
        score=int(data.get("score") or 0),
        url=url,
        subreddit=str(data.get("subreddit") or ""),
        created_utc=float(data.get("created_utc") or 0),
        nsfw=bool(data.get("over_18")),
    )


def _matches(
    story: Story,
    min_score: int,
    min_chars: int,
    max_chars: int | None,
    exclude_nsfw: bool,
) -> bool:
    if exclude_nsfw and story.nsfw:
        return False
    if story.score < min_score:
        return False
    length = len(story.content)
    if length < min_chars:
        return False
    return max_chars is None or length <= max_chars


def fetch_stories(
    subreddit: str,
    *,
    sort: str = "top",
    timeframe: str = "week",
    limit: int = 25,
    pages: int = 1,
    min_score: int = 0,
    min_chars: int = 0,
    max_chars: int | None = None,
    exclude_nsfw: bool = True,
    source: str = "reddit",
    session: requests.Session | None = None,
) -> list[Story]:
    """Return up to ``limit`` matching posts; filtering happens locally.

    ``source="reddit"`` uses public .json listings; ``pages`` follows ``after``
    fullnames. ``source="pullpush"`` uses the public archive: ``timeframe`` is
    an epoch cutoff, ``pages`` follows ``before`` epochs, and ``sort`` maps to
    ``new`` or score-descending. Archive scores/selftexts are snapshots, not
    live values.
    """
    if sort not in VALID_SORTS:
        raise ValueError(f"sort must be one of {VALID_SORTS}")
    if timeframe not in VALID_TIMEFRAMES:
        raise ValueError(f"timeframe must be one of {VALID_TIMEFRAMES}")
    if limit < 1:
        raise ValueError("limit must be >= 1")
    if pages < 1:
        raise ValueError("pages must be >= 1")
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")

    owns_session = session is None
    session = session or requests.Session()
    url = PULLPUSH_URL if source == "pullpush" else f"{BASE_URL}/r/{subreddit}/{sort}.json"
    stories: list[Story] = []
    fetched = 0
    after = ""
    before = 0
    cutoff = _timeframe_cutoff(timeframe) if source == "pullpush" else 0

    try:
        for _ in range(pages):
            if source == "pullpush":
                params: dict[str, Any] = {
                    "subreddit": subreddit,
                    "size": min(MAX_PAGE_SIZE, limit - fetched),
                    "sort": "desc",
                    "sort_type": "created_utc" if sort == "new" else "score",
                }
                if cutoff:
                    params["after"] = cutoff
                if before:
                    params["before"] = before
            else:
                params = {
                    "limit": min(MAX_PAGE_SIZE, limit - fetched),
                    "raw_json": "1",
                }
                if sort == "top":
                    params["t"] = timeframe
                if after:
                    params["after"] = after

            payload = _get_json(session, url, params)
            next_before = 0
            if source == "pullpush":
                raw = payload.get("data")
                if not isinstance(raw, list):
                    raise CrawlError("PullPush response has no post list")
                rows = [
                    item["data"] if isinstance(item.get("data"), Mapping) else item
                    for item in raw
                    if isinstance(item, Mapping)
                ]
                children = [{"data": row} for row in rows]
                timestamps = [int(float(row.get("created_utc") or 0)) for row in rows]
                timestamps = [value for value in timestamps if value]
                if timestamps:
                    next_before = min(timestamps)
            else:
                listing = (payload.get("data") or {}).get("children") or []
                if not isinstance(listing, Sequence):
                    raise CrawlError("Reddit response has no post listing")
                children = listing
                after = str((payload.get("data") or {}).get("after") or "")

            for child in children:
                story = _to_story(child)
                if story is None:
                    continue
                fetched += 1
                if _matches(story, min_score, min_chars, max_chars, exclude_nsfw):
                    stories.append(story)
                if fetched >= limit:
                    break

            if source == "pullpush":
                if not next_before or fetched >= limit or next_before == before:
                    break
                before = next_before
            elif not after or fetched >= limit:
                break
    finally:
        if owns_session:
            session.close()

    return stories[:limit]


def fetch_reddit_stories(
    subreddit: str,
    timeframe: str = "week",
    limit: int = 15,
) -> list[dict[str, Any]]:
    """Backward-compatible helper returning the original scratch dict shape."""
    stories = fetch_stories(
        subreddit,
        timeframe=timeframe,
        limit=limit,
        min_score=SHORTS_MIN_SCORE,
        min_chars=SHORTS_MIN_CHARS,
        max_chars=SHORTS_MAX_CHARS,
    )
    return [story.to_dict() for story in stories]
