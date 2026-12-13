"""Nạp dữ liệu cho mô hình hướng 4: bảng đặc trưng (Phần 2) và chia train/test (Phần 3)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SUCCESS = "success"
TARGET = "y"

# Đặc trưng cơ sở. Cột thể loại (genre_*) được thêm bởi feature_columns().
BASE_FEATURES: tuple[str, ...] = (
    "price_cents",
    "release_year",
    "n_genres",
    "discount_pct",
    "has_mac",
    "has_linux",
    "price_is_missing",
)


def load_modelling_frame(features_path: Path, splits_path: Path) -> pd.DataFrame:
    """Ghép bảng đặc trưng với chia train/test theo app_id. Thêm cột `y` (1 = success)."""
    if not features_path.is_file():
        raise FileNotFoundError(f"Missing {features_path}. Run scripts/ml/extract_features.py.")
    if not splits_path.is_file():
        raise FileNotFoundError(f"Missing {splits_path}. Run scripts/ml/make_splits.py.")
    features = pd.read_parquet(features_path)
    splits = pd.read_parquet(splits_path)
    merged = features.merge(splits, on="app_id", how="inner", validate="one_to_one")
    if len(merged) != len(features):
        raise ValueError("Row count after merging features and splits does not match")
    merged[TARGET] = (merged["label"] == SUCCESS).astype(int)
    return merged


def feature_columns(frame: pd.DataFrame) -> list[str]:
    """Đặc trưng cơ sở cộng các cột thể loại one-hot (genre_*), sắp xếp theo tên."""
    genres = sorted(c for c in frame.columns if c.startswith("genre_"))
    return [*BASE_FEATURES, *genres]


def split_frames(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tách train và test theo cột `split_time`. Lỗi nếu một trong hai tập rỗng."""
    train = frame[frame["split_time"] == "train"]
    test = frame[frame["split_time"] == "test"]
    if train.empty or test.empty:
        raise ValueError("Train or test split is empty")
    return train, test


def to_matrix(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Ma trận số thực. Giá trị thiếu giữ là NaN để bước imputer trong pipeline xử lý."""
    return frame[columns].astype("float64")
