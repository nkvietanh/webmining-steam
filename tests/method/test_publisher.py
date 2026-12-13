from __future__ import annotations

import pandas as pd

from webmining.method.publisher import normalize_publisher, publisher_stats


def test_normalize_collapses_case_and_spaces() -> None:
    assert normalize_publisher("  Devolver   Digital ") == "devolver digital"
    assert normalize_publisher("devolver digital") == "devolver digital"


def test_normalize_missing_is_empty() -> None:
    assert normalize_publisher(None) == ""
    assert normalize_publisher(float("nan")) == ""
    assert normalize_publisher("") == ""


def test_publisher_stats_counts() -> None:
    frame = pd.DataFrame(
        {
            "publisher": ["Acme", "acme ", "Beta", "", None],
            "split_time": ["train", "test", "train", "test", "test"],
            "release_year": [2020, 2023, 2020, 2023, 2023],
        }
    )
    s = publisher_stats(frame)
    assert s["raw_distinct_publishers"] == 3  # "Acme", "acme ", "Beta"
    assert s["normalized_distinct_publishers"] == 2  # "acme", "beta"
    assert s["games_without_publisher"] == 2
    assert s["test_games"] == 3
    assert s["test_games_with_publisher"] == 1
    assert s["test_games_publisher_seen_in_train"] == 1
