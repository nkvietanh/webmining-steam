from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from webmining.config import load_config
from webmining.ml import logbox
from webmining.ml.baseline.model import PRIOR, YEAR
from webmining.ml.compare import MODEL_NAMES, load_comparison, write_comparison
from webmining.ml.data import feature_columns, split_frames, to_matrix
from webmining.ml.evaluate import bootstrap_ci, compute_metrics
from webmining.ml.gradient_boosting.model import SPEC as GBM
from webmining.ml.logreg.model import SPEC as LOGREG
from webmining.ml.random_forest.model import SPEC as RF
from webmining.ml.runner import run_model

CFG = {"random_seed": 42, "cv_folds": 3, "bootstrap_reps": 25}


def _frame(n: int = 480, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    years = rng.integers(2014, 2026, n)
    tags = rng.integers(0, 20, n)
    price = rng.choice([0.0, 499.0, 999.0, 1999.0, np.nan], n)
    prob = 1 / (1 + np.exp(-(tags - 10) / 4))
    label = np.where(rng.random(n) < prob, "success", "failure")
    frame = pd.DataFrame(
        {
            "app_id": np.arange(n),
            "label": label,
            "release_year": years,
            "developer": [f"D{i % 30}" for i in range(n)],
            "publisher": [f"P{i % 20}" for i in range(n)],
            "price_cents": price,
            "n_genres": rng.integers(1, 4, n),
            "discount_pct": rng.integers(0, 50, n),
            "has_mac": pd.array(rng.random(n) < 0.3, dtype="boolean"),
            "has_linux": pd.array(rng.random(n) < 0.2, dtype="boolean"),
            "price_is_missing": np.isnan(price).astype(int),
            "genre_action": rng.integers(0, 2, n),
            "genre_khac": rng.integers(0, 2, n),
            "split_time": np.where(years < 2021, "train", "test"),
        }
    )
    frame["y"] = (frame["label"] == "success").astype(int)
    return frame


def test_to_matrix_handles_nullable_types() -> None:
    frame = _frame()
    cols = feature_columns(frame)
    X = to_matrix(frame, cols)
    assert X.dtypes.eq("float64").all()
    assert X["price_cents"].isna().any()


def test_feature_columns_exclude_target_and_ids() -> None:
    cols = feature_columns(_frame())
    for bad in ("label", "y", "app_id", "developer", "publisher", "split_time"):
        assert bad not in cols
    assert "genre_action" in cols and "genre_khac" in cols


def test_split_frames_rejects_empty_side() -> None:
    frame = _frame()
    frame["split_time"] = "train"
    with pytest.raises(ValueError):
        split_frames(frame)


def test_compute_metrics_matches_hand_example() -> None:
    m = compute_metrics([1, 0, 1, 0], [0.9, 0.2, 0.4, 0.6], threshold=0.5)
    # dự đoán: 1,0,0,1 -> đúng 2/4; TP=1, FP=1, FN=1 -> F1 = 2*1/(2+1+1)=0.5
    assert m["accuracy"] == pytest.approx(0.5)
    assert m["f1"] == pytest.approx(0.5)
    assert m["auc"] == pytest.approx(0.75)


def test_bootstrap_ci_brackets_estimate() -> None:
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 600)
    p = np.clip(y * 0.4 + rng.random(600) * 0.6, 0, 1)
    point = compute_metrics(y, p)["auc"]
    lo, hi = bootstrap_ci(y, p, reps=100, seed=42)["auc"]
    assert lo <= point <= hi


@pytest.mark.parametrize("spec", [LOGREG, RF, GBM])
def test_model_builders_return_fresh_pipelines(spec) -> None:
    est = spec.build(42)
    assert hasattr(est, "fit") and hasattr(est, "predict_proba")
    if spec.grid:
        assert all("__" in k for k in spec.grid)


def test_run_model_with_grid_writes_outputs(tmp_path: Path) -> None:
    frame = _frame()
    out = tmp_path / "ml" / "logreg"
    rep = tmp_path / "report" / "logreg"
    payload = run_model(LOGREG, frame, out_dir=out, report_dir=rep, cfg=CFG)
    assert 0.0 <= payload["metrics"]["auc"] <= 1.0
    for name in ("best_params.json", "cv_results.csv", "test_metrics.json",
                 "test_predictions.parquet", "model.joblib"):
        assert (out / name).is_file()
    assert (rep / "ket_qua.md").is_file()
    cv = pd.read_csv(out / "cv_results.csv")
    assert len(cv) == len(LOGREG.grid["clf__C"])
    saved = json.loads((out / "test_metrics.json").read_text(encoding="utf-8"))
    assert saved["metrics"]["n"] == payload["metrics"]["n"]


@pytest.mark.parametrize("spec", [RF, GBM])
def test_tree_models_run_on_synthetic_data(tmp_path: Path, spec) -> None:
    # Chỉ kiểm tra pipeline chạy được trên dữ liệu tổng hợp nhỏ, không phải kết quả thật.
    frame = _frame()
    payload = run_model(spec, frame, out_dir=tmp_path / spec.name,
                        report_dir=tmp_path / "r" / spec.name, cfg=CFG)
    assert 0.0 <= payload["metrics"]["auc"] <= 1.0
    assert (tmp_path / spec.name / "best_params.json").is_file()


def test_run_model_baseline_without_grid(tmp_path: Path) -> None:
    frame = _frame()
    out = tmp_path / "ml" / "baseline" / "year"
    rep = tmp_path / "report" / "baseline" / "year"
    run_model(YEAR, frame, out_dir=out, report_dir=rep, cfg=CFG)
    assert not (out / "cv_results.csv").exists()
    saved = json.loads((out / "test_metrics.json").read_text(encoding="utf-8"))
    assert saved["features"] == ["release_year"]


def test_prior_baseline_predicts_train_rate(tmp_path: Path) -> None:
    frame = _frame()
    out = tmp_path / "ml" / "baseline" / "prior"
    rep = tmp_path / "report" / "baseline" / "prior"
    payload = run_model(PRIOR, frame, out_dir=out, report_dir=rep, cfg=CFG)
    train, _ = split_frames(frame)
    assert payload["metrics"]["auc"] == pytest.approx(0.5)
    preds = pd.read_parquet(out / "test_predictions.parquet")
    assert np.allclose(preds["proba"], train["y"].mean())


def test_comparison_reports_missing_models(tmp_path: Path) -> None:
    df = load_comparison(tmp_path)
    assert df["đã chạy"].eq(False).all()
    assert list(df["tên"]) == list(MODEL_NAMES)
    write_comparison(df, tmp_path / "c.csv", tmp_path / "r" / "c.md")
    text = (tmp_path / "r" / "c.md").read_text(encoding="utf-8")
    assert text.count("chưa chạy") == len(MODEL_NAMES)


def test_config_has_ml_training_keys() -> None:
    cfg = load_config()["ml"]
    for key in ("random_seed", "cv_folds", "bootstrap_reps"):
        assert key in cfg


def test_logbox_helpers_print(capsys) -> None:
    logbox.banner("TIÊU ĐỀ")
    logbox.section("Mục")
    logbox.kv([("a", 1), ("b", 0.5)])
    logbox.table(["x", "y"], [["r", 1.0]])
    out = capsys.readouterr().out
    assert "TIÊU ĐỀ" in out and "Mục" in out and "0.5000" in out
