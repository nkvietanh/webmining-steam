"""Danh sách cột và cách xây bảng đặc trưng cho mô hình hướng 4.

Phần 1 (notebooks/IV_ML.md) dùng ba danh sách đầu. Phần 2 dùng các hàm còn lại.
"""

from __future__ import annotations

import re

import pandas as pd

# Đặc trưng có sẵn lúc ra mắt hoặc gần như vậy. Thể loại one-hot được thêm ở Phần 2.
FEATURE_COLUMNS: tuple[str, ...] = (
    "price_cents",
    "release_year",
    "n_genres",
    "discount_pct",
    "has_mac",
    "has_linux",
)

# Cột chỉ dùng để gán nhãn hoặc phản ánh kết quả sau ra mắt. Không được đưa vào mô hình.
LEAKAGE_COLUMNS: tuple[str, ...] = (
    # nhãn và các đại lượng cấu thành nhãn
    "label",
    "total_reviews",
    "total_positive",
    "pos_ratio",
    "wilson_lower",
    "popularity_pct",
    # tích lũy sau ra mắt: số tag do người dùng bình chọn tăng theo độ phổ biến
    "n_tags",
    # SteamSpy: số lượt chơi và đánh giá tích lũy
    "positive",
    "negative",
    "owners",
    "ccu",
    "userscore",
    "score_rank",
    "average_forever",
    "average_2weeks",
    "median_forever",
    "median_2weeks",
)

# Cột định danh: dùng để nhóm hoặc tham chiếu, không làm đặc trưng.
ID_COLUMNS: tuple[str, ...] = ("app_id", "name", "developer", "publisher")

# Cột số trong bảng đặc trưng Phần 2 (giá trị thiếu giữ nguyên, điền ở Phần 3).
NUMERIC_COLUMNS: tuple[str, ...] = (
    "price_cents",
    "n_genres",
    "discount_pct",
    "has_mac",
    "has_linux",
)

OTHER_GENRE_COLUMN = "genre_khac"


def genre_key(genre: str) -> str:
    """Khóa chuẩn của thể loại: chữ thường, ký tự khác chữ và số thành gạch dưới.

    Hai tên khác chữ hoa/thường (ví dụ "Free To Play" và "Free to Play") cho cùng một khóa,
    nên được gộp thành một cột.
    """
    return re.sub(r"[^0-9a-z]+", "_", genre.lower()).strip("_")


def genre_column(genre: str) -> str:
    """Tên cột one-hot của một thể loại, dựa trên khóa chuẩn."""
    return f"genre_{genre_key(genre)}"


def top_genres(genre_pairs: pd.DataFrame, app_ids: set[int], top_n: int) -> list[str]:
    """Top `top_n` khóa thể loại theo số game trong `app_ids`.

    Chỉ dùng tần suất, không dùng nhãn. Hòa tần suất thì xếp theo khóa để kết quả ổn định.
    """
    subset = genre_pairs[genre_pairs["app_id"].isin(app_ids)].assign(
        key=lambda d: d["genre"].map(genre_key)
    )
    counts = subset.groupby("key")["app_id"].nunique().rename("n").reset_index()
    counts = counts.sort_values(["n", "key"], ascending=[False, True], kind="stable")
    return list(counts["key"].head(top_n))


def build_feature_table(
    labelled: pd.DataFrame,
    genre_pairs: pd.DataFrame,
    genres: list[str],
) -> pd.DataFrame:
    """Bảng đặc trưng cho game có nhãn. Giá trị thiếu được giữ nguyên.

    `labelled` cần các cột: app_id, label, release_year, developer, publisher và NUMERIC_COLUMNS.
    Thêm cột `price_is_missing` và cột one-hot cho từng thể loại trong `genres`,
    cùng cột `genre_khac` cho game có thể loại ngoài top.
    """
    out = labelled[
        ["app_id", "label", "release_year", "developer", "publisher", *NUMERIC_COLUMNS]
    ].reset_index(drop=True)
    out["price_is_missing"] = out["price_cents"].isna().astype("int64")

    keyed = genre_pairs[genre_pairs["app_id"].isin(set(out["app_id"]))].assign(
        key=lambda d: d["genre"].map(genre_key)
    )
    genre_sets = keyed.groupby("app_id")["key"].agg(set)
    per_game = [genre_sets.get(a, set()) for a in out["app_id"]]
    top_set = set(genres)

    one_hot = {
        f"genre_{g}": [int(g in s) for s in per_game] for g in genres
    }
    one_hot[OTHER_GENRE_COLUMN] = [int(bool(s - top_set)) for s in per_game]
    return pd.concat([out, pd.DataFrame(one_hot)], axis=1)


def impute_with_train_median(
    train: pd.DataFrame,
    other: pd.DataFrame,
    columns: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float]]:
    """Điền giá trị thiếu bằng trung vị của `train`. Trung vị không lấy từ `other`."""
    medians = {col: float(train[col].median()) for col in columns}
    train_out = train.copy()
    other_out = other.copy()
    for col, value in medians.items():
        train_out[col] = train_out[col].fillna(value)
        other_out[col] = other_out[col].fillna(value)
    return train_out, other_out, medians
