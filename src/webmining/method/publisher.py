"""Chuẩn hóa tên nhà phát hành và thống kê độ phủ (hướng 5, Bước 1)."""

from __future__ import annotations

import re

import pandas as pd

_SPACE = re.compile(r"\s+")


def normalize_publisher(name: object) -> str:
    """Chuỗi rỗng nếu thiếu. Gộp khoảng trắng thừa, bỏ đầu cuối, đổi về chữ thường."""
    if name is None or (isinstance(name, float) and name != name):
        return ""
    text = _SPACE.sub(" ", str(name)).strip().lower()
    return text


def publisher_stats(frame: pd.DataFrame) -> dict[str, int]:
    """Số liệu về nhà phát hành trước và sau chuẩn hóa, và độ phủ lịch sử ở tập test.

    frame cần có: publisher, release_year, split_time (train/test).
    """
    raw = frame["publisher"].map(lambda x: "" if x is None or x != x else str(x).strip())
    norm = frame["publisher"].map(normalize_publisher)
    train = frame["split_time"] == "train"
    test = ~train
    seen_train = set(norm[train & (norm != "")])
    test_known = norm[test & (norm != "")]
    return {
        "games": int(len(frame)),
        "raw_distinct_publishers": int(raw[raw != ""].nunique()),
        "normalized_distinct_publishers": int(norm[norm != ""].nunique()),
        "games_without_publisher": int((norm == "").sum()),
        "test_games": int(test.sum()),
        "test_games_with_publisher": int(len(test_known)),
        "test_games_publisher_seen_in_train": int(test_known.isin(seen_train).sum()),
    }
