"""Kiểm định hoán vị cho độ chênh tỷ lệ success giữa các cụm.

Giả thuyết không: nhãn success không liên quan đến cụm. Xáo nhãn trong cùng năm phát hành
(giữ nguyên số game mỗi năm) để có phân phối nền cho độ chênh max − min giữa các cụm.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def cluster_spread(
    assigned: pd.DataFrame, success_flag: pd.Series, min_labelled: int = 100
) -> float:
    """Độ chênh max − min của tỷ lệ success giữa các cụm có đủ game có nhãn."""
    df = assigned.assign(success=success_flag.reindex(assigned["app_id"]).to_numpy())
    df = df[df["success"].notna()]
    grp = df.groupby("community")["success"].agg(["sum", "count"])
    grp = grp[grp["count"] >= min_labelled]
    if len(grp) < 2:
        return float("nan")
    rate = grp["sum"] / grp["count"]
    return float(rate.max() - rate.min())


def permutation_pvalue(
    assigned: pd.DataFrame,
    labels: pd.DataFrame,
    B: int = 500,
    seed: int = 0,
    min_labelled: int = 100,
) -> dict:
    """p-value một phía (độ chênh quan sát ≥ độ chênh hoán vị) và phân phối nền.

    assigned: (app_id, community). labels: (app_id, label, release_year). Chỉ tính game có nhãn
    success/failure/middle (không tính unlabelled), theo đúng định nghĩa tỷ lệ success.
    """
    lab = labels[labels["label"] != "unlabelled"][["app_id", "label", "release_year"]].copy()
    lab = lab.merge(assigned, on="app_id", how="inner")
    lab["succ"] = (lab["label"] == "success").astype(int)
    observed = cluster_spread(lab, lab.set_index("app_id")["succ"], min_labelled)

    rng = np.random.default_rng(seed)
    null = np.empty(B)
    base = lab.reset_index(drop=True)
    years = base["release_year"].to_numpy()
    succ = base["succ"].to_numpy().copy()
    groups = [np.where(years == yv)[0] for yv in np.unique(years)]
    for b in range(B):
        perm = succ.copy()
        for g in groups:
            perm[g] = rng.permutation(succ[g])
        tmp = base.assign(succ=perm)
        grp = tmp.groupby("community")["succ"].agg(["sum", "count"])
        grp = grp[grp["count"] >= min_labelled]
        rate = grp["sum"] / grp["count"]
        null[b] = float(rate.max() - rate.min()) if len(rate) >= 2 else np.nan
    p = float((np.sum(null >= observed) + 1) / (np.sum(~np.isnan(null)) + 1))
    return {"observed_spread": observed, "p_perm": p, "null_mean": float(np.nanmean(null))}
