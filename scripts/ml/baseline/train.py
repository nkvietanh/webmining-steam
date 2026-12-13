"""Huấn luyện hai mô hình cơ sở (hướng 4, Phần 4): tỷ lệ train và chỉ năm phát hành.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/baseline/train.py

Đầu ra: data/processed/ml/baseline/{prior,year}/ và report/ml/baseline/{prior,year}/ket_qua.md.
"""

from __future__ import annotations

from webmining.config import load_config
from webmining.ml.baseline.model import SPECS
from webmining.ml.runner import run_from_script
from webmining.paths import ML_DIR, REPORT

FEATURES = ML_DIR / "features.parquet"
SPLITS = ML_DIR / "splits.parquet"


def main() -> int:
    cfg = load_config()["ml"]
    code = 0
    for spec in SPECS:
        code |= run_from_script(
            spec, FEATURES, SPLITS,
            out_root=ML_DIR, report_root=REPORT / "ml", cfg=cfg,
        )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
