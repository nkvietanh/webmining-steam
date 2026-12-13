"""Huấn luyện rừng ngẫu nhiên (hướng 4, Phần 4).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/random_forest/train.py

Đầu ra: data/processed/ml/random_forest/ và report/ml/random_forest/ket_qua.md.
"""

from __future__ import annotations

from webmining.config import load_config
from webmining.ml.random_forest.model import SPEC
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
