from __future__ import annotations

from webmining.ml.features import FEATURE_COLUMNS, ID_COLUMNS, LEAKAGE_COLUMNS


def test_features_contain_no_leakage_column() -> None:
    assert not set(FEATURE_COLUMNS) & set(LEAKAGE_COLUMNS)


def test_features_contain_no_id_column() -> None:
    assert not set(FEATURE_COLUMNS) & set(ID_COLUMNS)


def test_n_tags_is_excluded_from_features() -> None:
    assert "n_tags" in LEAKAGE_COLUMNS
    assert "n_tags" not in FEATURE_COLUMNS


def test_leakage_list_covers_label_inputs() -> None:
    required = {"total_reviews", "total_positive", "pos_ratio", "wilson_lower",
                "popularity_pct", "label", "positive", "negative"}
    assert required <= set(LEAKAGE_COLUMNS)


def test_no_duplicates_in_lists() -> None:
    for names in (FEATURE_COLUMNS, LEAKAGE_COLUMNS, ID_COLUMNS):
        assert len(names) == len(set(names))
