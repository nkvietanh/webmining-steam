"""Tạo tài liệu cho hai việc cần người đọc (hướng 2): đặt tên chủ đề và mã hóa lỗi VADER.

Đầu ra (data/processed/text/human/):
  topic_naming_sample.csv     30 review mỗi chủ đề, hai cột tên để hai thành viên điền độc lập
  vader_error_codebook.csv    100 ca VADER sai, cột nhóm lỗi để mã hóa độc lập
  codebook.md                 bảng mã nhóm lỗi và quy tắc đặt tên chủ đề

Sau khi điền, chạy scripts/text/score_human_tasks.py để tính độ đồng thuận.
Cách dùng: uv run python scripts/text/make_human_tasks.py
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

from webmining.config import load_config
from webmining.paths import TEXT_DIR

OUT = TEXT_DIR / "human"
TOKEN_PATTERN = r"(?u)\b[a-zA-Z][a-zA-Z']+\b"
CODEBOOK = [
    ("MIA", "Mỉa mai hoặc châm biếm: lời khen mang nghĩa chê"),
    ("SLANG", "Từ lóng hoặc thuật ngữ game không có trong từ điển VADER (peak, goat, cracked)"),
    ("MIXED", "Khen và chê trong cùng review, điểm VADER lệch về phía khen"),
    ("SHORT", "Review quá ngắn để có tín hiệu cảm xúc"),
    ("NEUTRAL", "Mô tả trung tính nhưng người viết khuyến nghị (hoặc ngược lại)"),
    ("OTHER", "Lý do khác, ghi chú trong cột ghi chú"),
]


def main() -> int:
    cfg = load_config()["text"]
    src = TEXT_DIR / "reviews.parquet"
    scores = TEXT_DIR / "vader_scores.parquet"
    if not src.is_file() or not scores.is_file():
        print("Thiếu reviews.parquet hoặc vader_scores.parquet.", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)

    frame = pd.read_parquet(src)
    en = frame[frame["lang"] == "en"].reset_index(drop=True)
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
    w = NMF(
        n_components=int(cfg["nmf_topics"]), init="nndsvdar", random_state=0, max_iter=400
    ).fit_transform(x)
    share = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-12)

    rows = []
    for t in range(share.shape[1]):
        # Mẫu ngẫu nhiên trong các review có chủ đề t là chủ đề chiếm tỷ lệ cao nhất.
        dominant = np.where(np.argmax(share, axis=1) == t)[0]
        pick = rng.choice(dominant, size=min(30, len(dominant)), replace=False)
        for i in pick:
            rows.append(
                {
                    "chu_de": t + 1,
                    "recommendationid": en.loc[i, "recommendationid"],
                    "review_text": en.loc[i, "review_text"][:400],
                    "ten_thanh_vien_A": "",
                    "ten_thanh_vien_B": "",
                }
            )
    pd.DataFrame(rows).to_csv(OUT / "topic_naming_sample.csv", index=False)

    vs = pd.read_parquet(scores)
    text = en[["recommendationid", "review_text"]].assign(
        recommendationid=lambda d: d["recommendationid"].astype(str)
    )
    vs["recommendationid"] = vs["recommendationid"].astype(str)
    merged = vs.merge(text, on="recommendationid", how="left")
    thr = float(cfg["vader_threshold"])
    merged["pred"] = (merged["compound"] >= thr).astype(int)
    errors = merged[merged["pred"] != merged["voted_up"]]
    sample = errors.sample(n=min(100, len(errors)), random_state=0)
    sample = sample.assign(review_text=sample["review_text"].str.slice(0, 400))
    codebook_rows = sample[
        ["recommendationid", "label", "voted_up", "compound", "review_text"]
    ].copy()
    codebook_rows["nhom_loi_A"] = ""
    codebook_rows["nhom_loi_B"] = ""
    codebook_rows["ghi_chu"] = ""
    codebook_rows.to_csv(OUT / "vader_error_codebook.csv", index=False)

    lines = [
        "# Bảng mã hóa lỗi VADER và quy tắc đặt tên chủ đề",
        "",
        "## Nhóm lỗi (mỗi ca chọn một nhóm chính)",
        "",
    ]
    lines += [f"- **{code}**: {desc}" for code, desc in CODEBOOK]
    lines += [
        "",
        "## Quy tắc đặt tên chủ đề",
        "- Mỗi thành viên đọc 30 review của chủ đề và đặt tên ngắn (2 đến 4 từ) mà không trao đổi.",
        "- Đồng thuận: hai tên khớp nếu cùng một khái niệm chính, không cần trùng từng chữ.",
        "- Các chủ đề có tên lệch nhau được thảo luận và ghi lý do vào bảng.",
    ]
    (OUT / "codebook.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Ghi {len(rows)} dòng đặt tên chủ đề và {len(codebook_rows)} ca lỗi VADER vào {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
