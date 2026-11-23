"""Đọc review từ các trang raw (data/raw/reviews/<app_id>/pNNN.json.gz)."""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

import pandas as pd

REVIEW_COLUMNS = [
    "app_id",
    "recommendationid",
    "review",
    "voted_up",
    "votes_up",
    "timestamp_created",
    "language_api",
]


def iter_review_rows(raw_reviews_dir: Path, app_ids: Iterable[int]) -> Iterator[dict[str, Any]]:
    """Duyệt mọi review của các game cho trước. Mỗi dòng là một dict theo REVIEW_COLUMNS."""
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
                yield {
                    "app_id": app_id,
                    "recommendationid": str(r.get("recommendationid")),
                    "review": r.get("review") or "",
                    "voted_up": bool(r.get("voted_up")),
                    "votes_up": int(r.get("votes_up") or 0),
                    "timestamp_created": int(r.get("timestamp_created") or 0),
                    "language_api": r.get("language"),
                }


def to_frame(rows: Iterable[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(list(rows), columns=REVIEW_COLUMNS)


def drop_duplicate_reviews(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Bỏ review trùng recommendationid (có thể trùng ở ranh giới trang). Trả về (df, số bỏ)."""
    before = len(df)
    out = df.drop_duplicates(subset=["recommendationid"], keep="first").reset_index(drop=True)
    return out, before - len(out)
