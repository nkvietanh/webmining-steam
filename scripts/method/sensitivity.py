"""Bước 5 hướng 5: độ nhạy, độ quan trọng đặc trưng và Brier score trên tập test.

Cách dùng (từ thư mục gốc dự án, sau bước 4):
  uv run python scripts/method/sensitivity.py

Cùng mô hình, siêu tham số và prior như bước 4. Mọi biến thể được so với GBM hướng 4 đã lưu.
Biến thể:
  - k ∈ {1, 5, 20}; L ∈ {0, 2} (mặc định k = 5, L = 1);
  - tên nhà phát hành nguyên bản (không chuẩn hóa);
  - chỉ giữ hist_rate (bỏ hist_missing và hist_n), và chỉ giữ hist_missing: kiểm tra giải thích
    "nhà phát hành mới" ở nhóm không có lịch sử.
Ghi data/processed/method/{sensitivity.csv, importance.csv, sensitivity.json}.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

from webmining.config import load_config
from webmining.method.experiment import subgroup_comparison
from webmining.method.history import HISTORY_COLUMNS, history_features
from webmining.ml.data import feature_columns, load_modelling_frame, split_frames, to_matrix
from webmining.ml.gradient_boosting.model import build as build_gbm
from webmining.ml.importance import group_permutation_importance
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.ml.robustness import paired_auc_difference
from webmining.paths import ML_DIR, PROCESSED

OUT_DIR = PROCESSED / "method"
DEFAULT = "default: k = 5, L = 1"


def _variants() -> list[dict]:
    full = list(HISTORY_COLUMNS)
    return [
        {"name": DEFAULT, "k": 5.0, "lag": 1, "normalize": True, "cols": full},
        {"name": "k = 1", "k": 1.0, "lag": 1, "normalize": True, "cols": full},
        {"name": "k = 20", "k": 20.0, "lag": 1, "normalize": True, "cols": full},
        {"name": "L = 0", "k": 5.0, "lag": 0, "normalize": True, "cols": full},
        {"name": "L = 2", "k": 5.0, "lag": 2, "normalize": True, "cols": full},
        {"name": "publisher names not normalized", "k": 5.0, "lag": 1, "normalize": False,
         "cols": full},
        {"name": "only hist_rate (no missing flag, no count)", "k": 5.0, "lag": 1,
         "normalize": True, "cols": ["hist_rate"]},
        {"name": "only hist_missing (flag alone)", "k": 5.0, "lag": 1, "normalize": True,
         "cols": ["hist_missing"]},
    ]


def main() -> int:
    banner("METHOD · STEP 5 · sensitivity, importance, Brier")
    cfg = load_config()["ml"]
    seed = int(cfg["random_seed"])
    reps = int(cfg["bootstrap_reps"])
    reps_perm = int(cfg["permutation_repeats"])
    params_path = ML_DIR / "gradient_boosting" / "best_params.json"
    pred_path = ML_DIR / "gradient_boosting" / "test_predictions.parquet"
    for path in (params_path, pred_path):
        if not path.is_file():
            warn(f"Missing {path}")
            return 1

    frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    train, test = split_frames(frame)
    base_cols = feature_columns(frame)
    params = json.loads(params_path.read_text(encoding="utf-8"))
    prior = float(train["y"].mean())

    pred = pd.read_parquet(pred_path)
    if not np.array_equal(pred["app_id"].to_numpy(), test["app_id"].to_numpy()):
        warn("Test order does not match saved GBM predictions")
        return 1
    y_test = test["y"].to_numpy()
    p_base = pred["proba"].to_numpy()

    section("1. Variants (each compared with GBM hướng 4 on the same test set)")
    rows = []
    default_model = None
    default_cols = None
    default_test = None
    for v in _variants():
        hist = history_features(frame, k=v["k"], lag=v["lag"], prior=prior,
                                normalize=v["normalize"])
        full = pd.concat([frame, hist], axis=1)
        cols = base_cols + v["cols"]
        tr = full[full["split_time"] == "train"]
        te = full[full["split_time"] == "test"]
        model = build_gbm(seed).set_params(**params).fit(to_matrix(tr, cols), tr["y"])
        p = model.predict_proba(to_matrix(te, cols))[:, 1]
        covered = (te["hist_missing"] == 0).to_numpy()

        diff, lo, hi = paired_auc_difference(y_test, p, p_base, reps=reps, seed=seed)
        cov = subgroup_comparison(y_test, p, p_base, covered, reps=reps, seed=seed)
        unc = subgroup_comparison(y_test, p, p_base, ~covered, reps=reps, seed=seed)
        rows.append({
            "variant": v["name"],
            "auc": float(roc_auc_score(y_test, p)),
            "diff": diff, "diff_lo": lo, "diff_hi": hi,
            "covered_diff": cov["diff"], "covered_lo": cov["diff_lo"], "covered_hi": cov["diff_hi"],
            "uncovered_diff": unc["diff"], "uncovered_lo": unc["diff_lo"],
            "uncovered_hi": unc["diff_hi"],
            "brier": float(brier_score_loss(y_test, p)),
        })
        if v["name"] == DEFAULT:
            default_model, default_cols, default_test = model, cols, te

    df = pd.DataFrame(rows)
    table(
        ["variant", "AUC", "diff", "KTC lo", "KTC hi", "covered diff", "uncovered diff",
         "uncov lo", "uncov hi", "Brier"],
        [[r.variant, r.auc, r.diff, r.diff_lo, r.diff_hi, r.covered_diff, r.uncovered_diff,
          r.uncovered_lo, r.uncovered_hi, r.brier] for r in df.itertuples(index=False)],
    )

    section("2. Brier score, default vs GBM hướng 4")
    brier_base = float(brier_score_loss(y_test, p_base))
    brier_default = float(df.loc[df["variant"] == DEFAULT, "brier"].iloc[0])
    kv([("Brier proposed (default)", brier_default), ("Brier GBM hướng 4", brier_base)])

    section("3. Permutation importance, default model on test")
    cols = default_cols
    groups = {
        "history (hist_rate, hist_n, hist_missing)": list(HISTORY_COLUMNS),
        "price_cents": ["price_cents"],
        "release_year": ["release_year"],
        "genre_* (all genres)": [c for c in cols if c.startswith("genre_")],
    }
    imp = group_permutation_importance(
        default_model, to_matrix(default_test, cols), default_test["y"], groups,
        n_repeats=reps_perm, seed=seed,
    )
    table(["group", "AUC drop", "std"],
          [[r.group, r.auc_drop_mean, r.auc_drop_std] for r in imp.itertuples(index=False)])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "sensitivity.csv", index=False)
    imp.to_csv(OUT_DIR / "importance.csv", index=False)
    # Tỷ lệ success theo nhóm có/không có lịch sử, và nhà phát hành rỗng trong nhóm không có lịch sử
    default_cov = (default_test["hist_missing"] == 0).to_numpy()
    train_cov = (
        pd.concat([frame, history_features(frame, k=5.0, lag=1, prior=prior)], axis=1)
        .loc[train.index, "hist_missing"].to_numpy() == 0
    )
    unc_pub = test["publisher"].fillna("").astype(str).str.strip().to_numpy()
    blank = (unc_pub == "") & ~default_cov
    named_unc = (unc_pub != "") & ~default_cov
    outcome = {
        "train_success_covered": float(train["y"].to_numpy()[train_cov].mean()),
        "train_success_uncovered": float(train["y"].to_numpy()[~train_cov].mean()),
        "test_success_covered": float(y_test[default_cov].mean()),
        "test_success_uncovered": float(y_test[~default_cov].mean()),
        "test_uncovered_blank_publisher_n": int(blank.sum()),
        "test_uncovered_blank_publisher_success": float(y_test[blank].mean()),
        "test_uncovered_named_publisher_n": int(named_unc.sum()),
        "test_uncovered_named_publisher_success": float(y_test[named_unc].mean()),
    }
    section("4. Outcome rates by history coverage")
    table(["measure", "value"], [[k, v] for k, v in outcome.items()])

    section("5. Output")
    summary = {
        "outcome_rates": outcome,
        "default_variant": DEFAULT,
        "brier_proposed_default": brier_default,
        "brier_gbm_huong4": brier_base,
        "n_variants": int(len(df)),
    }
    (OUT_DIR / "sensitivity.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    kv([("sensitivity", OUT_DIR / "sensitivity.csv"), ("importance", OUT_DIR / "importance.csv")])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
