from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from webmining.method.cv import cv_history_scores, fold_history, validation_coverage


def _frame(n: int = 240, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    pubs = rng.choice(["A", "B", "C", "D", "E", "F"], n)
    years = rng.integers(2010, 2022, n)
    pub_rate = {"A": 0.9, "B": 0.1, "C": 0.5, "D": 0.8, "E": 0.2, "F": 0.6}
    y = np.array([rng.random() < pub_rate[p] for p in pubs]).astype(int)
    return pd.DataFrame(
        {
            "app_id": np.arange(n),
            "publisher": pubs,
            "release_year": years,
            "y": y,
            "x": rng.normal(size=n),
        }
    )


def test_fold_history_ignores_validation_labels() -> None:
    frame = _frame()
    fit = np.arange(0, 180)
    val = np.arange(180, 240)
    base = fold_history(frame, fit, k=5.0, lag=1)
    flipped = frame.copy()
    flipped.loc[val, "y"] = 1 - flipped.loc[val, "y"]
    after = fold_history(flipped, fit, k=5.0, lag=1)
    assert np.allclose(base["hist_rate"], after["hist_rate"])
    assert (base["hist_n"] == after["hist_n"]).all()


def test_fold_prior_comes_from_fit_rows_only() -> None:
    frame = _frame()
    fit = np.arange(0, 100)
    out = fold_history(frame, fit, k=5.0, lag=1)
    prior = frame["y"].to_numpy()[fit].mean()
    # game không có lịch sử nào trong fit nhận đúng prior của fit
    missing = out["hist_missing"].to_numpy() == 1
    assert np.allclose(out["hist_rate"].to_numpy()[missing], prior)


def test_group_folds_leave_almost_no_history() -> None:
    frame = _frame(n=400)
    group = validation_coverage(frame, "group", k=5.0, lag=1, n_splits=5, seed=0)
    stratified = validation_coverage(frame, "stratified", k=5.0, lag=1, n_splits=5, seed=0)
    assert max(group) < min(stratified)


def test_unknown_splitter_raises() -> None:
    with pytest.raises(ValueError):
        validation_coverage(_frame(), "nope", k=5.0, lag=1, n_splits=3, seed=0)


def test_cv_history_scores_pairs_folds() -> None:
    frame = _frame(n=300, seed=1)
    base_cols = ["x"]

    def build(seed: int):
        return make_pipeline(LogisticRegression(max_iter=500, random_state=seed))

    out = cv_history_scores(frame, base_cols, build, params={}, k=5.0, lag=1,
                            n_splits=4, seed=0)
    assert len(out) == 4
    assert np.allclose(out["diff"], out["auc_with_history"] - out["auc_without_history"])
    assert (out["val_coverage"] >= 0).all() and (out["val_coverage"] <= 1).all()
