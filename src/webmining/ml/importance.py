"""Độ quan trọng đặc trưng bằng permutation importance theo nhóm (hướng 4, Phần 5).

Ý tưởng: xáo trộn các giá trị của một nhóm cột trên tập test, rồi đo AUC giảm bao nhiêu.
Các cột trong cùng nhóm được xáo cùng một hoán vị hàng, nên tương quan giữa chúng được giữ.
Điều này quan trọng với thể loại: mỗi game có nhiều cột one-hot bật cùng lúc.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def group_permutation_importance(
    model,
    X: pd.DataFrame,
    y,
    groups: Mapping[str, list[str]],
    n_repeats: int,
    seed: int,
) -> pd.DataFrame:
    """AUC giảm trung bình khi xáo từng nhóm cột. Sắp xếp giảm dần theo mức giảm.

    Trả về bảng với các cột: group, n_columns, baseline_auc, auc_drop_mean, auc_drop_std.
    Mức giảm âm là nhiễu (xáo xong AUC còn cao hơn), không có nghĩa là nhóm có hại.
    """
    if n_repeats < 1:
        raise ValueError("n_repeats phải >= 1")
    y_arr = np.asarray(y)
    baseline = roc_auc_score(y_arr, model.predict_proba(X)[:, 1])
    rng = np.random.default_rng(seed)
    n = len(X)
    rows = []
    for name, cols in groups.items():
        if not cols:
            raise ValueError(f"Nhóm {name} rỗng")
        values = X[cols].to_numpy(copy=True)
        drops = []
        for _ in range(n_repeats):
            order = rng.permutation(n)
            shuffled = X.copy()
            shuffled[cols] = values[order]
            auc = roc_auc_score(y_arr, model.predict_proba(shuffled)[:, 1])
            drops.append(baseline - auc)
        rows.append(
            {
                "group": name,
                "n_columns": len(cols),
                "baseline_auc": float(baseline),
                "auc_drop_mean": float(np.mean(drops)),
                "auc_drop_std": float(np.std(drops, ddof=1)) if n_repeats > 1 else 0.0,
            }
        )
    return pd.DataFrame(rows).sort_values("auc_drop_mean", ascending=False).reset_index(drop=True)


def feature_groups(
    columns: list[str],
    base_features: tuple[str, ...],
) -> dict[str, list[str]]:
    """Mỗi đặc trưng cơ sở là một nhóm riêng. Mọi cột genre_* gộp thành một nhóm."""
    groups: dict[str, list[str]] = {}
    for col in base_features:
        if col not in columns:
            raise ValueError(f"Thiếu cột {col} trong bảng đặc trưng")
        groups[col] = [col]
    genre_cols = [c for c in columns if c.startswith("genre_")]
    if genre_cols:
        groups["genre_* (all genres)"] = genre_cols
    return groups
