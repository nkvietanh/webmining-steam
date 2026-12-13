"""Bước 3 hướng 5: CV trên train, so sánh có và không có lịch sử nhà phát hành.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/method/cv.py

Chỉ dùng tập train. Tập test không được đụng tới ở bước này.
Siêu tham số: của mô hình tăng cường gradient đã chọn ở hướng 4 (không dò lại).
Ghi data/processed/method/cv_history.csv và cv_stats.json.
"""

from __future__ import annotations

import json
import sys

import numpy as np

from webmining.config import load_config
from webmining.method.cv import cv_history_scores, validation_coverage
from webmining.ml.data import feature_columns, load_modelling_frame, split_frames
from webmining.ml.gradient_boosting.model import build
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.paths import ML_DIR, PROCESSED

K = 5.0
LAG = 1
OUT_CSV = PROCESSED / "method" / "cv_history.csv"
OUT_STATS = PROCESSED / "method" / "cv_stats.json"


def main() -> int:
    banner("METHOD · STEP 3 · CV with fold-aware history (train only)")
    cfg = load_config()["ml"]
    seed = int(cfg["random_seed"])
    n_splits = int(cfg["cv_folds"])
    params_path = ML_DIR / "gradient_boosting" / "best_params.json"
    if not params_path.is_file():
        warn(f"Missing {params_path}. Run scripts/ml/gradient_boosting/train.py first.")
        return 1
    params = json.loads(params_path.read_text(encoding="utf-8"))
    try:
        frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    except FileNotFoundError as exc:
        warn(str(exc))
        return 1
    train, _ = split_frames(frame)
    train = train.reset_index(drop=True)
    base_cols = feature_columns(train)

    section("1. Setup")
    kv([
        ("train games", f"{len(train):,}"),
        ("folds", n_splits),
        ("k, lag", f"{K}, {LAG}"),
        ("fixed GBM params", params),
        ("base features", len(base_cols)),
    ])

    section("2. Why not GroupKFold by publisher: validation coverage")
    group_cov = validation_coverage(train, "group", K, LAG, n_splits, seed)
    strat_cov = validation_coverage(train, "stratified", K, LAG, n_splits, seed)
    table(
        ["fold", "coverage (GroupKFold)", "coverage (stratified)"],
        [[i, g, s] for i, (g, s) in enumerate(zip(group_cov, strat_cov, strict=True))],
    )

    section("3. Cross-validated AUC on train")
    scores = cv_history_scores(train, base_cols, build, params, K, LAG, n_splits, seed)
    table(
        ["fold", "AUC without", "AUC with", "diff", "val coverage"],
        [[int(r.fold), r.auc_without_history, r.auc_with_history, r.diff, r.val_coverage]
         for r in scores.itertuples(index=False)],
    )
    mean_diff = float(scores["diff"].mean())
    sd_diff = float(scores["diff"].std(ddof=1))
    se = sd_diff / np.sqrt(len(scores))
    t_crit = 2.776  # t(0,975; 4 bậc tự do), với 5 fold
    lo, hi = mean_diff - t_crit * se, mean_diff + t_crit * se
    kv([
        ("mean AUC without", float(scores["auc_without_history"].mean())),
        ("mean AUC with", float(scores["auc_with_history"].mean())),
        ("mean paired diff", mean_diff),
        ("sd of diff across folds", sd_diff),
        ("approx. 95% CI of mean diff", f"[{lo:.4f}; {hi:.4f}]"),
    ])

    section("4. Output")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(OUT_CSV, index=False)
    stats = {
        "k": K,
        "lag": LAG,
        "n_splits": n_splits,
        "group_coverage_per_fold": group_cov,
        "stratified_coverage_per_fold": strat_cov,
        "mean_auc_without_history": float(scores["auc_without_history"].mean()),
        "mean_auc_with_history": float(scores["auc_with_history"].mean()),
        "mean_paired_diff": mean_diff,
        "sd_paired_diff": sd_diff,
    }
    OUT_STATS.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    kv([("table", OUT_CSV), ("stats", OUT_STATS)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
