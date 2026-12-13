"""Huấn luyện hồi quy logistic (hướng 4, Phần 4).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/logreg/train.py

Đầu ra: data/processed/ml/logreg/ và report/ml/logreg/ket_qua.md.
"""

from __future__ import annotations

from webmining.config import load_config
from webmining.ml.logreg.model import SPEC
from webmining.ml.runner import run_from_script
from webmining.paths import ML_DIR, REPORT

FEATURES = ML_DIR / "features.parquet"
SPLITS = ML_DIR / "splits.parquet"


def main() -> int:
    return run_from_script(
        SPEC, FEATURES, SPLITS,
        out_root=ML_DIR, report_root=REPORT / "ml", cfg=load_config()["ml"],
    )


if __name__ == "__main__":
    raise SystemExit(main())
