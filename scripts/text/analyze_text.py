"""Phân tích văn bản review cho hướng 2: từ khóa, chủ đề NMF, VADER.

Chạy sau scripts/text/extract_reviews.py. Chỉ dùng review tiếng Anh (lang = en) của game
success và failure. Các game middle không đưa vào phân tích chính.

Đầu vào: data/processed/text/reviews.parquet, configs/default.yaml (mục text).

Đầu ra:
  data/processed/text/keywords.csv          từ khóa phân biệt success / failure (log-odds, TF-IDF)
  data/processed/text/nmf_stability.csv     độ ổn định chủ đề qua các seed
  data/processed/text/topics_terms.csv      từ đại diện mỗi chủ đề
  data/processed/text/topics_summary.csv    tỷ lệ chủ đề theo nhóm, Mann-Whitney, Holm
  data/processed/text/vader_metrics.csv     AUC, độ chính xác VADER so với voted_up
  data/processed/text/vader_scores.parquet  điểm VADER từng review
  report/text/ket_qua.md                    báo cáo tự sinh
  report/text/figures/*.png                 biểu đồ

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/text/analyze_text.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import mannwhitneyu
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics import roc_curve
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from webmining.config import load_config
from webmining.paths import ROOT
from webmining.reporting import md_table
from webmining.text.stats import holm_adjust, logodds_z, vader_metrics

PROCESSED = ROOT / "data" / "processed" / "text"
REPORT = ROOT / "report" / "text"
FIGURES = REPORT / "figures"

TOKEN_PATTERN = r"(?u)\b[a-zA-Z][a-zA-Z']+\b"
SUCCESS_COLOR = "#2a78d6"  # slot 1 của bảng categorical (dataviz)
FAILURE_COLOR = "#eb6834"  # slot 2


# --- 1. từ khóa ---------------------------------------------------------------


def keywords(en: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    texts = en["review_text"].tolist()
    is_success = (en["label"] == "success").to_numpy()

    counter = CountVectorizer(
        lowercase=True,
        token_pattern=TOKEN_PATTERN,
        ngram_range=(1, 2),
        min_df=int(cfg["tfidf_min_df"]),
        stop_words="english",
    )
    counts = counter.fit_transform(texts)
    terms = np.array(counter.get_feature_names_out())
    cs = np.asarray(counts[is_success].sum(axis=0)).ravel()
    cf = np.asarray(counts[~is_success].sum(axis=0)).ravel()
    prior_total = 500.0  # trọng số prior Dirichlet, phân bổ theo tần suất toàn corpus
    prior = (cs + cf) / (cs + cf).sum() * prior_total
    delta, z = logodds_z(cs, cf, prior)

    tfidf = TfidfVectorizer(
        lowercase=True,
        token_pattern=TOKEN_PATTERN,
        ngram_range=(1, 2),
        min_df=int(cfg["tfidf_min_df"]),
        max_df=float(cfg["tfidf_max_df"]),
        max_features=int(cfg["tfidf_max_features"]),
        stop_words="english",
    )
    x = tfidf.fit_transform(texts)
    tfidf_terms = dict(zip(tfidf.get_feature_names_out(), range(x.shape[1]), strict=True))
    mean_s = np.asarray(x[is_success].mean(axis=0)).ravel()
    mean_f = np.asarray(x[~is_success].mean(axis=0)).ravel()

    df = pd.DataFrame(
        {
            "term": terms,
            "count_success": cs,
            "count_failure": cf,
            "log_odds": delta,
            "z": z,
        }
    )
    df["tfidf_mean_success"] = [
        mean_s[tfidf_terms[t]] if t in tfidf_terms else np.nan for t in terms
    ]
    df["tfidf_mean_failure"] = [
        mean_f[tfidf_terms[t]] if t in tfidf_terms else np.nan for t in terms
    ]
    df = df[(df["count_success"] + df["count_failure"]) >= int(cfg["tfidf_min_df"])]
    df["group"] = np.where(df["z"] > 0, "success", "failure")
    return df.sort_values("z", ascending=False).reset_index(drop=True)


def top_keywords(df: pd.DataFrame, n: int) -> pd.DataFrame:
    success = df[df["z"] > 0].head(n)
    failure = df[df["z"] < 0].sort_values("z").head(n)
    out = pd.concat([success, failure])
    return out[["group", "term", "z", "log_odds", "count_success", "count_failure"]]


# --- 2. chủ đề NMF -----------------------------------------------------------


def fit_nmf(x, k: int, seed: int):
    model = NMF(
        n_components=k,
        # nndsvdar có ngẫu nhiên theo random_state; nndsvda thì xác định và bỏ qua seed.
        init="nndsvdar",
        random_state=seed,
        max_iter=400,
    )
    w = model.fit_transform(x)
    return model, w


def topic_stability(h_ref: np.ndarray, h_other: np.ndarray) -> float:
    """Trung bình cosine của các cặp chủ đề khớp tối ưu (Hungarian) giữa hai lần chạy."""
    a = h_ref / np.linalg.norm(h_ref, axis=1, keepdims=True)
    b = h_other / np.linalg.norm(h_other, axis=1, keepdims=True)
    sim = a @ b.T
    rows, cols = linear_sum_assignment(-sim)
    return float(sim[rows, cols].mean())


def topic_words(h: np.ndarray, terms: np.ndarray, top: int) -> list[list[str]]:
    return [list(terms[np.argsort(-row)[:top]]) for row in h]


def nmf_analysis(en: pd.DataFrame, cfg: dict):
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
    terms = np.array(vec.get_feature_names_out())
    k = int(cfg["nmf_topics"])
    seeds = [int(s) for s in cfg["nmf_seeds"]]

    fits = {}
    for seed in seeds:
        t0 = time.monotonic()
        print(f"  NMF k={k} seed={seed} ...", flush=True)
        fits[seed] = fit_nmf(x, k, seed)
        err = fits[seed][0].reconstruction_err_
        print(f"    xong ({time.monotonic() - t0:.0f}s), lỗi tái dựng {err:.3f}")

    ref_seed = seeds[0]
    ref_model, w = fits[ref_seed]
    stability = []
    for seed in seeds:
        if seed == ref_seed:
            stability.append({"seed": seed, "cosine_khớp_với_seed_chuẩn": 1.0})
        else:
            stability.append(
                {
                    "seed": seed,
                    "cosine_khớp_với_seed_chuẩn": topic_stability(
                        ref_model.components_, fits[seed][0].components_
                    ),
                }
            )
    stability_df = pd.DataFrame(stability)

    # Tỷ lệ chủ đề của từng review: W chuẩn hóa thành tổng bằng 1
    share = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    words = topic_words(ref_model.components_, terms, int(cfg["nmf_top_words"]))
    return share, words, stability_df


def topic_summary(en: pd.DataFrame, share: np.ndarray, words: list[list[str]], cfg: dict):
    is_success = (en["label"] == "success").to_numpy()
    rows = []
    for t in range(share.shape[1]):
        s = share[is_success, t]
        f = share[~is_success, t]
        u, p = mannwhitneyu(s, f, alternative="two-sided")
        rows.append(
            {
                "chủ đề": t + 1,
                "từ đại diện": ", ".join(words[t][:6]),
                "tỷ lệ TB success": float(s.mean()),
                "tỷ lệ TB failure": float(f.mean()),
                "chênh lệch (success - failure)": float(s.mean() - f.mean()),
                "U": float(u),
                "p": float(p),
            }
        )
    df = pd.DataFrame(rows)
    df["p_holm"] = holm_adjust(df["p"].tolist())
    df["dominant_share_success"] = [
        float((np.argmax(share[is_success], axis=1) == t).mean()) for t in range(share.shape[1])
    ]
    df["dominant_share_failure"] = [
        float((np.argmax(share[~is_success], axis=1) == t).mean()) for t in range(share.shape[1])
    ]
    return df


def word_table(words: list[list[str]]) -> pd.DataFrame:
    return pd.DataFrame(
        {"chủ đề": range(1, len(words) + 1), "từ đại diện (top 10)": [", ".join(w) for w in words]}
    )


# --- 3. VADER -----------------------------------------------------------------


def vader_analysis(en: pd.DataFrame, threshold: float):
    analyzer = SentimentIntensityAnalyzer()
    compound = np.array([analyzer.polarity_scores(t)["compound"] for t in en["review_text"]])
    scores = pd.DataFrame(
        {
            "recommendationid": en["recommendationid"].to_numpy(),
            "app_id": en["app_id"].to_numpy(),
            "label": en["label"].to_numpy(),
            "compound": compound,
            "voted_up": en["voted_up"].astype(int).to_numpy(),
        }
    )
    rows = []
    for name, mask in (
        ("tất cả", np.ones(len(en), dtype=bool)),
        ("success", (en["label"] == "success").to_numpy()),
        ("failure", (en["label"] == "failure").to_numpy()),
    ):
        m = vader_metrics(compound[mask], en["voted_up"].to_numpy()[mask], threshold)
        m["nhóm"] = name
        rows.append(m)
    metrics = pd.DataFrame(rows)
    roc = roc_curve(en["voted_up"].astype(int).to_numpy(), compound)
    return metrics, scores, roc


# --- biểu đồ -----------------------------------------------------------------


def plot_keywords(df: pd.DataFrame, n: int, path: Path) -> None:
    top = pd.concat([df[df["z"] > 0].head(n), df[df["z"] < 0].sort_values("z").head(n)])
    top = top.sort_values("z")
    colors = [SUCCESS_COLOR if z > 0 else FAILURE_COLOR for z in top["z"]]
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(top) + 1.5))
    ax.barh(top["term"], top["z"], color=colors)
    ax.axvline(0, color="#52514e", lw=0.8)
    ax.set_xlabel("z của log-odds (dương: dùng nhiều hơn ở success)")
    ax.set_title("Từ khóa phân biệt success và failure (log-odds có prior)")
    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(color=SUCCESS_COLOR, label="success"),
            Patch(color=FAILURE_COLOR, label="failure"),
        ],
        loc="lower right",
        frameon=False,
    )
    ax.tick_params(axis="y", labelsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_topics(summary: pd.DataFrame, path: Path) -> None:
    labels = [
        f"{int(t)}: {w.split(', ')[0]}, {w.split(', ')[1]}"
        for t, w in zip(summary["chủ đề"], summary["từ đại diện"], strict=True)
    ]
    y = np.arange(len(summary))
    h = 0.38
    fig, ax = plt.subplots(figsize=(9, 0.5 * len(summary) + 1.5))
    ax.barh(y - h / 2, summary["tỷ lệ TB success"], height=h, color=SUCCESS_COLOR, label="success")
    ax.barh(y + h / 2, summary["tỷ lệ TB failure"], height=h, color=FAILURE_COLOR, label="failure")
    ax.set_yticks(y, labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("tỷ lệ TB của chủ đề trong review")
    ax.set_title("Tỷ lệ chủ đề NMF theo nhóm game (review tiếng Anh)")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_roc(roc, auc: float, path: Path) -> None:
    fpr, tpr, _ = roc
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot(fpr, tpr, color=SUCCESS_COLOR, lw=2, label=f"VADER compound (AUC = {auc:.3f})")
    ax.plot([0, 1], [0, 1], color="#9a9994", ls="--", lw=1, label="ngẫu nhiên")
    ax.set_xlabel("tỷ lệ dương tính giả")
    ax.set_ylabel("tỷ lệ dương tính thật")
    ax.set_title("VADER so với khuyến nghị của người chơi (voted_up)")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --- báo cáo -----------------------------------------------------------------


def build_report(
    cfg: dict,
    counts: dict,
    kw_top: pd.DataFrame,
    stability: pd.DataFrame,
    words: pd.DataFrame,
    summary: pd.DataFrame,
    vader: pd.DataFrame,
    figures: list[str],
) -> str:
    lines = [
        "# Hướng 2: khai phá văn bản review",
        "",
        "Báo cáo này được sinh tự động bởi `scripts/text/analyze_text.py`. "
        "Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).",
        "",
        "## Dữ liệu và cấu hình",
        "",
        "- Nhóm so sánh: game success và failure (nhãn từ hướng 1, xem "
        "[ket_qua.md](../network/ket_qua.md)). Game middle không đưa vào phân tích chính.",
        f"- Số game success: {counts['games_success']:,}; failure: {counts['games_failure']:,}.",
        f"- Review đọc được: {counts['read']:,}. Sau khử trùng: {counts['dedup']:,}. "
        f"Tiếng Anh theo langdetect: {counts['english']:,} "
        f"({counts['english'] / counts['dedup']:.1%}).",
        f"- Review tiếng Anh success: {counts['en_success']:,}; failure: {counts['en_failure']:,}.",
        "- Làm sạch: bỏ BBCode, URL, khoảng trắng thừa. Giữ chữ hoa/thường cho VADER.",
        f"- Ngôn ngữ: langdetect với seed 0. "
        f"Review dưới {cfg['min_chars_for_lang']} ký tự không nhận diện được.",
        f"- TF-IDF: min_df = {cfg['tfidf_min_df']}, max_df = {cfg['tfidf_max_df']}, "
        f"tối đa {cfg['tfidf_max_features']:,} đặc trưng, uni-gram và bi-gram, "
        "bỏ stop word tiếng Anh.",
        f"- NMF: {cfg['nmf_topics']} chủ đề, seed chuẩn 0, "
        f"đo độ ổn định với seed {cfg['nmf_seeds']}.",
        f"- VADER: ngưỡng compound ≥ {cfg['vader_threshold']} là khuyến nghị (positive).",
        "",
        "## 1. Từ khóa phân biệt",
        "",
        f"Top {cfg['keyword_top_n']} từ mỗi nhóm theo z của log-odds có prior. Đầy đủ trong "
        "[keywords.csv](../../data/processed/text/keywords.csv).",
        "",
        md_table(
            kw_top.rename(
                columns={
                    "group": "nhóm",
                    "term": "từ",
                    "log_odds": "log-odds",
                    "count_success": "số lần ở success",
                    "count_failure": "số lần ở failure",
                }
            )
        ),
        "",
        "## 2. Chủ đề NMF",
        "",
        "### Độ ổn định qua các seed",
        "",
        "Cosine khớp tối ưu giữa các chủ đề của seed chuẩn và seed khác. Gần 1 là ổn định.",
        "",
        md_table(stability),
        "",
        "### Từ đại diện",
        "",
        md_table(words),
        "",
        "### Tỷ lệ chủ đề theo nhóm",
        "",
        "Mann-Whitney hai phía trên tỷ lệ chủ đề của từng review, hiệu chỉnh Holm cho 10 chủ đề. "
        "Với mẫu lớn, p nhỏ là dễ đạt; nên đọc độ lớn chênh lệch song song với p.",
        "",
        md_table(summary),
        "",
        "## 3. VADER so với khuyến nghị",
        "",
        "AUC đo khả năng xếp hạng của điểm compound so với voted_up. Độ chính xác dùng ngưỡng "
        f"{cfg['vader_threshold']}. Baseline đoán theo lớp đa số.",
        "",
        md_table(
            vader[
                [
                    "nhóm",
                    "n",
                    "auc",
                    "accuracy",
                    "baseline_majority",
                    "precision_positive",
                    "recall_positive",
                    "tn",
                    "fp",
                    "fn",
                    "tp",
                ]
            ].rename(
                columns={
                    "accuracy": "độ chính xác",
                    "baseline_majority": "baseline (lớp đa số)",
                    "precision_positive": "precision (positive)",
                    "recall_positive": "recall (positive)",
                }
            )
        ),
        "",
        "## Biểu đồ",
        "",
    ]
    lines += [f"![{name}](figures/{name})" for name in figures]
    lines += [
        "",
        "## Ghi chú",
        "",
        "- Các review của cùng một game không độc lập. Game có nhiều review chi phối kết quả.",
        "- Nhãn gắn ở cấp game, nên mọi so sánh là tương quan ở mức review, không phải nhân quả.",
        "- Dữ liệu chỉ có review tối đa 200 gần nhất mỗi game (bộ lọc `recent`),",
        "  không phải toàn bộ review.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    cfg = load_config()["text"]
    src = PROCESSED / "reviews.parquet"
    if not src.is_file():
        print("Thiếu reviews.parquet. Chạy scripts/text/extract_reviews.py trước.", file=sys.stderr)
        return 1

    frame = pd.read_parquet(src)
    labels = pd.read_parquet(Path(ROOT / "data/processed/network/game_labels.parquet"))
    games = labels[labels["label"].isin(cfg["population_labels"])]
    ext = json.loads((PROCESSED / "extract_summary.json").read_text(encoding="utf-8"))
    counts = {
        "games_success": int((games["label"] == "success").sum()),
        "games_failure": int((games["label"] == "failure").sum()),
        "read": ext["reviews_read"],
        "dedup": ext["reviews_after_dedup"],
        "english": ext["english"],
    }
    en = frame[frame["lang"] == "en"].reset_index(drop=True)
    counts["en_success"] = int((en["label"] == "success").sum())
    counts["en_failure"] = int((en["label"] == "failure").sum())
    print(f"Review tiếng Anh: {len(en):,}")

    PROCESSED.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    print("Từ khóa...", flush=True)
    kw = keywords(en, cfg)
    kw.to_csv(PROCESSED / "keywords.csv", index=False)
    kw_top = top_keywords(kw, int(cfg["keyword_top_n"]))

    print("Chủ đề NMF...", flush=True)
    share, words, stability = nmf_analysis(en, cfg)
    summary = topic_summary(en, share, words, cfg)
    word_df = word_table(words)
    stability.to_csv(PROCESSED / "nmf_stability.csv", index=False)
    word_df.to_csv(PROCESSED / "topics_terms.csv", index=False)
    summary.to_csv(PROCESSED / "topics_summary.csv", index=False)

    print("VADER...", flush=True)
    vader, scores, roc = vader_analysis(en, float(cfg["vader_threshold"]))
    vader.to_csv(PROCESSED / "vader_metrics.csv", index=False)
    scores.to_parquet(PROCESSED / "vader_scores.parquet", index=False)

    figures = ["keywords_log_odds.png", "topic_prevalence.png", "vader_roc.png"]
    plot_keywords(kw, int(cfg["keyword_top_n"]) // 2, FIGURES / figures[0])
    plot_topics(summary, FIGURES / figures[1])
    auc_all = float(vader.loc[vader["nhóm"] == "tất cả", "auc"].iloc[0])
    plot_roc(roc, auc_all, FIGURES / figures[2])

    REPORT.mkdir(parents=True, exist_ok=True)
    stats_vader = vader.copy()
    text = build_report(cfg, counts, kw_top, stability, word_df, summary, stats_vader, figures)
    (REPORT / "ket_qua.md").write_text(text, encoding="utf-8")
    print(f"Ghi báo cáo: {REPORT / 'ket_qua.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
