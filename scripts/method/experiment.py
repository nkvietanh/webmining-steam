"""Bước 4 hướng 5: thực nghiệm chính trên tập test.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/method/experiment.py

Đề xuất: tăng cường gradient với đặc trưng hướng 4 + lịch sử nhà phát hành (k = 5, L = 1).
Huấn luyện trên train; dự đoán trên test. Lịch sử của test dùng mọi game có nhãn phát hành sớm hơn.
Cơ sở: dự đoán đã lưu của hướng 4 (gradient_boosting) và của cơ sở chỉ năm.
Ablation: hồi quy logistic với (năm + lịch sử) và với (lịch sử một mình).
Quy tắc đặt trước (Bước 0): cải thiện nếu cận dưới KTC của hiệu AUC so với hướng 4 > 0.
Ghi data/processed/method/{results.csv, subgroups.csv, experiment.json}.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from webmining.config import load_config
from webmining.method.experiment import metrics_row, subgroup_comparison, verdict
from webmining.method.history import HISTORY_COLUMNS, history_features
from webmining.ml.data import feature_columns, load_modelling_frame, split_frames, to_matrix
from webmining.ml.gradient_boosting.model import build as build_gbm
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.ml.logreg.model import build as build_logreg
from webmining.ml.robustness import paired_auc_difference
from webmining.paths import ML_DIR, PROCESSED

K = 5.0
LAG = 1
OUT_DIR = PROCESSED / "method"


def _load_preds(path) -> pd.Series:
    df = pd.read_parquet(path)
    return pd.Series(df["proba"].to_numpy(), index=df["app_id"].to_numpy())


def main() -> int:
    banner("METHOD · STEP 4 · main experiment on test set")
    cfg = load_config()["ml"]
    seed = int(cfg["random_seed"])
    reps = int(cfg["bootstrap_reps"])

    required = [
        ML_DIR / "features.parquet",
        ML_DIR / "splits.parquet",
        ML_DIR / "gradient_boosting" / "best_params.json",
        ML_DIR / "gradient_boosting" / "test_predictions.parquet",
        ML_DIR / "baseline" / "year" / "test_predictions.parquet",
        ML_DIR / "logreg" / "best_params.json",
    ]
    for path in required:
        if not path.is_file():
            warn(f"Missing {path}")
            return 1

    frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    train, test = split_frames(frame)
    prior = float(train["y"].mean())
    base_cols = feature_columns(frame)

    section("1. Setup")
    kv([
        ("train / test games", f"{len(train):,} / {len(test):,}"),
        ("k, lag, prior (train)", f"{K}, {LAG}, {prior:.4f}"),
        ("base features", len(base_cols)),
        ("bootstrap reps / seed", f"{reps} / {seed}"),
    ])

    section("2. Features with history (reference = all labelled games, past-only by year)")
    hist = history_features(frame, k=K, lag=LAG, prior=prior)
    full = pd.concat([frame, hist], axis=1)
    prop_cols = base_cols + list(HISTORY_COLUMNS)
    train_full = full[full["split_time"] == "train"]
    test_full = full[full["split_time"] == "test"]
    covered = (test_full["hist_missing"] == 0).to_numpy()
    kv([("test games with history", f"{int(covered.sum()):,}")])

    section("3. Fit on train, predict on test")
    gbm_params = json.loads(
        (ML_DIR / "gradient_boosting" / "best_params.json").read_text(encoding="utf-8")
    )
    model = build_gbm(seed).set_params(**gbm_params).fit(
        to_matrix(train_full, prop_cols), train_full["y"]
    )
    p_prop = model.predict_proba(to_matrix(test_full, prop_cols))[:, 1]
    y = test_full["y"].to_numpy()

    gbm_pred = _load_preds(ML_DIR / "gradient_boosting" / "test_predictions.parquet")
    year_pred = _load_preds(ML_DIR / "baseline" / "year" / "test_predictions.parquet")
    p_base = gbm_pred.reindex(test_full["app_id"].to_numpy()).to_numpy()
    p_year = year_pred.reindex(test_full["app_id"].to_numpy()).to_numpy()
    if np.isnan(p_base).any() or np.isnan(p_year).any():
        warn("Baseline predictions do not cover all test games")
        return 1

    from webmining.ml.evaluate import compute_metrics
    base_auc = compute_metrics(y, p_base)["auc"]
    if abs(base_auc - 0.7224669805552159) > 1e-6:
        warn(f"Baseline AUC {base_auc:.6f} differs from saved hướng 4 result")
        return 1
    ok(f"Baseline (hướng 4 gradient boosting) reproduces AUC {base_auc:.4f}")

    section("4a. Placebo: publishers shuffled across games (same model, same params)")
    rng = np.random.default_rng(seed)
    shuffled = frame.copy()
    shuffled["publisher"] = rng.permutation(frame["publisher"].to_numpy())
    hist_placebo = history_features(shuffled, k=K, lag=LAG, prior=prior)
    placebo_full = pd.concat([frame, hist_placebo], axis=1)
    p_train_pl = placebo_full[placebo_full["split_time"] == "train"]
    p_test_pl = placebo_full[placebo_full["split_time"] == "test"]
    placebo_model = build_gbm(seed).set_params(**gbm_params).fit(
        to_matrix(p_train_pl, prop_cols), p_train_pl["y"]
    )
    p_placebo = placebo_model.predict_proba(to_matrix(p_test_pl, prop_cols))[:, 1]
    d_pl, lo_pl, hi_pl = paired_auc_difference(y, p_placebo, p_base, reps=reps, seed=seed)
    d_pl_sub = subgroup_comparison(y, p_placebo, p_base, ~covered, reps=reps, seed=seed)
    kv([("placebo − GBM hướng 4 (all test)", f"{d_pl:.4f} [{lo_pl:.4f}; {hi_pl:.4f}]"),
        ("placebo − GBM hướng 4 (no history, test)",
         f"{d_pl_sub['diff']:.4f} [{d_pl_sub['diff_lo']:.4f}; {d_pl_sub['diff_hi']:.4f}]")])

    section("4. Ablations (logistic regression, C from Phần 4)")
    logreg_params = json.loads((ML_DIR / "logreg" / "best_params.json").read_text(encoding="utf-8"))
    year_hist_cols = ["release_year", "hist_rate", "hist_missing"]
    abl_year_hist = build_logreg(seed).set_params(**logreg_params).fit(
        to_matrix(train_full, year_hist_cols), train_full["y"]
    )
    p_abl_yh = abl_year_hist.predict_proba(to_matrix(test_full, year_hist_cols))[:, 1]
    hist_only_cols = ["hist_rate", "hist_missing"]
    abl_hist = build_logreg(seed).set_params(**logreg_params).fit(
        to_matrix(train_full, hist_only_cols), train_full["y"]
    )
    p_abl_h = abl_hist.predict_proba(to_matrix(test_full, hist_only_cols))[:, 1]

    section("5. Metrics on full test set")
    rows = [
        metrics_row("Đề xuất: GBM + lịch sử", y, p_prop),
        metrics_row("Cơ sở: GBM hướng 4", y, p_base),
        metrics_row("Cơ sở: chỉ năm", y, p_year),
        metrics_row("Ablation: logistic năm + lịch sử", y, p_abl_yh),
        metrics_row("Ablation: logistic chỉ lịch sử", y, p_abl_h),
        metrics_row("Placebo: GBM + lịch sử ngẫu nhiên", y, p_placebo),
    ]
    table(["model", "AUC", "F1", "accuracy"],
          [[r["model"], r["auc"], r["f1"], r["accuracy"]] for r in rows])

    section("6. Paired AUC differences (bootstrap by game)")
    d_base, lo_base, hi_base = paired_auc_difference(y, p_prop, p_base, reps=reps, seed=seed)
    d_year, lo_year, hi_year = paired_auc_difference(y, p_prop, p_year, reps=reps, seed=seed)
    diff_rows = [
        {
            "comparison": "proposed − GBM hướng 4 (pre-registered)",
            "diff": d_base, "lo": lo_base, "hi": hi_base,
        },
        {"comparison": "proposed − chỉ năm", "diff": d_year, "lo": lo_year, "hi": hi_year},
        {"comparison": "placebo − GBM hướng 4", "diff": d_pl, "lo": lo_pl, "hi": hi_pl},
    ]
    table(["comparison", "diff", "KTC lo", "KTC hi"],
          [[r["comparison"], r["diff"], r["lo"], r["hi"]] for r in diff_rows])
    result_verdict = verdict(lo_base)
    kv([("verdict (pre-registered rule)", result_verdict)])

    section("7. Subgroups: test games with vs without history")
    sub_rows = []
    for name, mask in (("có lịch sử", covered), ("không có lịch sử", ~covered)):
        s = subgroup_comparison(y, p_prop, p_base, mask, reps=reps, seed=seed)
        sub_rows.append({"group": name, **s})
    table(["group", "n", "AUC proposed", "AUC GBM hướng 4", "diff", "KTC lo", "KTC hi"],
          [[r["group"], r["n"], r["auc_proposed"], r["auc_base"], r["diff"],
            r["diff_lo"], r["diff_hi"]] for r in sub_rows])

    section("8. Output")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT_DIR / "results.csv", index=False)
    pd.DataFrame(sub_rows).to_csv(OUT_DIR / "subgroups.csv", index=False)
    payload = {
        "k": K,
        "lag": LAG,
        "prior": prior,
        "n_test": int(len(test_full)),
        "covered_test": int(covered.sum()),
        "diff_vs_gbm": {"diff": d_base, "lo": lo_base, "hi": hi_base},
        "diff_vs_year": {"diff": d_year, "lo": lo_year, "hi": hi_year},
        "verdict": result_verdict,
        "placebo_diff_vs_gbm": {"diff": d_pl, "lo": lo_pl, "hi": hi_pl},
        "placebo_no_history_diff": {
            "diff": d_pl_sub["diff"], "lo": d_pl_sub["diff_lo"], "hi": d_pl_sub["diff_hi"]
        },
    }
    (OUT_DIR / "experiment.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    kv([("results", OUT_DIR / "results.csv"), ("subgroups", OUT_DIR / "subgroups.csv")])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
