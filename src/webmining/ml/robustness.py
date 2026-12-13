"""Kiểm tra độ bền cho mô hình hướng 4 (Phần 6).

- Chạy lại mô hình với nhãn của từng biến thể trong sensitivity (12 biến thể).
- Chạy lại chỉ với game có ít nhất N review.
- So sánh với cơ sở "chỉ năm" trên cùng một tập test, bằng bootstrap ghép cặp theo game.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from webmining.ml.data import SUCCESS, TARGET


def build_variant_frame(
    features: pd.DataFrame,
    variant_labels: pd.Series,
    total_reviews: pd.Series,
    cut_year: int,
    min_reviews: int = 0,
) -> pd.DataFrame:
    """Bảng huấn luyện cho một biến thể nhãn.

    features:        bảng đặc trưng theo app_id (có cột release_year), mọi game cần dự đoán.
    variant_labels:  nhãn của biến thể, index là app_id, giá trị success / failure / middle.
    total_reviews:   tổng số review của game, index là app_id.
    Chỉ giữ game có nhãn success hoặc failure và có ít nhất `min_reviews` review.
    """
    labels = variant_labels.reindex(features["app_id"].to_numpy())
    reviews = total_reviews.reindex(features["app_id"].to_numpy())
    frame = features.assign(label=labels.to_numpy(), total_reviews=reviews.to_numpy())
    frame = frame[frame["label"].isin(["success", "failure"])]
    frame = frame[frame["total_reviews"] >= min_reviews].copy()
    frame[TARGET] = (frame["label"] == SUCCESS).astype(int)
    frame["split_time"] = np.where(frame["release_year"] < cut_year, "train", "test")
    return frame.reset_index(drop=True)


def paired_auc_difference(
    y_true,
    proba_model,
    proba_base,
    reps: int,
    seed: int,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """AUC(mô hình) − AUC(cơ sở) trên cùng tập test, với khoảng tin cậy bootstrap ghép cặp.

    Mỗi lần bootstrap lấy cùng một tập chỉ số cho cả hai mô hình. Lần nào chỉ còn một lớp thì bỏ.
    Trả về (hiệu gốc, cận dưới, cận trên).
    """
    from sklearn.metrics import roc_auc_score

    y = np.asarray(y_true, dtype=int)
    pm = np.asarray(proba_model, dtype=float)
    pb = np.asarray(proba_base, dtype=float)
    point = roc_auc_score(y, pm) - roc_auc_score(y, pb)
    rng = np.random.default_rng(seed)
    n = len(y)
    diffs = []
    for _ in range(reps):
        idx = rng.integers(0, n, n)
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            continue
        diffs.append(roc_auc_score(yy, pm[idx]) - roc_auc_score(yy, pb[idx]))
    if not diffs:
        return float(point), float("nan"), float("nan")
    lo, hi = np.percentile(diffs, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(point), float(lo), float(hi)
