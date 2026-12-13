from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from webmining.method.history import history_features
from webmining.method.publisher import normalize_publisher


def _frame(rows: list[tuple[str, int, int]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "publisher": [p for p, _, _ in rows],
            "release_year": [y for _, y, _ in rows],
            "y": [v for _, _, v in rows],
        }
    )


def _brute(frame: pd.DataFrame, k: float, lag: int, prior: float, ref: np.ndarray):
    """Tính trực tiếp từng dòng, dùng để đối chiếu với bản tối ưu."""
    out = []
    pubs = frame["publisher"].map(normalize_publisher).tolist()
    years = frame["release_year"].tolist()
    labels = frame["y"].tolist()
    for i in range(len(frame)):
        if pubs[i] == "":
            out.append((prior, 0, 1))
            continue
        members = [
            j for j in range(len(frame))
            if j != i and ref[j] and pubs[j] == pubs[i] and years[j] <= years[i] - lag
        ]
        n = len(members)
        if n == 0:
            out.append((prior, 0, 1))
        else:
            s = sum(labels[j] for j in members)
            out.append(((k * prior + s) / (k + n), n, 0))
    return out


def test_hand_example_matches_formula() -> None:
    frame = _frame([("A", 2019, 1), ("A", 2020, 0), ("A", 2021, 1), ("A", 2022, 0)])
    out = history_features(frame, k=5.0, lag=1, prior=0.5)
    # game 2022: lịch sử = 3 game (2019, 2020, 2021), S = 2, N = 3
    assert out.loc[3, "hist_n"] == 3
    assert out.loc[3, "hist_rate"] == pytest.approx((5 * 0.5 + 2) / (5 + 3))


def test_lag_excludes_same_year_games() -> None:
    frame = _frame([("A", 2020, 1), ("A", 2021, 0), ("A", 2021, 1)])
    out = history_features(frame, k=0.0, lag=1, prior=0.5)
    # hai game năm 2021 không được dùng cho nhau: chỉ có game 2020
    assert out.loc[1, "hist_n"] == 1
    assert out.loc[2, "hist_n"] == 1


def test_lag_zero_excludes_self() -> None:
    frame = _frame([("A", 2020, 1), ("A", 2020, 0)])
    out = history_features(frame, k=0.0, lag=0, prior=0.5)
    assert out.loc[0, "hist_n"] == 1  # chỉ game kia, không tính chính nó
    assert out.loc[0, "hist_rate"] == pytest.approx(0.0)
    assert out.loc[1, "hist_rate"] == pytest.approx(1.0)


def test_missing_publisher_gets_prior_and_flag() -> None:
    frame = _frame([("", 2019, 1), (None, 2020, 0), ("A", 2019, 1)])
    out = history_features(frame, k=5.0, lag=1, prior=0.4)
    for i in (0, 1):
        assert out.loc[i, "hist_rate"] == pytest.approx(0.4)
        assert out.loc[i, "hist_missing"] == 1
    assert out.loc[2, "hist_missing"] == 1  # không có game cũ cùng nhà phát hành


def test_no_future_labels_used() -> None:
    rows = [("A", 2019, 1), ("A", 2020, 0), ("A", 2021, 1), ("A", 2022, 1), ("A", 2023, 0)]
    frame = _frame(rows)
    base = history_features(frame, k=5.0, lag=1, prior=0.5)
    # đảo nhãn của mọi game có năm >= 2022 (tương lai của game 2021 và hơn nữa)
    flipped = frame.copy()
    future = flipped["release_year"] >= 2022
    flipped.loc[future, "y"] = 1 - flipped.loc[future, "y"]
    after = history_features(flipped, k=5.0, lag=1, prior=0.5)
    # game 2021 chỉ phụ thuộc vào game <= 2020
    assert after.loc[2, "hist_rate"] == pytest.approx(base.loc[2, "hist_rate"])
    assert after.loc[2, "hist_n"] == base.loc[2, "hist_n"]


def test_same_year_labels_do_not_leak_with_lag() -> None:
    frame = _frame([("A", 2019, 1), ("A", 2021, 0), ("A", 2021, 1)])
    base = history_features(frame, k=5.0, lag=1, prior=0.5)
    flipped = frame.copy()
    flipped.loc[1, "y"] = 1 - flipped.loc[1, "y"]
    after = history_features(flipped, k=5.0, lag=1, prior=0.5)
    assert after.loc[2, "hist_rate"] == pytest.approx(base.loc[2, "hist_rate"])


def test_reference_mask_excludes_rows_from_history() -> None:
    frame = _frame([("A", 2019, 1), ("A", 2020, 0), ("A", 2021, 0)])
    mask = pd.Series([True, False, True], index=frame.index)  # game 2020 không là tham chiếu
    out = history_features(frame, k=0.0, lag=1, prior=0.5, reference_mask=mask)
    assert out.loc[2, "hist_n"] == 1  # chỉ game 2019
    assert out.loc[2, "hist_rate"] == pytest.approx(1.0)


def test_labels_outside_reference_do_not_change_features() -> None:
    frame = _frame([("A", 2019, 1), ("A", 2020, 0), ("A", 2021, 1)])
    mask = pd.Series([True, True, False], index=frame.index)
    base = history_features(frame, k=5.0, lag=1, prior=0.5, reference_mask=mask)
    flipped = frame.copy()
    flipped.loc[2, "y"] = 0  # đổi nhãn game ngoài tham chiếu
    after = history_features(flipped, k=5.0, lag=1, prior=0.5, reference_mask=mask)
    assert after.loc[1, "hist_rate"] == pytest.approx(base.loc[1, "hist_rate"])
    assert after.loc[0, "hist_rate"] == pytest.approx(base.loc[0, "hist_rate"])


def test_matches_bruteforce_on_random_data() -> None:
    rng = np.random.default_rng(0)
    n = 300
    frame = pd.DataFrame(
        {
            "publisher": rng.choice(["A", "b ", " B", "C", ""], n),
            "release_year": rng.integers(2010, 2024, n),
            "y": rng.integers(0, 2, n),
        }
    )
    ref = pd.Series(rng.random(n) < 0.7, index=frame.index)
    prior = float(frame.loc[ref, "y"].mean())
    for lag in (0, 1, 2):
        got = history_features(frame, k=3.0, lag=lag, prior=prior, reference_mask=ref)
        want = _brute(frame, 3.0, lag, prior, ref.to_numpy())
        assert np.allclose(got["hist_rate"], [w[0] for w in want])
        assert list(got["hist_n"]) == [w[1] for w in want]
        assert list(got["hist_missing"]) == [w[2] for w in want]


def test_prior_defaults_to_reference_mean() -> None:
    frame = _frame([("A", 2019, 1), ("B", 2019, 0), ("C", 2019, 0)])
    out = history_features(frame, k=5.0, lag=1)
    assert out["hist_rate"].iloc[0] == pytest.approx(1 / 3)  # prior = trung bình y = 1/3


def test_invalid_arguments_raise() -> None:
    frame = _frame([("A", 2019, 1)])
    with pytest.raises(ValueError):
        history_features(frame, k=-1.0, lag=1, prior=0.5)
    with pytest.raises(ValueError):
        history_features(frame, k=1.0, lag=-1, prior=0.5)


def test_raw_publisher_names_are_not_merged() -> None:
    frame = _frame([("Acme", 2019, 1), ("acme ", 2020, 0), ("acme", 2021, 1)])
    norm = history_features(frame, k=0.0, lag=1, prior=0.5, normalize=True)
    raw = history_features(frame, k=0.0, lag=1, prior=0.5, normalize=False)
    assert norm.loc[2, "hist_n"] == 2  # "Acme" và "acme " được gộp
    assert raw.loc[2, "hist_n"] == 0  # tên nguyên bản khác nhau, không có lịch sử
