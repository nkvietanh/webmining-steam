"""So khớp theo tầng (stratified matching) cho hướng 3.

Đối tượng ước lượng: chênh lệch giữa review success và failure TRONG CÙNG tầng,
trong đó tầng = năm phát hành × decile của log(tổng review của game).
Đây là so sánh "trong cùng mức phổ biến", không phải hiệu ứng tổng thể.

Khoảng tin cậy: bootstrap theo game (resample game có hoàn lại), vì review cùng game không độc lập.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_strata(df: pd.DataFrame, n_bins: int = 10) -> np.ndarray:
    """Mã tầng = (năm phát hành, decile log tổng review). Thiếu năm hoặc tổng review nhận -1."""
    year = df["release_year"].to_numpy(dtype=float)
    pop = df["log_total_reviews"].to_numpy(dtype=float)
    if np.all(np.isnan(pop)):
        return np.full(len(df), -1, dtype=np.int64)
    edges = np.nanquantile(pop, np.linspace(0, 1, n_bins + 1)[1:-1])
    decile = np.searchsorted(edges, pop, side="right")
    years = np.unique(year[~np.isnan(year)])
    year_idx = np.searchsorted(years, year)
    codes = year_idx * n_bins + decile
    codes = np.where(np.isnan(year) | np.isnan(pop), -1, codes)
    return codes.astype(np.int64)


def _weighted_stratified_diff(
    strata: np.ndarray, success: np.ndarray, y: np.ndarray, w: np.ndarray
) -> tuple[float, int]:
    """Chênh lệch trung bình có trọng số giữa success và failure trong các tầng có đủ hai nhóm.

    Trọng số của tầng = tổng trọng số review trong tầng. Trả về (diff, số tầng dùng).
    """
    valid = strata >= 0
    strata, success, y, w = strata[valid], success[valid], y[valid], w[valid]
    n_strata = int(strata.max()) + 1 if strata.size else 0
    idx = strata * 2 + success
    sw = np.bincount(idx, weights=w, minlength=2 * n_strata)
    swy = np.bincount(idx, weights=w * y, minlength=2 * n_strata)
    sw = sw.reshape(n_strata, 2)
    swy = swy.reshape(n_strata, 2)
    ok = (sw[:, 0] > 0) & (sw[:, 1] > 0)
    if not ok.any():
        return float("nan"), 0
    mean_fail = swy[ok, 0] / sw[ok, 0]
    mean_succ = swy[ok, 1] / sw[ok, 1]
    weight = sw[ok].sum(axis=1)
    diff = float(np.sum(weight * (mean_succ - mean_fail)) / weight.sum())
    return diff, int(ok.sum())


def _complete(df: pd.DataFrame, outcome: str) -> pd.DataFrame:
    """Bỏ dòng thiếu biến kết quả (ví dụ review không có giờ chơi)."""
    return df[df[outcome].notna()].reset_index(drop=True)


def matched_difference(df: pd.DataFrame, outcome: str, n_bins: int = 10) -> dict:
    """Chênh lệch có so khớp cho một biến. df cần có success, release_year, log_total_reviews."""
    df = _complete(df, outcome)
    strata = make_strata(df, n_bins=n_bins)
    y = df[outcome].to_numpy(dtype=float)
    success = df["success"].to_numpy(dtype=np.int64)
    diff, used = _weighted_stratified_diff(strata, success, y, np.ones(len(y)))
    return {"diff": diff, "strata_used": used}


def game_bootstrap_ci(
    df: pd.DataFrame, outcome: str, n_bins: int = 10, B: int = 200, seed: int = 0
) -> tuple[float, float]:
    """Khoảng tin cậy 95% bootstrap theo game cho chênh lệch có so khớp."""
    df = _complete(df, outcome)
    strata = make_strata(df, n_bins=n_bins)
    y = df[outcome].to_numpy(dtype=float)
    success = df["success"].to_numpy(dtype=np.int64)
    games, game_idx = np.unique(df["app_id"].to_numpy(), return_inverse=True)
    rng = np.random.default_rng(seed)
    n = len(games)
    stats = np.empty(B)
    for b in range(B):
        counts = rng.multinomial(n, np.full(n, 1.0 / n))
        w = counts[game_idx].astype(float)
        stats[b], _ = _weighted_stratified_diff(strata, success, y, w)
    lo, hi = np.nanpercentile(stats, [2.5, 97.5])
    return float(lo), float(hi)
