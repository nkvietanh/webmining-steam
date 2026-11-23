"""Thống kê cho hướng 2: log-odds có prior (Monroe và cộng sự, 2008), Holm, số liệu VADER."""

from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import confusion_matrix, roc_auc_score


def logodds_z(
    counts_a: np.ndarray, counts_b: np.ndarray, prior: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Log-odds ratio có prior Dirichlet và z-score, cho từng từ.

    Dương nghĩa là từ dùng nhiều hơn ở nhóm A. Prior lấy từ toàn bộ corpus,
    nên các từ hiếm không tạo z lớn giả.
    Trả về (log_odds, z).
    """
    counts_a = np.asarray(counts_a, dtype=float)
    counts_b = np.asarray(counts_b, dtype=float)
    prior = np.asarray(prior, dtype=float)
    alpha0 = prior.sum()
    na, nb = counts_a.sum(), counts_b.sum()
    la = np.log((counts_a + prior) / (na + alpha0 - counts_a - prior))
    lb = np.log((counts_b + prior) / (nb + alpha0 - counts_b - prior))
    delta = la - lb
    variance = 1.0 / (counts_a + prior) + 1.0 / (counts_b + prior)
    return delta, delta / np.sqrt(variance)


def holm_adjust(pvalues: list[float]) -> list[float]:
    """Hiệu chỉnh Holm. Giữ thứ tự đầu vào."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        value = min(1.0, (m - rank) * pvalues[idx])
        running = max(running, value)
        adjusted[idx] = running
    return adjusted


def vader_metrics(compound: np.ndarray, voted_up: np.ndarray, threshold: float) -> dict:
    """Đối chiếu điểm VADER với khuyến nghị (voted_up). Trả về AUC, độ chính xác, ma trận."""
    compound = np.asarray(compound, dtype=float)
    y = np.asarray(voted_up, dtype=int)
    pred = (compound >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    n = len(y)
    accuracy = (tp + tn) / n if n else math.nan
    auc = roc_auc_score(y, compound) if len(set(y.tolist())) == 2 else math.nan
    base = max(y.mean(), 1 - y.mean()) if n else math.nan
    return {
        "n": int(n),
        "auc": float(auc),
        "accuracy": float(accuracy),
        "baseline_majority": float(base),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "precision_positive": float(tp / (tp + fp)) if (tp + fp) else math.nan,
        "recall_positive": float(tp / (tp + fn)) if (tp + fn) else math.nan,
    }
