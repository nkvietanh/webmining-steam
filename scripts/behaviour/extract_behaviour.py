"""Trích xuất trường hành vi của review (hướng 3) cho nhóm game success và failure.

Đầu vào: data/raw/reviews/, data/processed/network/game_labels.parquet, configs/default.yaml (mục behaviour).
Đầu ra: data/processed/behaviour/reviews_behaviour.parquet, một dòng mỗi review (đã khử trùng).

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/behaviour/extract_behaviour.py
"""

from __future__ import annotations

import sys
import time

import pandas as pd

from webmining.behaviour.extract import iter_behaviour_rows, to_frame
from webmining.config import load_config
from webmining.paths import ROOT
from webmining.text.extract import drop_duplicate_reviews

RAW_REVIEWS = ROOT / "data" / "raw" / "reviews"
LABELS = ROOT / "data" / "processed" / "network" / "game_labels.parquet"
OUT_DIR = ROOT / "data" / "processed" / "behaviour"


def main() -> int:
    cfg = load_config()["behaviour"]
    if not LABELS.is_file():
        print(
            "Thiếu game_labels.parquet. Chạy scripts/network/analyze_network.py trước.",
            file=sys.stderr,
        )
        return 1
    labels = pd.read_parquet(LABELS)
    population = labels[labels["label"].isin(cfg["population_labels"])]
    label_of = dict(zip(population["app_id"], population["label"], strict=True))
    print(f"Game trong nhóm so sánh: {len(population):,}")

    started = time.monotonic()
    frame = to_frame(iter_behaviour_rows(RAW_REVIEWS, population["app_id"].tolist()))
    read_count = len(frame)
    frame, dropped = drop_duplicate_reviews(frame)
    frame["label"] = frame["app_id"].map(label_of)
    frame["success"] = (frame["label"] == "success").astype(int)
    print(f"Đọc {read_count:,} review, bỏ trùng {dropped:,}, còn {len(frame):,}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(OUT_DIR / "reviews_behaviour.parquet", index=False)
    summary = {
        "games_in_population": int(len(population)),
        "reviews_read": int(read_count),
        "duplicates_dropped": int(dropped),
        "reviews_after_dedup": int(len(frame)),
    }
    import json

    (OUT_DIR / "extract_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Ghi {OUT_DIR / 'reviews_behaviour.parquet'} ({time.monotonic() - started:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
