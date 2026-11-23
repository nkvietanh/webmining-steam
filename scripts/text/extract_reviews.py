"""Trích xuất review của nhóm game so sánh cho hướng 2, làm sạch và nhận diện ngôn ngữ.

Đầu vào:
  data/raw/reviews/                  (bước collect.py)
  data/processed/network/game_labels.parquet  (nhãn thành công, từ analyze_network.py)
  configs/default.yaml               mục text

Đầu ra: data/processed/text/reviews.parquet, một dòng mỗi review của game success/failure:
  app_id, recommendationid, review (đã làm sạch), voted_up, votes_up, timestamp_created,
  language_api, lang, lang_prob, label

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/text/extract_reviews.py
"""

from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from webmining.config import load_config
from webmining.paths import ROOT
from webmining.text.clean import clean_text, detect_language
from webmining.text.extract import drop_duplicate_reviews, iter_review_rows, to_frame

RAW_REVIEWS = ROOT / "data" / "raw" / "reviews"
LABELS = ROOT / "data" / "processed" / "network" / "game_labels.parquet"
OUT_DIR = ROOT / "data" / "processed" / "text"


def _detect_chunk(args: tuple[list[str], int]) -> list[tuple[str, float]]:
    texts, min_chars = args
    return [detect_language(t, min_chars=min_chars) for t in texts]


def detect_all(texts: list[str], min_chars: int, workers: int) -> tuple[list[str], list[float]]:
    chunk = 5000
    jobs = [(texts[i : i + chunk], min_chars) for i in range(0, len(texts), chunk)]
    langs: list[str] = []
    probs: list[float] = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for result in pool.map(_detect_chunk, jobs):
            for lang, prob in result:
                langs.append(lang)
                probs.append(prob)
    return langs, probs


def main() -> int:
    cfg = load_config()["text"]
    if not LABELS.is_file() or not RAW_REVIEWS.is_dir():
        print(
            "Thiếu game_labels.parquet hoặc data/raw/reviews. Chạy các bước trước.", file=sys.stderr
        )
        return 1

    labels = pd.read_parquet(LABELS)
    population = labels[labels["label"].isin(cfg["population_labels"])]
    label_of = dict(zip(population["app_id"], population["label"], strict=True))
    print(f"Game trong nhóm so sánh: {len(population):,} ({cfg['population_labels']})")

    started = time.monotonic()
    frame = to_frame(iter_review_rows(RAW_REVIEWS, population["app_id"].tolist()))
    print(f"Đọc review: {len(frame):,} dòng ({time.monotonic() - started:.0f}s)")

    read_count = len(frame)
    frame, dropped = drop_duplicate_reviews(frame)
    print(f"Bỏ trùng recommendationid: {dropped:,} dòng, còn {len(frame):,}")

    frame["review_clean"] = frame["review"].map(clean_text)
    print("Nhận diện ngôn ngữ...", flush=True)
    langs, probs = detect_all(
        frame["review_clean"].tolist(), int(cfg["min_chars_for_lang"]), int(cfg["lang_workers"])
    )
    frame["lang"] = langs
    frame["lang_prob"] = probs
    frame["label"] = frame["app_id"].map(label_of)

    out = frame.rename(columns={"review_clean": "review_text"})[
        [
            "app_id",
            "recommendationid",
            "review_text",
            "voted_up",
            "votes_up",
            "timestamp_created",
            "language_api",
            "lang",
            "lang_prob",
            "label",
        ]
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT_DIR / "reviews.parquet", index=False)
    summary = {
        "games_in_population": int(len(population)),
        "reviews_read": int(read_count),
        "duplicates_dropped": int(dropped),
        "reviews_after_dedup": int(len(out)),
        "lang_counts": {k: int(v) for k, v in out["lang"].value_counts().items()},
        "english": int((out["lang"] == cfg["lang_target"]).sum()),
    }
    (OUT_DIR / "extract_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("Phân bố ngôn ngữ (top 8):")
    for lang, n in out["lang"].value_counts().head(8).items():
        print(f"  {lang:<8} {n:,}")
    print(f"Tiếng Anh (lang = {cfg['lang_target']}): {(out['lang'] == cfg['lang_target']).sum():,}")
    print(f"Ghi: {OUT_DIR / 'reviews.parquet'} ({time.monotonic() - started:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
