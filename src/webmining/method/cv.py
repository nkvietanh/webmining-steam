"""Dò tham số và so sánh có/không có lịch sử nhà phát hành bằng CV trên train (hướng 5, Bước 3).

Quy tắc:
- Lịch sử của mọi dòng trong một fold được tính chỉ từ nhãn của phần huấn luyện của fold đó
  (`fold_history`). Nhãn của fold kiểm định không đi vào đặc trưng của bất kỳ dòng nào.
- Chia fold bằng KFold phân tầng, không GroupKFold theo nhà phát hành: với GroupKFold, mọi game
  cùng nhà phát hành nằm chung một fold, nên lịch sử của fold kiểm định gần như rỗng
  (xem `validation_coverage`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

from webmining.method.history import HISTORY_COLUMNS, history_features


def fold_history(
    frame: pd.DataFrame,
    fit_idx: np.ndarray,
    k: float,
    lag: int,
) -> pd.DataFrame:
    """Đặc trưng lịch sử cho mọi dòng của `frame`, với tham chiếu và prior lấy từ `fit_idx`."""
    ref = np.zeros(len(frame), dtype=bool)
    ref[fit_idx] = True
    prior = float(frame["y"].to_numpy()[fit_idx].mean())
    return history_features(
        frame,
        k=k,
        lag=lag,
        prior=prior,
        reference_mask=pd.Series(ref, index=frame.index),
    )


def validation_coverage(
    frame: pd.DataFrame,
    splitter_name: str,
    k: float,
    lag: int,
    n_splits: int,
    seed: int,
) -> list[float]:
    """Tỷ lệ dòng fold kiểm định có lịch sử, theo từng fold, với một kiểu chia."""
    y = frame["y"].to_numpy()
    if splitter_name == "group":
        groups = frame["publisher"].fillna("").astype(str).str.strip().where(
            lambda s: s != "", "app_" + frame["app_id"].astype(str)
        ).to_numpy()
        splits = GroupKFold(n_splits=n_splits).split(frame, y, groups)
    elif splitter_name == "stratified":
        splits = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed).split(frame, y)
    else:
        raise ValueError(f"Không biết kiểu chia {splitter_name}")
    out = []
    for fit, val in splits:
        hist = fold_history(frame, fit, k, lag)
        out.append(float((hist["hist_missing"].to_numpy()[val] == 0).mean()))
    return out


def cv_history_scores(
    frame: pd.DataFrame,
    base_cols: list[str],
    build,
    params: dict,
    k: float,
    lag: int,
    n_splits: int,
    seed: int,
) -> pd.DataFrame:
    """AUC từng fold của mô hình không có và có lịch sử, cùng siêu tham số.

    build(seed) trả về estimator chưa huấn luyện. Cùng một chia fold cho hai mô hình.
    Cột `diff` là AUC(có lịch sử) − AUC(không có), ghép cặp theo fold.
    """
    X_base = frame[base_cols].astype("float64").to_numpy()
    y = frame["y"].to_numpy()
    splits = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed).split(
        frame, y
    )
    rows = []
    for fold, (fit, val) in enumerate(splits):
        hist = fold_history(frame, fit, k, lag)
        X_hist = np.hstack(
            [X_base, hist[list(HISTORY_COLUMNS)].astype("float64").to_numpy()]
        )

        m0 = build(seed).set_params(**params).fit(X_base[fit], y[fit])
        auc0 = roc_auc_score(y[val], m0.predict_proba(X_base[val])[:, 1])

        m1 = build(seed).set_params(**params).fit(X_hist[fit], y[fit])
        auc1 = roc_auc_score(y[val], m1.predict_proba(X_hist[val])[:, 1])

        rows.append(
            {
                "fold": fold,
                "auc_without_history": float(auc0),
                "auc_with_history": float(auc1),
                "diff": float(auc1 - auc0),
                "val_coverage": float((hist["hist_missing"].to_numpy()[val] == 0).mean()),
            }
        )
    return pd.DataFrame(rows)
