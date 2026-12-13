"""Đo lường trên tập test: AUC, F1 và độ chính xác, cùng khoảng tin cậy bootstrap."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

METRICS: tuple[str, ...] = ("auc", "f1", "accuracy")


def compute_metrics(y_true, proba, threshold: float = 0.5) -> dict[str, float]:
    """Lớp dương là success (y = 1). F1 và độ chính xác dùng ngưỡng `threshold`."""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(proba, dtype=float)
    pred = (p >= threshold).astype(int)
    auc = roc_auc_score(y, p) if len(np.unique(y)) > 1 else float("nan")
    return {
        "auc": float(auc),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "accuracy": float(accuracy_score(y, pred)),
        "n": int(len(y)),
        "success_rate": float(y.mean()),
    }


def bootstrap_ci(
    y_true,
    proba,
    reps: int,
    seed: int,
    alpha: float = 0.05,
) -> dict[str, tuple[float, float]]:
    """Khoảng tin cậy phân vị bootstrap theo dòng (game) trên tập test.

    Mỗi lần lấy mẫu có hoàn lại `n` dòng. Lần nào chỉ còn một lớp thì bỏ qua.
    """
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(proba, dtype=float)
    rng = np.random.default_rng(seed)
    draws: dict[str, list[float]] = {m: [] for m in METRICS}
    n = len(y)
    for _ in range(reps):
        idx = rng.integers(0, n, n)
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            continue
        values = compute_metrics(yy, p[idx])
        for m in METRICS:
            draws[m].append(values[m])
    result: dict[str, tuple[float, float]] = {}
    for m in METRICS:
        if not draws[m]:
            result[m] = (float("nan"), float("nan"))
            continue
        lo, hi = np.percentile(draws[m], [100 * alpha / 2, 100 * (1 - alpha / 2)])
        result[m] = (float(lo), float(hi))
    return result
