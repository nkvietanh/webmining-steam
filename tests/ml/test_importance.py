from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from webmining.ml.importance import feature_groups, group_permutation_importance


def _data(n: int = 800, seed: int = 0):
    rng = np.random.default_rng(seed)
    signal = rng.normal(size=n)
    noise1 = rng.normal(size=n)
    genre_a = rng.integers(0, 2, n)
    genre_b = genre_a.copy()  # hai cột thể loại giống hệt nhau, cùng mang tín hiệu
    noise_genre = rng.integers(0, 2, n)
    y = (signal + 0.2 * rng.normal(size=n) + genre_a > 0).astype(int)
    X = pd.DataFrame(
        {
            "signal": signal,
            "noise": noise1,
            "genre_a": genre_a,
            "genre_b": genre_b,
            "genre_noise": noise_genre,
        }
    )
    return X, y


def test_signal_group_ranks_first_and_noise_near_zero() -> None:
    X, y = _data()
    model = LogisticRegression(max_iter=1000).fit(X, y)
    groups = {"signal": ["signal"], "noise": ["noise"]}
    out = group_permutation_importance(model, X, y, groups, n_repeats=10, seed=42)
    assert out.iloc[0]["group"] == "signal"
    noise = out.set_index("group").loc["noise", "auc_drop_mean"]
    assert abs(noise) < 0.01


def test_group_shuffle_counts_correlated_columns_together() -> None:
    X, y = _data()
    model = LogisticRegression(max_iter=1000).fit(X, y)
    groups = {
        "genres_joint": ["genre_a", "genre_b"],
        "genre_noise": ["genre_noise"],
    }
    out = group_permutation_importance(model, X, y, groups, n_repeats=10, seed=42)
    joint = out.set_index("group").loc["genres_joint", "auc_drop_mean"]
    noise = out.set_index("group").loc["genre_noise", "auc_drop_mean"]
    assert joint > noise


def test_output_columns_and_sorting() -> None:
    X, y = _data()
    model = LogisticRegression(max_iter=1000).fit(X, y)
    out = group_permutation_importance(
        model, X, y, {"signal": ["signal"], "noise": ["noise"]}, n_repeats=5, seed=1
    )
    assert list(out.columns) == [
        "group", "n_columns", "baseline_auc", "auc_drop_mean", "auc_drop_std",
    ]
    assert out["auc_drop_mean"].is_monotonic_decreasing


def test_invalid_inputs_raise() -> None:
    X, y = _data()
    model = LogisticRegression(max_iter=1000).fit(X, y)
    with pytest.raises(ValueError):
        group_permutation_importance(model, X, y, {"signal": ["signal"]}, n_repeats=0, seed=1)
    with pytest.raises(ValueError):
        group_permutation_importance(model, X, y, {"empty": []}, n_repeats=2, seed=1)


def test_feature_groups_collapses_genres() -> None:
    cols = ["price_cents", "has_mac", "genre_action", "genre_indie"]
    groups = feature_groups(cols, ("price_cents", "has_mac"))
    assert groups["price_cents"] == ["price_cents"]
    assert groups["genre_* (all genres)"] == ["genre_action", "genre_indie"]
    with pytest.raises(ValueError):
        feature_groups(cols, ("missing_col",))
