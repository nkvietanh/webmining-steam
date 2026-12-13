"""Đọc lại discount và cờ nền tảng từ raw cho game có nhãn (hướng 4).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/extract_raw_fields.py

Đọc data/processed/network/game_labels.parquet (chỉ game success hoặc failure),
data/raw/steamspy/ và data/raw/store/. Ghi data/processed/ml/raw_fields.parquet.
"""

from __future__ import annotations

import sys

import pandas as pd

from webmining.ml.raw_fields import extract_raw_fields
from webmining.paths import LABELS_PARQUET, ML_DIR, RAW_STEAMSPY, RAW_STORE


def main() -> int:
    if not LABELS_PARQUET.is_file():
        print(f"Missing {LABELS_PARQUET}. Run scripts/network/analyze_network.py first.",
              file=sys.stderr)
        return 1

    labels = pd.read_parquet(LABELS_PARQUET)
    labelled = labels.loc[labels["label"].isin(["success", "failure"]), "app_id"]
    app_ids = sorted(int(a) for a in labelled)

    frame, summary = extract_raw_fields(app_ids, RAW_STEAMSPY, RAW_STORE)

    ML_DIR.mkdir(parents=True, exist_ok=True)
    out = ML_DIR / "raw_fields.parquet"
    frame.to_parquet(out, index=False)

    print(f"Wrote {out}")
    print(f"  labelled games            {summary['games']:,}")
    print(f"  missing SteamSpy file     {summary['missing_steamspy']:,}")
    print(f"  missing store file        {summary['missing_store']:,}")
    print(f"  store not successful      {summary['store_not_success']:,}")
    print(f"  discount > 0              {int((frame['discount_pct'] > 0).sum()):,}")
    print(f"  with Mac                  {int(frame['has_mac'].sum()):,}")
    print(f"  with Linux                {int(frame['has_linux'].sum()):,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
