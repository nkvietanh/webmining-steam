"""Chia train/test cho mô hình hướng 4 (Phần 3).

- Chia theo thời gian (chính): train là game phát hành trước năm cắt, test là từ năm cắt trở đi.
- Chia theo nhóm (dự phòng): GroupKFold theo nhà phát hành. Nhà phát hành rỗng được coi là
  nhóm riêng cho từng game, để không gộp 425 game "không rõ" vào một nhóm lớn.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

SUCCESS = "success"
FAILURE = "failure"


def time_split(frame: pd.DataFrame, cut_year: int) -> tuple[pd.Series, pd.Series]:
    """Trả về (mask train, mask test). Train: năm < cut_year. Test: năm >= cut_year."""
    train = frame["release_year"] < cut_year
    return train, ~train


def suggest_cut_year(frame: pd.DataFrame, min_per_class: int = 500) -> int:
    """Năm cắt có tỷ lệ test gần 50% nhất, với mỗi nhãn ở cả hai tập có ít nhất `min_per_class`.

    Hòa thì chọn năm nhỏ hơn. Không có năm nào thỏa điều kiện thì báo lỗi.
    """
    best: tuple[float, int] | None = None
    for year in sorted(frame["release_year"].unique()):
        train, test = time_split(frame, int(year))
        if not train.any() or not test.any():
            continue
        ok = True
        for mask in (train, test):
            counts = frame.loc[mask, "label"].value_counts()
            if counts.get(SUCCESS, 0) < min_per_class or counts.get(FAILURE, 0) < min_per_class:
                ok = False
                break
        if not ok:
            continue
        gap = abs(test.mean() - 0.5)
        if best is None or gap < best[0]:
            best = (gap, int(year))
    if best is None:
        raise ValueError("No cut year satisfies the minimum class-count condition")
    return best[1]


def group_key(frame: pd.DataFrame) -> pd.Series:
    """Khóa nhóm: nhà phát hành; nếu rỗng thì dùng app_id để mỗi game là một nhóm riêng."""
    publisher = frame["publisher"].fillna("").astype(str).str.strip()
    return publisher.where(publisher != "", "app_" + frame["app_id"].astype(str))


def group_folds(
    frame: pd.DataFrame,
    n_splits: int,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Sinh (chỉ số train, chỉ số test) của GroupKFold theo `group_key`."""
    groups = group_key(frame).to_numpy()
    splitter = GroupKFold(n_splits=n_splits)
    yield from splitter.split(frame, groups=groups)


def split_summary(frame: pd.DataFrame, masks: dict[str, pd.Series]) -> pd.DataFrame:
    """Số game, số success, số failure và tỷ lệ success cho từng tập trong `masks`."""
    rows = []
    for name, mask in masks.items():
        part = frame.loc[mask, "label"]
        n = len(part)
        success = int((part == SUCCESS).sum())
        failure = int((part == FAILURE).sum())
        rows.append(
            {
                "tập": name,
                "số game": n,
                "success": success,
                "failure": failure,
                "tỷ lệ success": success / n if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)
