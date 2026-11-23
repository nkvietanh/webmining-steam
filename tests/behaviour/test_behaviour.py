"""Kiểm thử hướng 3 (hành vi người dùng) trên dữ liệu tổng hợp có kết quả biết trước."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from webmining.behaviour.extract import _row
from webmining.behaviour.stats import mann_whitney_effect, ols_success_effect, rank_biserial


def test_rank_biserial_extremes():
    # U = n1*n2 khi mọi giá trị nhóm 1 lớn hơn nhóm 2 -> hiệu ứng = +1
    assert rank_biserial(u=12.0, n1=3, n2=4) == pytest.approx(2 * 12 / 12 - 1)
    assert rank_biserial(u=0.0, n1=3, n2=4) == pytest.approx(-1.0)
    assert rank_biserial(u=6.0, n1=3, n2=4) == pytest.approx(0.0)


def test_mann_whitney_effect_direction():
    a = np.array([5.0, 6.0, 7.0, 8.0])
    b = np.array([1.0, 2.0, 3.0, 4.0])
    res = mann_whitney_effect(a, b)
    assert res["rank_biserial"] == pytest.approx(1.0)
    assert res["median_success"] > res["median_failure"]


def test_ols_recovers_known_effect():
    rng = np.random.default_rng(0)
    n = 4000
    success = rng.integers(0, 2, n)
    year = rng.integers(2015, 2020, n)
    pop = rng.normal(5, 1, n)
    y = 0.4 * success + 0.1 * pop + rng.normal(0, 0.5, n)
    df = pd.DataFrame(
        {
            "y": y,
            "success": success,
            "release_year": year,
            "log_total_reviews": pop,
            "app_id": rng.integers(0, 200, n),
        }
    )
    est = ols_success_effect(df, "y")
    assert est["coef"] == pytest.approx(0.4, abs=0.05)
    assert est["ci_low"] < 0.4 < est["ci_high"]


def test_ols_without_popularity_absorbs_confounding():
    rng = np.random.default_rng(1)
    n = 4000
    pop = rng.normal(5, 1, n)
    # success phụ thuộc độ phổ biến, outcome cũng phụ thuộc độ phổ biến, không có hiệu ứng thật
    success = (pop + rng.normal(0, 1, n) > 5).astype(int)
    y = 0.5 * pop + rng.normal(0, 0.5, n)
    df = pd.DataFrame(
        {
            "y": y,
            "success": success,
            "release_year": rng.integers(2015, 2020, n),
            "log_total_reviews": pop,
            "app_id": rng.integers(0, 200, n),
        }
    )
    controlled = ols_success_effect(df, "y", popularity=True)["coef"]
    uncontrolled = ols_success_effect(df, "y", popularity=False)["coef"]
    assert abs(controlled) < 0.05
    assert uncontrolled > 0.2


def test_row_extracts_behaviour_fields():
    raw = {
        "recommendationid": "42",
        "voted_up": True,
        "votes_up": 7,
        "weighted_vote_score": 0.25,
        "author": {
            "num_reviews": 3,
            "playtime_at_review": 120,
            "playtime_forever": 600,
            "playtime_last_two_weeks": 0,
        },
        "review": "Great [b]game[/b] see https://x.y",
        "timestamp_created": 1700000000,
    }
    row = _row(10, raw)
    assert row["app_id"] == 10 and row["recommendationid"] == "42"
    assert row["votes_up"] == 7 and row["author_num_reviews"] == 3
    assert row["review_words"] == 3  # "Great game see" (đã bỏ BBCode và URL)
    assert row["review_chars"] == len("Great game see")
