"""Kiểm thử kiểm tra độ nhạy: biến thể nhãn, so khớp theo tầng, hoán vị."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from webmining.behaviour.matching import game_bootstrap_ci, make_strata, matched_difference
from webmining.network.outcomes import compute_labels
from webmining.sensitivity.permutation import permutation_pvalue
from webmining.sensitivity.variants import label_variants


def test_twelve_variants_with_one_default():
    vs = label_variants()
    assert len(vs) == 12
    assert len({v["id"] for v in vs}) == 12
    assert sum(v["is_default"] for v in vs) == 1


def test_conflict_rule_cannot_change_labels():
    """Hai điều kiện không thể cùng đúng nên quy tắc ưu tiên không ảnh hưởng nhãn.

    pct ≤ 0,25 và pct ≥ 0,75 loại trừ nhau; Wilson luôn ≤ tỷ lệ positive < 0,50 khi failure.
    """
    rng = np.random.default_rng(3)
    n = 500
    total = rng.integers(30, 3000, n)
    positive = np.array([rng.integers(0, t + 1) for t in total])
    frame = pd.DataFrame(
        {
            "app_id": np.arange(n),
            "release_date": ["2020-06-01"] * n,
            "total_reviews": total,
            "total_positive": positive,
        }
    )
    fail_first = compute_labels(frame, min_reviews=30, conflict="failure")["label"]
    succ_first = compute_labels(frame, min_reviews=30, conflict="success")["label"]
    assert fail_first.equals(succ_first)


def test_rank_population_eligible_uses_all_games():
    rows = [(f"g{i}", "2021-01-01", i, i) for i in range(1, 11)]
    frame = pd.DataFrame(
        rows, columns=["app_id", "release_date", "total_reviews", "total_positive"]
    )
    lab = compute_labels(frame, min_reviews=5, rank_population="eligible")
    # Dưới 5 review vẫn được xếp hạng trong quần thể "eligible" nhưng không được gán nhãn.
    assert lab.loc[lab["total_reviews"] < 5, "popularity_pct"].notna().all()
    assert (lab.loc[lab["total_reviews"] < 5, "label"] == "unlabelled").all()


def test_invalid_options_raise():
    frame = pd.DataFrame(
        {"app_id": [1], "release_date": ["2020-01-01"], "total_reviews": [1], "total_positive": [1]}
    )
    with pytest.raises(ValueError):
        compute_labels(frame, rank_population="nope")
    with pytest.raises(ValueError):
        compute_labels(frame, conflict="both")


def _matched_frame(effect: float, n_games: int = 400, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for g in range(n_games):
        year = rng.integers(2015, 2019)
        pop = rng.normal(5, 1)
        succ = int(pop + rng.normal(0, 1) > 5)
        for _ in range(rng.integers(3, 8)):
            rows.append(
                {
                    "app_id": g,
                    "release_year": float(year),
                    "log_total_reviews": pop,
                    "success": succ,
                    "y": effect * succ + rng.normal(0, 1),
                }
            )
    return pd.DataFrame(rows)


def test_matched_difference_recovers_effect_within_strata():
    df = _matched_frame(effect=0.5)
    res = matched_difference(df, "y")
    assert res["diff"] == pytest.approx(0.5, abs=0.15)
    assert res["strata_used"] > 5


def test_matched_difference_ignores_popularity_confounding():
    # Hiệu ứng thật = 0, nhưng success phụ thuộc độ phổ biến và y cũng phụ thuộc độ phổ biến.
    rng = np.random.default_rng(1)
    n = 6000
    pop = rng.normal(5, 1, n)
    success = (pop + rng.normal(0, 1, n) > 5).astype(int)
    df = pd.DataFrame(
        {
            "app_id": np.arange(n),
            "release_year": rng.integers(2015, 2019, n).astype(float),
            "log_total_reviews": pop,
            "success": success,
            "y": 0.8 * pop + rng.normal(0, 1, n),
        }
    )
    raw = df.loc[df.success == 1, "y"].mean() - df.loc[df.success == 0, "y"].mean()
    matched = matched_difference(df, "y")["diff"]
    assert raw > 0.5
    assert abs(matched) < 0.1


def test_game_bootstrap_ci_contains_estimate():
    df = _matched_frame(effect=0.5, n_games=300)
    lo, hi = game_bootstrap_ci(df, "y", B=100, seed=0)
    est = matched_difference(df, "y")["diff"]
    assert lo < est < hi


def test_make_strata_marks_missing_year():
    df = pd.DataFrame(
        {
            "release_year": [2020.0, np.nan, 2021.0, 2020.0],
            "log_total_reviews": [1.0, 2.0, 3.0, 4.0],
        }
    )
    s = make_strata(df, n_bins=2)
    assert s[1] == -1 and s[0] >= 0


def test_cluster_spread_and_permutation():
    rng = np.random.default_rng(0)
    rows = []
    for g in range(800):
        comm = 1 if g < 400 else 2
        year = 2019 + (g % 3)
        # Cụm 2 có tỷ lệ success cao hơn hẳn: hiệu ứng thật.
        succ = rng.random() < (0.5 if comm == 2 else 0.1)
        rows.append(
            {
                "app_id": g,
                "community": comm,
                "label": "success" if succ else "failure",
                "release_year": float(year),
            }
        )
    labels = pd.DataFrame(rows)
    assigned = labels[["app_id", "community"]]
    res = permutation_pvalue(assigned, labels, B=200, seed=0, min_labelled=50)
    assert res["observed_spread"] > 0.3
    assert res["p_perm"] < 0.05
