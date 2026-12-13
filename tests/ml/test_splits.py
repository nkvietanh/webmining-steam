from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from webmining.ml.splits import (
    group_folds,
    group_key,
    split_summary,
    suggest_cut_year,
    time_split,
)


def _frame(n_per_year: int = 600) -> pd.DataFrame:
    rows = []
    app = 0
    for year in (2019, 2020, 2021, 2022):
        for i in range(n_per_year):
            app += 1
            rows.append(
                {
                    "app_id": app,
                    "release_year": year,
                    "label": "success" if i % 2 == 0 else "failure",
                    "publisher": f"P{app % 7}",
                }
            )
    return pd.DataFrame(rows)


def test_time_split_is_disjoint_and_complete() -> None:
    frame = _frame()
    train, test = time_split(frame, 2021)
    assert not (train & test).any()
    assert (train | test).all()
    assert frame.loc[train, "release_year"].max() < 2021
    assert frame.loc[test, "release_year"].min() >= 2021


def test_suggest_cut_year_picks_half_split() -> None:
    frame = _frame()
    # test gần 50%: cắt 2021 cho test = 1200/2400 = 50%
    assert suggest_cut_year(frame, min_per_class=100) == 2021


def test_suggest_cut_year_raises_when_impossible() -> None:
    frame = _frame(n_per_year=10)
    with pytest.raises(ValueError):
        suggest_cut_year(frame, min_per_class=500)


def test_empty_publisher_is_own_group() -> None:
    frame = pd.DataFrame(
        {"app_id": [1, 2, 3], "publisher": ["Acme", "", None], "release_year": [2020] * 3,
         "label": ["success"] * 3}
    )
    keys = group_key(frame).tolist()
    assert keys[0] == "Acme"
    assert keys[1] == "app_2"
    assert keys[2] == "app_3"


def test_group_folds_keep_publishers_together() -> None:
    frame = _frame()
    groups = group_key(frame).to_numpy()
    for train_idx, test_idx in group_folds(frame, n_splits=5):
        assert not set(groups[train_idx]) & set(groups[test_idx])
        assert len(train_idx) + len(test_idx) == len(frame)


def test_split_summary_counts_and_rate() -> None:
    frame = pd.DataFrame({"label": ["success", "failure", "success", "failure"]})
    summary = split_summary(
        frame, {"tất cả": pd.Series(True, index=frame.index)}
    ).set_index("tập")
    assert summary.loc["tất cả", "số game"] == 4
    assert summary.loc["tất cả", "tỷ lệ success"] == pytest.approx(0.5)
    assert np.isnan(
        split_summary(frame, {"rỗng": pd.Series(False, index=frame.index)})
        .set_index("tập").loc["rỗng", "tỷ lệ success"]
    )
