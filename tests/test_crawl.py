"""Offline crawler tests: no Reddit network calls."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from crawl_app.crawl import (
    PULLPUSH_URL,
    CrawlError,
    Story,
    fetch_reddit_stories,
    fetch_stories,
)
from crawl_app.storage import write_jsonl


def post(post_id: str, *, score: int = 1000, text: str = "x" * 400, nsfw: bool = False) -> dict:
    return {
        "kind": "t3",
        "data": {
            "id": post_id,
            "title": f"Title {post_id}",
            "selftext": text,
            "score": score,
            "permalink": f"/r/TIFU/comments/{post_id}/story/",
            "subreddit": "TIFU",
            "created_utc": 1700000000,
            "over_18": nsfw,
        },
    }


class FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None, headers: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}

    def json(self) -> dict:
        return self._payload


class FakeSession:
    def __init__(self, *responses: FakeResponse):
        self.responses = list(responses)
        self.calls: list[tuple[str, dict, dict]] = []

    def get(self, url: str, params: dict, timeout: tuple, headers: dict) -> FakeResponse:
        self.calls.append((url, params, headers))
        return self.responses.pop(0)

    def close(self) -> None:
        pass


class FetchStoriesTest(unittest.TestCase):
    def test_filters_and_maps_fields(self):
        session = FakeSession(
            FakeResponse(
                200,
                {
                    "data": {
                        "children": [
                            post("good"),
                            post("low", score=10),
                            post("nsfw", nsfw=True),
                            post("short", text="too short"),
                        ],
                        "after": None,
                    }
                },
            )
        )
        stories = fetch_stories(
            "TIFU", session=session, min_score=500, min_chars=300, max_chars=1500
        )
        self.assertEqual([story.id for story in stories], ["good"])
        self.assertEqual(stories[0].content, "x" * 400)
        self.assertEqual(stories[0].url, "https://www.reddit.com/r/TIFU/comments/good/story/")
        self.assertEqual(session.calls[0][0], "https://www.reddit.com/r/TIFU/top.json")
        self.assertEqual(session.calls[0][1]["t"], "week")
        self.assertTrue(session.calls[0][2]["User-Agent"])

    def test_pagination_follows_after(self):
        session = FakeSession(
            FakeResponse(200, {"data": {"children": [post("a")], "after": "t3_next"}}),
            FakeResponse(200, {"data": {"children": [post("b")], "after": None}}),
        )
        stories = fetch_stories("TIFU", limit=2, pages=2, session=session)
        self.assertEqual([story.id for story in stories], ["a", "b"])
        self.assertEqual(session.calls[1][1]["after"], "t3_next")

    def test_retries_rate_limit_then_succeeds(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "0"}),
            FakeResponse(200, {"data": {"children": [post("ok")], "after": None}}),
        )
        with patch("crawl_app.crawl.time.sleep") as sleep:
            stories = fetch_stories("TIFU", session=session)
        self.assertEqual([story.id for story in stories], ["ok"])
        sleep.assert_called_once()

    def test_http_error_raises_crawl_error(self):
        session = FakeSession(FakeResponse(403))
        with self.assertRaises(CrawlError):
            fetch_stories("TIFU", session=session)

    def test_legacy_helper_keeps_original_filters(self):
        session = FakeSession(
            FakeResponse(
                200,
                {
                    "data": {
                        "children": [post("good"), post("low", score=499)],
                        "after": None,
                    }
                },
            )
        )
        with patch("crawl_app.crawl.requests.Session", return_value=session):
            rows = fetch_reddit_stories("TIFU", timeframe="month", limit=10)
        self.assertEqual([row["title"] for row in rows], ["Title good"])
        self.assertIn("content", rows[0])


class PullPushTest(unittest.TestCase):
    def test_maps_archive_rows_and_builds_query(self):
        session = FakeSession(
            FakeResponse(
                200, {"data": [post("good", score=900), post("low", score=10)], "error": None}
            )
        )
        with patch("crawl_app.crawl.time.time", return_value=1_800_000_000):
            stories = fetch_stories(
                "TIFU", source="pullpush", timeframe="week", limit=5,
                min_score=500, session=session,
            )
        self.assertEqual([story.id for story in stories], ["good"])
        self.assertEqual(session.calls[0][0], PULLPUSH_URL)
        params = session.calls[0][1]
        self.assertEqual(params["subreddit"], "TIFU")
        self.assertEqual(params["sort_type"], "score")
        self.assertEqual(params["after"], 1_800_000_000 - 7 * 86400)

    def test_pagination_follows_before_epoch(self):
        newer, older = post("a"), post("b")
        newer["data"]["created_utc"] = 1000
        older["data"]["created_utc"] = 900
        session = FakeSession(
            FakeResponse(200, {"data": [newer]}),
            FakeResponse(200, {"data": [older]}),
        )
        stories = fetch_stories(
            "TIFU", source="pullpush", timeframe="all", limit=2, pages=2, session=session
        )
        self.assertEqual([story.id for story in stories], ["a", "b"])
        self.assertEqual(session.calls[1][1]["before"], 1000)

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            fetch_stories("TIFU", source="unknown")


class WriteJsonlTest(unittest.TestCase):
    def test_writes_one_json_object_per_line(self):
        stories = [Story("1", "T", "C", 5, "u", "TIFU", 0.0, False)]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_jsonl(stories, Path(tmp) / "nested" / "stories.jsonl")
            lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["id"], "1")


if __name__ == "__main__":
    unittest.main()
