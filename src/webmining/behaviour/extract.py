"""Đọc các trường hành vi của review từ trang raw (data/raw/reviews)."""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import pandas as pd

from webmining.text.clean import clean_text

BEHAVIOUR_COLUMNS = [
    "app_id",
    "recommendationid",
    "voted_up",
    "votes_up",
    "votes_funny",
    "weighted_vote_score",
    "comment_count",
    "steam_purchase",
    "received_for_free",
    "written_during_early_access",
    "primarily_steam_deck",
    "refunded",
    "author_num_reviews",
    "playtime_at_review",
    "playtime_forever",
    "playtime_last_two_weeks",
    "timestamp_created",
    "review_chars",
    "review_words",
]


def _row(app_id: int, r: dict[str, Any]) -> dict[str, Any]:
    author = r.get("author") or {}
    text = clean_text(r.get("review"))
    return {
        "app_id": app_id,
        "recommendationid": str(r.get("recommendationid")),
        "voted_up": bool(r.get("voted_up")),
        "votes_up": int(r.get("votes_up") or 0),
        "votes_funny": int(r.get("votes_funny") or 0),
        "weighted_vote_score": float(r.get("weighted_vote_score") or 0.0),
        "comment_count": int(r.get("comment_count") or 0),
        "steam_purchase": bool(r.get("steam_purchase")),
        "received_for_free": bool(r.get("received_for_free")),
        "written_during_early_access": bool(r.get("written_during_early_access")),
        "primarily_steam_deck": bool(r.get("primarily_steam_deck")),
        "refunded": bool(r.get("refunded")),
        "author_num_reviews": author.get("num_reviews"),
        "playtime_at_review": author.get("playtime_at_review"),
        "playtime_forever": author.get("playtime_forever"),
        "playtime_last_two_weeks": author.get("playtime_last_two_weeks"),
        "timestamp_created": int(r.get("timestamp_created") or 0),
        "review_chars": len(text),
        "review_words": len(text.split()),
    }


def iter_behaviour_rows(raw_reviews_dir: Path, app_ids: Iterable[int]) -> Iterator[dict[str, Any]]:
    wanted = {int(a) for a in app_ids}
    for app_dir in sorted(raw_reviews_dir.iterdir()):
        if not app_dir.is_dir() or not app_dir.name.isdigit():
            continue
        app_id = int(app_dir.name)
        if app_id not in wanted:
            continue
        for page in sorted(app_dir.glob("p*.json.gz")):
            with gzip.open(page, "rt", encoding="utf-8") as fh:
                data = json.load(fh)
            for r in data.get("reviews") or []:
                yield _row(app_id, r)


def to_frame(rows: Iterable[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(list(rows), columns=BEHAVIOUR_COLUMNS)
