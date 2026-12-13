"""Xây bảng đặc trưng cho game có nhãn (hướng 4, Phần 2).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/ml/extract_features.py

Đọc data/processed/network/{games,game_labels,game_genre}.parquet và
data/processed/ml/raw_fields.parquet (chạy scripts/ml/extract_raw_fields.py trước).
Ghi data/processed/ml/features.parquet. Giá trị thiếu được giữ nguyên ở đây,
điền bằng trung vị train ở Phần 3.
"""

from __future__ import annotations

import sys

import pandas as pd

from webmining.config import load_config
from webmining.ml.features import (
    OTHER_GENRE_COLUMN,
    build_feature_table,
    genre_column,
    top_genres,
)
from webmining.paths import ML_DIR, NETWORK_DIR

GAMES = NETWORK_DIR / "games.parquet"
LABELS = NETWORK_DIR / "game_labels.parquet"
GENRES = NETWORK_DIR / "game_genre.parquet"
RAW_FIELDS = ML_DIR / "raw_fields.parquet"
OUT = ML_DIR / "features.parquet"


def main() -> int:
    for path in (GAMES, LABELS, GENRES, RAW_FIELDS):
        if not path.is_file():
            print(f"Missing {path}", file=sys.stderr)
            return 1

    top_n = load_config()["ml"]["top_genres"]

    labels = pd.read_parquet(LABELS)
    labelled = labels[labels["label"].isin(["success", "failure"])]
    games = pd.read_parquet(GAMES)
    raw = pd.read_parquet(RAW_FIELDS)
    genre_pairs = pd.read_parquet(GENRES)

    base = (
        labelled.merge(games[["app_id", "developer", "publisher", "price_cents", "n_genres"]],
                       on="app_id", how="left")
        .merge(raw, on="app_id", how="left")
    )
    if len(base) != len(labelled):
        print("Row count after merge does not match labelled games", file=sys.stderr)
        return 1

    genres = top_genres(genre_pairs, set(base["app_id"]), top_n)
    frame = build_feature_table(base, genre_pairs, genres)

    ML_DIR.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(OUT, index=False)

    print(f"Wrote {OUT}")
    print(f"  labelled games          {len(frame):,}")
    print(f"  success / failure       {(frame['label'] == 'success').sum():,} / "
          f"{(frame['label'] == 'failure').sum():,}")
    print(f"  columns                 {frame.shape[1]:,}")
    print(f"  top {top_n} genres:")
    for genre in genres:
        print(f"    {genre_column(genre):<28} {int(frame[genre_column(genre)].sum()):,}")
    print(f"  {OTHER_GENRE_COLUMN:<28} {int(frame[OTHER_GENRE_COLUMN].sum()):,}")
    print(f"  missing price_cents     {int(frame['price_cents'].isna().sum()):,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
