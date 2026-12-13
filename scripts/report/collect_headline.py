"""Gom các số đếm chính và tham số cấu hình vào data/processed/headline.json.

Các tài liệu viết tay dẫn số từ file này; tests/report/test_numbers.py kiểm tra chúng khớp.
Cách dùng: uv run python scripts/report/collect_headline.py
"""

from __future__ import annotations

import json
import sys

import pandas as pd

from webmining.config import load_config
from webmining.network.graphs import build_cooccurrence_graph
from webmining.paths import (
    BEHAVIOUR_DIR,
    LABELS_PARQUET,
    NETWORK_DIR,
    PROCESSED,
    RAW_STEAMSPY,
    TEXT_DIR,
)


def main() -> int:
    cfg = load_config()
    out: dict[str, float] = {}

    games = pd.read_parquet(NETWORK_DIR / "games.parquet")
    out["games_in_network_population"] = len(games)
    out["games_without_tag"] = int((games["n_tags"] == 0).sum())
    out["games_without_genre"] = int((games["n_genres"] == 0).sum())
    out["steamspy_files"] = len(list(RAW_STEAMSPY.glob("*.json.gz")))

    labels = pd.read_parquet(LABELS_PARQUET)
    for name, n in labels["label"].value_counts().items():
        out[f"labels_{name}"] = int(n)
    out["labels_labelled_total"] = int((labels["label"] != "unlabelled").sum())

    import sqlite3

    from webmining.paths import STATE_DB

    conn = sqlite3.connect(f"file:{STATE_DB}?mode=ro", uri=True)
    try:
        pages, saved = conn.execute(
            "SELECT SUM(pages), SUM(reviews_saved) FROM review_progress"
        ).fetchone()
    finally:
        conn.close()
    out["review_pages_total"] = int(pages)
    out["reviews_saved_total"] = int(saved)

    tag_pairs = pd.read_parquet(NETWORK_DIR / "game_tag.parquet")
    genre_pairs = pd.read_parquet(NETWORK_DIR / "game_genre.parquet")
    out["tag_pairs"] = len(tag_pairs)
    out["genre_pairs"] = len(genre_pairs)
    population = len(games)
    out["genre_edges_nocut"] = build_cooccurrence_graph(
        genre_pairs, "genre", population
    ).number_of_edges()
    out["tag_edges_nocut"] = build_cooccurrence_graph(
        tag_pairs, "tag", population
    ).number_of_edges()
    out["tag_nodes_nocut"] = build_cooccurrence_graph(
        tag_pairs, "tag", population
    ).number_of_nodes()

    ext = json.loads((TEXT_DIR / "extract_summary.json").read_text(encoding="utf-8"))
    out["text_reviews_read"] = ext["reviews_read"]
    out["text_reviews_dedup"] = ext["reviews_after_dedup"]
    out["text_duplicates"] = ext["duplicates_dropped"]
    out["text_english"] = ext["english"]
    out["text_unknown_lang"] = ext["lang_counts"].get("unknown", 0)
    out["text_games_population"] = ext["games_in_population"]
    en = pd.read_parquet(TEXT_DIR / "reviews.parquet", columns=["app_id", "lang"])
    en = en[en["lang"] == "en"]
    out["text_capped_20_reviews"] = int(en.groupby("app_id").head(20).shape[0])

    beh = json.loads((BEHAVIOUR_DIR / "extract_summary.json").read_text(encoding="utf-8"))
    out["behaviour_reviews_dedup"] = beh["reviews_after_dedup"]

    for key in ("max_features", "tfidf_max_features"):
        if key in cfg["text"]:
            out[key] = cfg["text"][key]
    out["tfidf_max_features"] = cfg["text"]["tfidf_max_features"]
    out["nmf_topics"] = cfg["text"]["nmf_topics"]
    out["min_reviews_label"] = cfg["analysis"]["success"]["min_reviews_label"]

    (PROCESSED / "headline.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
