"""Gộp kết quả các mô hình thành bảng so sánh (hướng 4, Phần 4).

Cách dùng (từ thư mục gốc dự án, chạy sau các script huấn luyện):
  uv run python scripts/ml/compare.py

Ghi data/processed/ml/model_comparison.csv và report/ml/ket_qua_so_sanh.md.
"""

from __future__ import annotations

import sys

from webmining.ml.compare import load_comparison, write_comparison
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.paths import ML_DIR, REPORT


def main() -> int:
    banner("MODEL COMPARISON")
    df = load_comparison(ML_DIR)
    missing = df.loc[~df["đã chạy"], "tên"].tolist()
    section("Results on test set")
    if missing:
        warn(f"No results yet: {', '.join(missing)}")
    shown = df[df["đã chạy"]]
    if shown.empty:
        warn("No model has finished. Run the training scripts first.")
        return 1
    table(
        ["model", "AUC", "AUC CI low", "AUC CI high", "F1", "accuracy"],
        [
            [r["tên"], r["auc"], r["auc_lo"], r["auc_hi"], r["f1"], r["accuracy"]]
            for _, r in shown.iterrows()
        ],
    )
    write_comparison(
        df,
        csv_path=ML_DIR / "model_comparison.csv",
        report_path=REPORT / "ml" / "ket_qua_so_sanh.md",
    )
    section("Outputs")
    kv(
        [
            ("table", ML_DIR / "model_comparison.csv"),
            ("report", REPORT / "ml" / "ket_qua_so_sanh.md"),
        ]
    )
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
