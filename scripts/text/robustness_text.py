"""Kiểm chứng kết quả hướng 2: giới hạn review mỗi game, thử số chủ đề khác, phân tích lỗi VADER.

Chạy sau scripts/text/analyze_text.py (dùng lại các hàm của nó).

Đầu ra:
  data/processed/text/robustness/cap_comparison.csv     so sánh với giới hạn review/game
  data/processed/text/robustness/k_sensitivity.csv      chủ đề ở k = 8, 10, 12 so với k = 10
  data/processed/text/robustness/vader_by_length.csv    độ chính xác VADER theo độ dài review
  data/processed/text/robustness/vader_error_examples.csv  ví dụ VADER sai
  data/processed/text/robustness/topic_examples.csv     ví dụ review thuộc mỗi chủ đề (để đặt tên)
  report/text/do_ben.md                                 báo cáo tự sinh

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/text/robustness_text.py
"""

from __future__ import annotations

import sys

import analyze_text as at  # cùng thư mục scripts/text
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from webmining.config import load_config
from webmining.paths import ROOT
from webmining.reporting import md_table
from webmining.text.stats import vader_metrics

PROCESSED = ROOT / "data" / "processed" / "text"
OUT = PROCESSED / "robustness"
REPORT = ROOT / "report" / "text"
CAP = 20  # tối đa số review mỗi game trong bản giới hạn


def cap_per_game(en: pd.DataFrame, cap: int, seed: int) -> pd.DataFrame:
    """Lấy ngẫu nhiên tối đa `cap` review của mỗi game (cố định seed)."""
    shuffled = en.sample(frac=1.0, random_state=seed)
    return shuffled.groupby("app_id", sort=False).head(cap).reset_index(drop=True)


def match_topics(
    words_ref: list[list[str]], words_other: list[list[str]]
) -> list[tuple[int, float]]:
    """Với mỗi chủ đề của tham chiếu, chủ đề khớp nhất (Jaccard tập từ đại diện) và độ khớp."""
    out = []
    for w in words_ref:
        a = set(w)
        best_j, best_i = 0.0, -1
        for i, v in enumerate(words_other):
            b = set(v)
            j = len(a & b) / len(a | b)
            if j > best_j:
                best_j, best_i = j, i
        out.append((best_i, best_j))
    return out


def cap_comparison(en: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    capped = cap_per_game(en, CAP, seed=0)
    print(f"Giới hạn {CAP} review/game: {len(capped):,} review (từ {len(en):,})", flush=True)

    kw_full = at.keywords(en, cfg)
    kw_cap = at.keywords(capped, cfg)
    merged = kw_full[["term", "z"]].merge(
        kw_cap[["term", "z"]], on="term", suffixes=("_full", "_cap")
    )
    rho = spearmanr(merged["z_full"], merged["z_cap"]).statistic
    top_full_s = set(kw_full[kw_full.z > 0].head(20).term)
    top_cap_s = set(kw_cap[kw_cap.z > 0].head(20).term)
    top_full_f = set(kw_full[kw_full.z < 0].sort_values("z").head(20).term)
    top_cap_f = set(kw_cap[kw_cap.z < 0].sort_values("z").head(20).term)

    share_f, words_f, _ = at.nmf_analysis(en, cfg)
    share_c, words_c, _ = at.nmf_analysis(capped, cfg)
    summ_f = at.topic_summary(en, share_f, words_f, cfg)
    summ_c = at.topic_summary(capped, share_c, words_c, cfg)
    match = match_topics(words_f, words_c)

    rows = [
        {
            "kiểm tra": "số review tiếng Anh",
            "toàn bộ": f"{len(en):,}",
            "giới hạn": f"{len(capped):,}",
        },
        {"kiểm tra": "tương quan Spearman của z từ khóa", "toàn bộ": "", "giới hạn": f"{rho:.3f}"},
        {
            "kiểm tra": "20 từ success trùng nhau (trên 20)",
            "toàn bộ": "",
            "giới hạn": str(len(top_full_s & top_cap_s)),
        },
        {
            "kiểm tra": "20 từ failure trùng nhau (trên 20)",
            "toàn bộ": "",
            "giới hạn": str(len(top_full_f & top_cap_f)),
        },
    ]
    vader_full = at.vader_analysis(en, float(cfg["vader_threshold"]))[0]
    vader_cap = at.vader_analysis(capped, float(cfg["vader_threshold"]))[0]
    for name in ("tất cả", "success", "failure"):
        f = vader_full[vader_full["nhóm"] == name].iloc[0]
        c = vader_cap[vader_cap["nhóm"] == name].iloc[0]
        rows.append(
            {
                "kiểm tra": f"VADER AUC ({name})",
                "toàn bộ": f"{f['auc']:.3f}",
                "giới hạn": f"{c['auc']:.3f}",
            }
        )
        rows.append(
            {
                "kiểm tra": f"VADER độ chính xác ({name})",
                "toàn bộ": f"{f['accuracy']:.3f}",
                "giới hạn": f"{c['accuracy']:.3f}",
            }
        )

    topic_rows = []
    for t, (j, sim) in enumerate(match):
        sf = summ_f.iloc[t]
        sc = summ_c.iloc[j] if j >= 0 else None
        topic_rows.append(
            {
                "chủ đề (toàn bộ)": int(sf["chủ đề"]),
                "từ (toàn bộ)": sf["từ đại diện"],
                "chênh lệch toàn bộ": sf["chênh lệch (success - failure)"],
                "chủ đề khớp (giới hạn)": int(sc["chủ đề"]) if sc is not None else "",
                "độ khớp Jaccard": sim,
                "chênh lệch giới hạn": sc["chênh lệch (success - failure)"]
                if sc is not None
                else np.nan,
            }
        )
    tdf = pd.DataFrame(topic_rows)
    tdf.to_csv(OUT / "cap_topics.csv", index=False)
    result = pd.DataFrame(rows)
    result.to_csv(OUT / "cap_comparison.csv", index=False)
    extra = {"topics": tdf, "kw_rho": rho}
    return result, extra


def k_sensitivity(en: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    base = dict(cfg)
    base["nmf_seeds"] = [0]
    results = {}
    for k in (8, 10, 12):
        kc = dict(base)
        kc["nmf_topics"] = k
        share, words, _ = at.nmf_analysis(en, kc)
        results[k] = (at.topic_summary(en, share, words, kc), words)
    ref_summary, ref_words = results[10]
    rows = []
    for k in (8, 12):
        summ, words = results[k]
        for t, (j, sim) in enumerate(match_topics(ref_words, words)):
            rows.append(
                {
                    "k": k,
                    "chủ đề k=10": t + 1,
                    "từ (k=10)": ", ".join(ref_words[t][:5]),
                    "chênh lệch k=10": ref_summary.iloc[t]["chênh lệch (success - failure)"],
                    "chủ đề khớp (k)": j + 1 if j >= 0 else "",
                    "từ khớp (k)": ", ".join(words[j][:5]) if j >= 0 else "",
                    "độ khớp Jaccard": sim,
                    "chênh lệch k": summ.iloc[j]["chênh lệch (success - failure)"]
                    if j >= 0
                    else np.nan,
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "k_sensitivity.csv", index=False)
    return df


def vader_error_analysis(en: pd.DataFrame, cfg: dict):
    thr = float(cfg["vader_threshold"])
    scores = pd.read_parquet(PROCESSED / "vader_scores.parquet")
    text = en[["recommendationid", "review_text"]].copy()
    text["recommendationid"] = text["recommendationid"].astype(str)
    scores["recommendationid"] = scores["recommendationid"].astype(str)
    df = scores.merge(text, on="recommendationid", how="left")
    df["len_chars"] = df["review_text"].str.len()
    df["pred"] = (df["compound"] >= thr).astype(int)
    df["correct"] = (df["pred"] == df["voted_up"]).astype(int)

    bins = [0, 50, 200, 500, np.inf]
    names = ["<50", "50–199", "200–499", ">=500"]
    df["bin"] = pd.cut(df["len_chars"], bins=bins, labels=names, right=False)
    rows = []
    for label in ("success", "failure"):
        sub = df[df["label"] == label]
        for b in names:
            s = sub[sub["bin"] == b]
            if len(s) == 0:
                continue
            m = vader_metrics(s["compound"].to_numpy(), s["voted_up"].to_numpy(), thr)
            rows.append(
                {
                    "nhóm": label,
                    "độ dài (ký tự)": b,
                    "n": len(s),
                    "độ chính xác": m["accuracy"],
                    "baseline (lớp đa số)": m["baseline_majority"],
                    "tỷ lệ voted_up = không": 1 - s["voted_up"].mean(),
                }
            )
    by_len = pd.DataFrame(rows)
    by_len.to_csv(OUT / "vader_by_length.csv", index=False)

    fn = df[(df.label == "success") & (df.voted_up == 1) & (df.pred == 0)].sample(6, random_state=0)
    fp = df[(df.label == "failure") & (df.voted_up == 0) & (df.pred == 1)].sample(6, random_state=0)
    ex = pd.concat(
        [
            fn.assign(loại="sai: success nhưng VADER âm"),
            fp.assign(loại="sai: failure nhưng VADER dương"),
        ]
    )
    ex = ex[["loại", "app_id", "label", "voted_up", "compound", "len_chars", "review_text"]].copy()
    ex["review_text"] = ex["review_text"].str.slice(0, 300)
    ex.to_csv(OUT / "vader_error_examples.csv", index=False)
    return by_len, ex


def topic_examples(en: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    share, words, _ = at.nmf_analysis(en, cfg)
    rows = []
    for t in range(share.shape[1]):
        order = np.argsort(-share[:, t])[:3]
        for i in order:
            rows.append(
                {
                    "chủ đề": t + 1,
                    "từ đại diện": ", ".join(words[t][:6]),
                    "tỷ lệ chủ đề trong review": round(float(share[i, t]), 3),
                    "nhóm": en["label"].iloc[i],
                    "review": en["review_text"].iloc[i][:300],
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "topic_examples.csv", index=False)
    return df


def build_report(cap_df, extra, k_df, by_len, ex, topics_ex) -> str:
    lines = [
        "# Hướng 2: kiểm chứng độ bền",
        "",
        "Báo cáo này được sinh tự động bởi `scripts/text/robustness_text.py`. "
        "Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).",
        "",
        "## 1. Giới hạn số review mỗi game",
        "",
        f"Mỗi game chỉ giữ tối đa {CAP} review tiếng Anh (lấy ngẫu nhiên, seed 0). Mục đích: "
        "kiểm tra xem kết quả có do vài game lớn chi phối không. 10% game nhiều review nhất chiếm 52% "
        "review tiếng Anh, và game success trung bình có 35 review so với 15,5 của failure.",
        "",
        md_table(cap_df),
        "",
        "Chênh lệch chủ đề giữa toàn bộ và bản giới hạn (ghép chủ đề theo Jaccard tập từ đại diện):",
        "",
        md_table(extra["topics"]),
        "",
        "## 2. Số chủ đề khác nhau",
        "",
        "Chạy NMF với k = 8 và 12, so với k = 10. Mỗi chủ đề của k = 10 được ghép với chủ đề gần nhất của k khác.",
        "",
        md_table(k_df),
        "",
        "## 3. Lỗi VADER",
        "",
        "Độ chính xác theo độ dài review. Cột cuối cho thấy tỷ lệ review không khuyến nghị trong bin đó.",
        "",
        md_table(by_len),
        "",
        "Ví dụ VADER sai (6 mỗi loại, lấy ngẫu nhiên, seed 0):",
        "",
        md_table(ex),
        "",
        "## 4. Ví dụ review theo chủ đề",
        "",
        "Ba review có tỷ lệ chủ đề cao nhất cho mỗi chủ đề, dùng để đặt tên chủ đề.",
        "",
        md_table(topics_ex),
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    cfg = load_config()["text"]
    src = PROCESSED / "reviews.parquet"
    if not src.is_file():
        print("Thiếu reviews.parquet. Chạy các bước trước.", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)

    frame = pd.read_parquet(src)
    en = frame[frame["lang"] == "en"].reset_index(drop=True)
    print(f"Review tiếng Anh: {len(en):,}", flush=True)

    cap_df, extra = cap_comparison(en, cfg)
    print("Số chủ đề k = 8, 10, 12...", flush=True)
    k_df = k_sensitivity(en, cfg)
    print("Lỗi VADER...", flush=True)
    by_len, ex = vader_error_analysis(en, cfg)
    print("Ví dụ chủ đề...", flush=True)
    topics_ex = topic_examples(en, cfg)

    cap_out = cap_df.copy()
    k_out = k_df.copy()
    text = build_report(cap_out, extra, k_out, by_len, ex, topics_ex)
    (REPORT / "do_ben.md").write_text(text, encoding="utf-8")
    print(f"Ghi báo cáo: {REPORT / 'do_ben.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
