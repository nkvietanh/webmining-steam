"""Baseline học có giám sát cho khuyến nghị (voted_up) để so với VADER (hướng 2).

TF-IDF + hồi quy logistic, kiểm định chéo 5 lần theo tầng. Đây là baseline trên cùng tập review
tiếng Anh của nhóm success/failure, nên có thể so sánh trực tiếp với VADER.

Đầu ra: data/processed/text/supervised_baseline.csv và supervised_summary.json.
Cách dùng: uv run python scripts/text/supervised_baseline.py
"""

from __future__ import annotations

import json
import sys

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from webmining.config import load_config
from webmining.paths import TEXT_DIR

TOKEN_PATTERN = r"(?u)\b[a-zA-Z][a-zA-Z']+\b"


def main() -> int:
    cfg = load_config()["text"]
    src = TEXT_DIR / "reviews.parquet"
    if not src.is_file():
        print("Thiếu reviews.parquet. Chạy scripts/text/extract_reviews.py trước.", file=sys.stderr)
        return 1
    frame = pd.read_parquet(src)
    en = frame[frame["lang"] == "en"].reset_index(drop=True)
    y = en["voted_up"].astype(int).to_numpy()
    vec = TfidfVectorizer(
        lowercase=True,
        token_pattern=TOKEN_PATTERN,
        ngram_range=(1, 2),
        min_df=int(cfg["tfidf_min_df"]),
        max_df=float(cfg["tfidf_max_df"]),
        max_features=int(cfg["tfidf_max_features"]),
        stop_words="english",
    )
    x = vec.fit_transform(en["review_text"].tolist())

    rows = []
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    for fold, (tr, te) in enumerate(skf.split(x, y), start=1):
        model = LogisticRegression(max_iter=2000, C=1.0)
        model.fit(x[tr], y[tr])
        prob = model.predict_proba(x[te])[:, 1]
        rows.append(
            {
                "fold": fold,
                "auc": roc_auc_score(y[te], prob),
                "accuracy": accuracy_score(y[te], (prob >= 0.5).astype(int)),
                "baseline_majority": max(y[te].mean(), 1 - y[te].mean()),
            }
        )
    df = pd.DataFrame(rows)
    df.to_csv(TEXT_DIR / "supervised_baseline.csv", index=False)
    summary = {
        "n_reviews": int(len(en)),
        "auc_mean": float(df["auc"].mean()),
        "auc_sd": float(df["auc"].std(ddof=1)),
        "accuracy_mean": float(df["accuracy"].mean()),
        "accuracy_sd": float(df["accuracy"].std(ddof=1)),
        "baseline_majority_mean": float(df["baseline_majority"].mean()),
    }
    (TEXT_DIR / "supervised_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
