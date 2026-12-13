"""Tạo chia train/test cho hướng 4 (Phần 3).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/make_splits.py

Đọc data/processed/ml/features.parquet và ml.test_cut_year trong configs/default.yaml.
Ghi:
  data/processed/ml/splits.parquet      app_id, split_time (train/test), group_fold (0..k-1)
  data/processed/ml/split_summary.csv   số game và tỷ lệ success/failure mỗi tập
"""

from __future__ import annotations

import sys

import pandas as pd

from webmining.config import load_config
from webmining.ml.splits import group_folds, split_summary, suggest_cut_year, time_split
from webmining.paths import ML_DIR

SUMMARY_HEADERS = {
    "tập": "set",
    "số game": "games",
    "success": "success",
    "failure": "failure",
    "tỷ lệ success": "success rate",
}

FEATURES = ML_DIR / "features.parquet"
SPLITS = ML_DIR / "splits.parquet"
SUMMARY = ML_DIR / "split_summary.csv"


def main() -> int:
    if not FEATURES.is_file():
        print(f"Missing {FEATURES}. Run scripts/ml/extract_features.py first.", file=sys.stderr)
        return 1

    cfg = load_config()["ml"]
    frame = pd.read_parquet(FEATURES)

    cut = int(cfg["test_cut_year"])
    suggested = suggest_cut_year(frame)
    if cut != suggested:
        print(
            f"Warning: test_cut_year={cut} differs from suggested year {suggested}",
            file=sys.stderr,
        )

    train_mask, test_mask = time_split(frame, cut)
    splits = pd.DataFrame(
        {
            "app_id": frame["app_id"],
            "split_time": ["train" if t else "test" for t in train_mask],
            "group_fold": -1,
        }
    )
    for fold, (_, test_idx) in enumerate(group_folds(frame, cfg["group_kfold_splits"])):
        splits.loc[splits.index[test_idx], "group_fold"] = fold
    splits.to_parquet(SPLITS, index=False)

    summary = split_summary(
        frame,
        {
            "all": pd.Series(True, index=frame.index),
            f"train (< {cut})": train_mask,
            f"test (>= {cut})": test_mask,
        },
    )
    summary.to_csv(SUMMARY, index=False)

    print(f"Cut year: {cut} (suggested: {suggested})")
    printable = summary.rename(columns=SUMMARY_HEADERS)
    print(printable.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"Wrote {SPLITS}")
    print(f"Wrote {SUMMARY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
