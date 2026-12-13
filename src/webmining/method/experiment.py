"""Thực nghiệm chính trên tập test (hướng 5, Bước 4): hàm phụ trợ.

Quy tắc đã đặt trước (Bước 0): đề xuất được coi là cải thiện nếu hiệu AUC so với mô hình hướng 4
có khoảng tin cậy bootstrap ghép cặp hoàn toàn dương. Hàm `verdict` áp dụng đúng quy tắc này.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score

from webmining.ml.evaluate import compute_metrics
from webmining.ml.robustness import paired_auc_difference


def subgroup_comparison(
    y_true,
    proba_proposed,
    proba_base,
    mask,
    reps: int,
    seed: int,
) -> dict[str, float]:
    """AUC hai mô hình trên một nhóm con và hiệu ghép cặp với khoảng tin cậy."""
    m = np.asarray(mask, dtype=bool)
    y = np.asarray(y_true)[m]
    pp = np.asarray(proba_proposed)[m]
    pb = np.asarray(proba_base)[m]
    diff, lo, hi = paired_auc_difference(y, pp, pb, reps=reps, seed=seed)
    return {
        "n": int(m.sum()),
        "success_rate": float(y.mean()) if len(y) else float("nan"),
        "auc_proposed": float(roc_auc_score(y, pp)) if len(np.unique(y)) > 1 else float("nan"),
        "auc_base": float(roc_auc_score(y, pb)) if len(np.unique(y)) > 1 else float("nan"),
        "diff": diff,
        "diff_lo": lo,
        "diff_hi": hi,
    }


def verdict(diff_lo: float) -> str:
    """Áp dụng quy tắc đặt trước: cải thiện chỉ khi cận dưới của khoảng tin cậy > 0."""
    if diff_lo != diff_lo:
        return "không xác định"
    return "đạt: cải thiện có ý nghĩa" if diff_lo > 0 else "không đạt: không cải thiện có ý nghĩa"


def metrics_row(name: str, y_true, proba) -> dict[str, float | str]:
    m = compute_metrics(y_true, proba)
    return {"model": name, "auc": m["auc"], "f1": m["f1"], "accuracy": m["accuracy"], "n": m["n"]}
