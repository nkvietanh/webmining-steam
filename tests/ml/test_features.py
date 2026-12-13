from __future__ import annotations

import pandas as pd

from webmining.ml.features import (
    FEATURE_COLUMNS,
    LEAKAGE_COLUMNS,
    OTHER_GENRE_COLUMN,
    build_feature_table,
    genre_column,
    impute_with_train_median,
    top_genres,
)


def _pairs() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "app_id": [1, 1, 2, 2, 3, 3, 3, 4],
            "genre": ["Action", "Indie", "Action", "RPG", "Action", "Indie", "RPG", "Casual"],
        }
    )


def _labelled() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "app_id": [1, 2, 3],
            "label": ["success", "failure", "success"],
            "release_year": [2020, 2021, 2022],
            "developer": ["A", "B", "A"],
            "publisher": ["P", "Q", "P"],
            "price_cents": [999.0, None, 1999.0],
            "n_genres": [2, 2, 3],
            "discount_pct": [0, 10, 0],
            "has_mac": [True, False, True],
            "has_linux": [False, False, True],
        }
    )


def test_genre_column_normalises_name() -> None:
    assert genre_column("Role-Playing (RPG)") == "genre_role_playing_rpg"


def test_case_variants_share_one_column() -> None:
    assert genre_column("Free To Play") == genre_column("Free to Play") == "genre_free_to_play"


def test_top_genres_orders_by_count_then_name() -> None:
    # Action: 3 game; Indie và RPG: 2 game mỗi cái, hòa thì xếp theo tên
    assert top_genres(_pairs(), {1, 2, 3}, top_n=2) == ["action", "indie"]


def test_top_genres_counts_case_variants_once() -> None:
    pairs = pd.DataFrame({"app_id": [1, 2], "genre": ["Free To Play", "Free to Play"]})
    assert top_genres(pairs, {1, 2}, top_n=5) == ["free_to_play"]


def test_build_feature_table_one_hot_and_other() -> None:
    table = build_feature_table(_labelled(), _pairs(), genres=["action", "indie"])
    row = table.set_index("app_id")
    assert row.loc[1, genre_column("Action")] == 1
    assert row.loc[1, genre_column("Indie")] == 1
    assert row.loc[2, genre_column("Indie")] == 0
    # game 2 có RPG, nằm ngoài top 2 nên genre_khac = 1
    assert row.loc[2, OTHER_GENRE_COLUMN] == 1
    assert row.loc[1, OTHER_GENRE_COLUMN] == 0


def test_build_feature_table_missing_flag_and_no_imputation() -> None:
    table = build_feature_table(_labelled(), _pairs(), genres=["action"])
    row = table.set_index("app_id")
    assert row.loc[2, "price_is_missing"] == 1
    assert row.loc[1, "price_is_missing"] == 0
    assert pd.isna(row.loc[2, "price_cents"])


def test_feature_table_has_no_leakage_column() -> None:
    table = build_feature_table(_labelled(), _pairs(), genres=["action"])
    # "label" là biến mục tiêu, được giữ trong bảng nhưng không phải đặc trưng
    features = set(table.columns) - {"label"}
    assert not features & set(LEAKAGE_COLUMNS)
    for col in FEATURE_COLUMNS:
        if col != "release_year":
            assert col in table.columns


def test_impute_uses_train_median_only() -> None:
    train = pd.DataFrame({"x": [1.0, 3.0, None]})  # median = 2.0
    other = pd.DataFrame({"x": [None, 100.0]})
    train_out, other_out, medians = impute_with_train_median(train, other, ["x"])
    assert medians == {"x": 2.0}
    assert train_out["x"].tolist() == [1.0, 3.0, 2.0]
    assert other_out["x"].tolist() == [2.0, 100.0]
