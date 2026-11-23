"""Dựng tập review cho mọi game có thể thuộc nhóm so sánh ở một biến thể nhãn nào đó.

Đầu ra:
  data/processed/sensitivity/game_label_variants.parquet  nhãn của từng game theo từng biến thể
  data/processed/sensitivity/reviews_union.parquet        review đã làm sạch, có ngôn ngữ, hành vi

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/sensitivity/build_union.py
"""

from __future__ import annotations

import gzip
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from webmining.config import load_config
from webmining.network.outcomes import compute_labels, load_review_frame
from webmining.paths import LABELS_PARQUET, RAW_REVIEWS, SENSITIVITY_DIR, STATE_DB
from webmining.sensitivity.variants import label_variants
from webmining.text.clean import clean_text, detect_language
from webmining.text.extract import drop_duplicate_reviews

FIELDS = [
    "app_id",
    "recommendationid",
    "review_text",
    "voted_up",
    "votes_up",
    "weighted_vote_score",
    "comment_count",
    "steam_purchase",
    "received_for_free",
    "written_during_early_access",
    "primarily_steam_deck",
    "refunded",
    "author_num_reviews",
    "playtime_at_review",
    "playtime_forever",
    "playtime_last_two_weeks",
    "timestamp_created",
    "review_chars",
    "review_words",
]


def union_app_ids(cfg_succ: dict) -> tuple[pd.DataFrame, list[str]]:
    """Nhãn của mọi game theo từng biến thể. Trả về (bảng nhãn dài, danh sách app_id hợp)."""
    frame = load_review_frame(STATE_DB)
    rows = []
    for v in label_variants():
        lab = compute_labels(
            frame,
            min_reviews=int(cfg_succ["min_reviews_label"]),
            top_quantile=float(cfg_succ["popularity_top_quantile"]),
            bottom_quantile=float(cfg_succ["failure_popularity_bottom_quantile"]),
            wilson_threshold=float(v["wilson_threshold"]),
            failure_positive_ratio=float(cfg_succ["failure_positive_ratio"]),
            rank_population=v["rank_population"],
            conflict=v["conflict"],
        )
        lab = lab.assign(variant=v["id"])
        rows.append(
            lab[["app_id", "variant", "label", "release_year", "total_reviews", "total_positive"]]
        )
    long = pd.concat(rows, ignore_index=True)
    keep = long[long["label"].isin(["success", "failure"])]
    return long, sorted(keep["app_id"].unique().tolist())


def iter_rows(app_ids: set[int]):
    for app_dir in sorted(RAW_REVIEWS.iterdir()):
        if not app_dir.is_dir() or not app_dir.name.isdigit() or int(app_dir.name) not in app_ids:
            continue
        for page in sorted(app_dir.glob("p*.json.gz")):
            with gzip.open(page, "rt", encoding="utf-8") as fh:
                data = json.load(fh)
            for r in data.get("reviews") or []:
                author = r.get("author") or {}
                text = clean_text(r.get("review"))
                row = {
                    "app_id": int(app_dir.name),
                    "recommendationid": str(r.get("recommendationid")),
                    "review_text": text,
                    "voted_up": bool(r.get("voted_up")),
                    "votes_up": int(r.get("votes_up") or 0),
                    "weighted_vote_score": float(r.get("weighted_vote_score") or 0.0),
                    "comment_count": int(r.get("comment_count") or 0),
                    "steam_purchase": bool(r.get("steam_purchase")),
                    "received_for_free": bool(r.get("received_for_free")),
                    "written_during_early_access": bool(r.get("written_during_early_access")),
                    "primarily_steam_deck": bool(r.get("primarily_steam_deck")),
                    "refunded": bool(r.get("refunded")),
                    "author_num_reviews": author.get("num_reviews"),
                    "playtime_at_review": author.get("playtime_at_review"),
                    "playtime_forever": author.get("playtime_forever"),
                    "playtime_last_two_weeks": author.get("playtime_last_two_weeks"),
                    "timestamp_created": int(r.get("timestamp_created") or 0),
                    "review_chars": len(text),
                    "review_words": len(text.split()),
                }
                yield row


def _detect_chunk(args):
    texts, min_chars = args
    return [detect_language(t, min_chars=min_chars) for t in texts]


def detect_all(texts: list[str], min_chars: int, workers: int):
    chunk = 5000
    jobs = [(texts[i : i + chunk], min_chars) for i in range(0, len(texts), chunk)]
    langs, probs = [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for result in pool.map(_detect_chunk, jobs):
            for lang, prob in result:
                langs.append(lang)
                probs.append(prob)
    return langs, probs


def main() -> int:
    cfg = load_config()
    text_cfg = cfg["text"]
    succ = cfg["analysis"]["success"]
    if not LABELS_PARQUET.is_file():
        print("Thiếu game_labels.parquet. Chạy bước phân tích mạng trước.", file=sys.stderr)
        return 1
    started = time.monotonic()
    SENSITIVITY_DIR.mkdir(parents=True, exist_ok=True)

    long, app_ids = union_app_ids(succ)
    long.to_parquet(SENSITIVITY_DIR / "game_label_variants.parquet", index=False)
    print(f"Game thuộc nhóm so sánh ở ít nhất một biến thể: {len(app_ids):,}", flush=True)

    # Kiểm tra: biến thể mặc định phải khớp với game_labels.parquet đang dùng.
    default_id = next(v["id"] for v in label_variants() if v["is_default"])
    default_now = long[long["variant"] == default_id].set_index("app_id")["label"]
    ref = pd.read_parquet(LABELS_PARQUET).set_index("app_id")["label"]
    common = default_now.index.intersection(ref.index)
    mismatch = int((default_now.loc[common] != ref.loc[common]).sum())
    if mismatch:
        print(f"Cảnh báo: {mismatch} game khác nhãn mặc định", file=sys.stderr)
        return 1

    rows = list(iter_rows(set(app_ids)))
    frame = pd.DataFrame(rows)
    print(f"Đọc {len(frame):,} review", flush=True)
    frame, dropped = drop_duplicate_reviews(frame)
    langs, probs = detect_all(
        frame["review_text"].tolist(),
        int(text_cfg["min_chars_for_lang"]),
        int(text_cfg["lang_workers"]),
    )
    frame["lang"] = langs
    frame["lang_prob"] = probs
    frame[FIELDS + ["lang", "lang_prob"]].to_parquet(
        SENSITIVITY_DIR / "reviews_union.parquet", index=False
    )
    summary = {
        "variants": len(label_variants()),
        "games_union": len(app_ids),
        "reviews_after_dedup": int(len(frame)),
        "duplicates_dropped": int(dropped),
        "english": int((frame["lang"] == "en").sum()),
    }
    (SENSITIVITY_DIR / "union_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(f"Ghi xong ({time.monotonic() - started:.0f}s): {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
