"""CLI entry point: ``python -m crawl_app.cli TIFU --output outputs/tifu.jsonl``.

When Reddit blocks public JSON, use ``--source pullpush`` for archived posts.
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence

from .crawl import (
    SHORTS_MAX_CHARS,
    SHORTS_MIN_CHARS,
    SHORTS_MIN_SCORE,
    SOURCES,
    VALID_SORTS,
    VALID_TIMEFRAMES,
    CrawlError,
    fetch_stories,
)
from .storage import write_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawl Reddit posts into JSONL (Reddit public .json or PullPush archive)."
    )
    parser.add_argument("subreddit", help="subreddit name, e.g. TIFU")
    parser.add_argument(
        "--source",
        choices=SOURCES,
        default="reddit",
        help="reddit public .json (default) or the pullpush archive",
    )
    parser.add_argument("--sort", choices=VALID_SORTS, default="top")
    parser.add_argument(
        "--timeframe",
        choices=VALID_TIMEFRAMES,
        default=None,
        help="default: week for reddit, all for pullpush",
    )
    parser.add_argument("--limit", type=int, default=15, help="posts to collect (default: 15)")
    parser.add_argument("--pages", type=int, default=1, help="listing pages to follow (default: 1)")
    parser.add_argument(
        "--min-score",
        type=int,
        default=None,
        help=f"minimum upvotes (default: {SHORTS_MIN_SCORE} for reddit, 0 for pullpush)",
    )
    parser.add_argument(
        "--min-chars",
        type=int,
        default=None,
        help=f"minimum selftext length (default: {SHORTS_MIN_CHARS} for reddit, 0 for pullpush)",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=None,
        help=(
            "maximum selftext length; 0 disables "
            f"(default: {SHORTS_MAX_CHARS} for reddit, none for pullpush)"
        ),
    )
    parser.add_argument(
        "--include-nsfw", action="store_true", help="do not skip NSFW posts"
    )
    parser.add_argument("--output", default="outputs/reddit.jsonl", help="JSONL output path")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    archived = args.source == "pullpush"
    timeframe = args.timeframe or ("all" if archived else "week")
    default_score, default_min, default_max = (
        (0, 0, None)
        if archived
        else (SHORTS_MIN_SCORE, SHORTS_MIN_CHARS, SHORTS_MAX_CHARS)
    )
    try:
        stories = fetch_stories(
            args.subreddit,
            source=args.source,
            sort=args.sort,
            timeframe=timeframe,
            limit=args.limit,
            pages=args.pages,
            min_score=default_score if args.min_score is None else args.min_score,
            min_chars=default_min if args.min_chars is None else args.min_chars,
            max_chars=default_max if args.max_chars is None else (args.max_chars or None),
            exclude_nsfw=not args.include_nsfw,
        )
    except (CrawlError, ValueError) as exc:
        print(f"Crawl failed: {exc}")
        return 1

    path = write_jsonl(stories, args.output)
    print(f"{len(stories)} stories -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
