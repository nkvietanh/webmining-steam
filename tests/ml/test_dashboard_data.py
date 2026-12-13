from __future__ import annotations

import pandas as pd
import pytest

from webmining.ml.dashboard_data import (
    filter_games,
    genre_options,
    success_by_year,
)


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "app_id": [1, 2, 3, 4],
            "label": ["success", "failure", "success", "failure"],
            "release_year": [2019, 2019, 2021, 2022],
            "genre_action": [1, 0, 1, 0],
            "genre_indie": [0, 1, 1, 0],
            "genre_khac": [0, 0, 0, 1],
        }
    )


def test_genre_options_puts_other_last_and_strips_prefix() -> None:
    options = genre_options(_frame())
    assert options == [
        ("genre_action", "action"),
        ("genre_indie", "indie"),
        ("genre_khac", "other genres"),
    ]


def test_filter_by_year_range_inclusive() -> None:
    out = filter_games(_frame(), (2019, 2021), None)
    assert sorted(out["app_id"]) == [1, 2, 3]


def test_filter_by_genre() -> None:
    out = filter_games(_frame(), (2019, 2022), "genre_indie")
    assert sorted(out["app_id"]) == [2, 3]


def test_success_by_year_rates_and_counts() -> None:
    out = success_by_year(_frame()).set_index("release_year")
    assert out.loc[2019, "games"] == 2
    assert out.loc[2019, "success_rate"] == pytest.approx(0.5)
    assert out.loc[2022, "success_rate"] == pytest.approx(0.0)


def test_success_by_year_empty_filter() -> None:
    out = success_by_year(filter_games(_frame(), (1990, 1991), None))
    assert out.empty
    assert list(out.columns) == ["release_year", "games", "success_rate"]
