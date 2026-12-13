from __future__ import annotations

import numpy as np
import pytest

from webmining.method.experiment import metrics_row, subgroup_comparison, verdict


def test_verdict_follows_preregistered_rule() -> None:
    assert verdict(0.01).startswith("đạt")
    assert verdict(-0.001).startswith("không đạt")
    assert verdict(0.0).startswith("không đạt")  # cận dưới phải > 0, không chỉ >= 0
    assert verdict(float("nan")) == "không xác định"


def test_subgroup_comparison_detects_better_model() -> None:
    rng = np.random.default_rng(0)
    n = 800
    y = rng.integers(0, 2, n)
    good = np.clip(y * 0.6 + rng.random(n) * 0.4, 0, 1)
    weak = rng.random(n)
    mask = np.ones(n, dtype=bool)
    out = subgroup_comparison(y, good, weak, mask, reps=200, seed=1)
    assert out["auc_proposed"] > out["auc_base"]
    assert out["diff"] > 0
    assert out["diff_lo"] <= out["diff"] <= out["diff_hi"]


def test_subgroup_mask_selects_rows() -> None:
    y = np.array([1, 0, 1, 0, 1, 0])
    p = np.array([0.9, 0.1, 0.8, 0.2, 0.7, 0.3])
    mask = np.array([True, True, False, False, False, False])
    out = subgroup_comparison(y, p, p, mask, reps=20, seed=0)
    assert out["n"] == 2
    assert out["diff"] == pytest.approx(0.0)


def test_metrics_row_fields() -> None:
    row = metrics_row("x", [1, 0, 1, 0], [0.9, 0.1, 0.8, 0.2])
    assert row["model"] == "x"
    assert row["auc"] == pytest.approx(1.0)
    assert row["n"] == 4
