"""Kiểm tra độ nhạy của kết luận với 12 định nghĩa nhãn thành công.

Với mỗi biến thể nhãn, chạy lại kết quả chính của ba hướng:
  - Hướng 1: tỷ lệ success theo cụm tag (gán dominant), độ chênh max − min, kiểm định hoán vị.
  - Hướng 2: chênh lệch tỷ lệ chủ đề NMF (Mann-Whitney, Holm) và độ chính xác VADER.
  - Hướng 3: chênh lệch có so khớp theo tầng (năm × decile tổng review), bootstrap theo game,
             và hệ số OLS có kiểm soát để đối chiếu.

Đầu vào: data/processed/sensitivity/ (build_union.py), data/processed/network/, data/state.sqlite.
Đầu ra:
  data/processed/sensitivity/variant_results.csv    kết quả dài: biến thể × chỉ số
  data/processed/sensitivity/variant_summary.csv    tóm tắt có so sánh với biến thể mặc định

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/sensitivity/run_sensitivity.py
"""

from __future__ import annotations

import json
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from webmining.behaviour.matching import game_bootstrap_ci, matched_difference
from webmining.behaviour.stats import ols_success_effect
from webmining.config import load_config
from webmining.network.communities import analyze_communities, ordered_partition
from webmining.network.graphs import CutParams, build_cooccurrence_graph
from webmining.network.outcomes import (
    assign_dominant_community,
    baseline_rate,
    community_outcomes,
    load_review_frame,
)
from webmining.paths import NETWORK_DIR, SENSITIVITY_DIR, STATE_DB
from webmining.sensitivity.permutation import permutation_pvalue
from webmining.sensitivity.variants import label_variants
from webmining.text.stats import holm_adjust, vader_metrics

TOKEN_PATTERN = r"(?u)\b[a-zA-Z][a-zA-Z']+\b"
BEHAVIOUR_OUTCOMES = ["log_words", "log_votes_up", "log_hours_at_review", "log_author_reviews"]


def add_features(rev: pd.DataFrame, game: pd.DataFrame) -> pd.DataFrame:
    df = rev.merge(game, on="app_id", how="left")
    df["log_words"] = np.log1p(df["review_words"])
    df["log_votes_up"] = np.log1p(df["votes_up"])
    df["log_hours_at_review"] = np.log1p(df["playtime_at_review"] / 60.0)
    df["log_author_reviews"] = np.log1p(df["author_num_reviews"])
    return df


def topic_model(en: pd.DataFrame, cfg: dict):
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
    model = NMF(
        n_components=int(cfg["nmf_topics"]),
        init="nndsvdar",
        random_state=0,
        max_iter=400,
    )
    w = model.fit_transform(x)
    share = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    return share


def cluster_names(outcomes: pd.DataFrame, community_df: pd.DataFrame) -> pd.DataFrame:
    return outcomes.merge(community_df[["community", "top_items"]], on="community", how="left")


def main() -> int:
    cfg = load_config()
    text_cfg = cfg["text"]
    net = cfg["network"]
    for path in (
        SENSITIVITY_DIR / "game_label_variants.parquet",
        SENSITIVITY_DIR / "reviews_union.parquet",
    ):
        if not path.is_file():
            print(f"Thiếu {path}. Chạy scripts/sensitivity/build_union.py trước.", file=sys.stderr)
            return 1
    started = time.monotonic()

    long = pd.read_parquet(SENSITIVITY_DIR / "game_label_variants.parquet")
    rev = pd.read_parquet(SENSITIVITY_DIR / "reviews_union.parquet")
    frame = load_review_frame(STATE_DB)
    frame["release_year"] = pd.to_numeric(frame["release_date"].str.slice(0, 4), errors="coerce")
    frame["total_reviews"] = frame["total_reviews"].fillna(0).clip(lower=1)
    frame["log_total_reviews"] = np.log(frame["total_reviews"])
    game = frame[["app_id", "release_year", "log_total_reviews"]]

    # Hướng 1: phân hoạch tag cố định (không phụ thuộc nhãn).
    game_tag = pd.read_parquet(NETWORK_DIR / "game_tag.parquet")
    population = len(pd.read_parquet(NETWORK_DIR / "games.parquet", columns=["app_id"]))
    graph = build_cooccurrence_graph(
        game_tag,
        "tag",
        population,
        CutParams(min_support=20, min_jaccard=float(net["edge_min_jaccard"])),
    )
    comm = analyze_communities(
        graph, list(range(int(net["louvain_seeds"]))), resolution=float(net["louvain_resolution"])
    )
    part = ordered_partition(comm.best)
    tag_to_comm = {node: idx for idx, c in enumerate(part, start=1) for node in c}
    assigned = assign_dominant_community(game_tag, tag_to_comm)
    community_df = pd.DataFrame(
        [
            {
                "community": i,
                "top_items": ", ".join(sorted(c, key=lambda n: -graph.nodes[n]["support"])[:5]),
            }
            for i, c in enumerate(part, start=1)
        ]
    )

    # Hướng 2: chủ đề và VADER cố định (không phụ thuộc nhãn), sau đó chỉ đổi nhóm.
    en = rev[rev["lang"] == "en"].reset_index(drop=True)
    share = topic_model(en, text_cfg)
    analyzer = SentimentIntensityAnalyzer()
    en["compound"] = [analyzer.polarity_scores(t)["compound"] for t in en["review_text"]]
    en_share = pd.DataFrame(share, columns=[f"t{i + 1}" for i in range(share.shape[1])])
    en = pd.concat([en.reset_index(drop=True), en_share], axis=1)

    results = []
    summary_rows = []
    for v in label_variants():
        vid = v["id"]
        lab = long[long["variant"] == vid][
            ["app_id", "label", "release_year", "total_reviews"]
        ].copy()
        n_s = int((lab["label"] == "success").sum())
        n_f = int((lab["label"] == "failure").sum())
        print(f"[{vid}] success {n_s:,}, failure {n_f:,}", flush=True)

        # --- Hướng 1
        outcomes = community_outcomes(assigned, lab[["app_id", "label"]])
        outcomes = cluster_names(outcomes, community_df)
        base = baseline_rate(lab)
        eligible = outcomes[outcomes["games_labelled"] >= 100]
        lo = eligible.loc[eligible["success_rate"].idxmin()]
        hi = eligible.loc[eligible["success_rate"].idxmax()]
        spread = float(hi["success_rate"] - lo["success_rate"])
        perm = permutation_pvalue(assigned, lab, B=300, seed=0)
        results += [
            {"variant": vid, "block": "H1", "metric": "baseline_success", "value": base},
            {"variant": vid, "block": "H1", "metric": "spread_max_min", "value": spread},
            {"variant": vid, "block": "H1", "metric": "p_perm_spread", "value": perm["p_perm"]},
            {
                "variant": vid,
                "block": "H1",
                "metric": "lowest_cluster",
                "value": int(lo["community"]),
            },
            {
                "variant": vid,
                "block": "H1",
                "metric": "highest_cluster",
                "value": int(hi["community"]),
            },
        ]
        for _, r in outcomes.iterrows():
            results.append(
                {
                    "variant": vid,
                    "block": "H1",
                    "metric": f"rate_cluster_{int(r['community'])}",
                    "value": r["success_rate"],
                }
            )

        # --- Hướng 2
        lab_en = en.merge(lab[["app_id", "label"]], on="app_id", how="inner")
        lab_en = lab_en[lab_en["label"].isin(["success", "failure"])]
        s_mask = (lab_en["label"] == "success").to_numpy()
        topic_p, topic_d = [], []
        for t in range(share.shape[1]):
            col = lab_en[f"t{t + 1}"].to_numpy()
            u, p = mannwhitneyu(col[s_mask], col[~s_mask], alternative="two-sided")
            topic_p.append(float(p))
            topic_d.append(float(col[s_mask].mean() - col[~s_mask].mean()))
        p_holm = holm_adjust(topic_p)
        for t in range(share.shape[1]):
            results.append(
                {
                    "variant": vid,
                    "block": "H2",
                    "metric": f"topic_{t + 1}_diff",
                    "value": topic_d[t],
                }
            )
            results.append(
                {
                    "variant": vid,
                    "block": "H2",
                    "metric": f"topic_{t + 1}_p_holm",
                    "value": p_holm[t],
                }
            )
        vm = vader_metrics(
            lab_en["compound"].to_numpy(),
            lab_en["voted_up"].astype(int).to_numpy(),
            float(text_cfg["vader_threshold"]),
        )
        results += [
            {"variant": vid, "block": "H2", "metric": "vader_auc", "value": vm["auc"]},
            {"variant": vid, "block": "H2", "metric": "vader_accuracy", "value": vm["accuracy"]},
            {
                "variant": vid,
                "block": "H2",
                "metric": "vader_baseline",
                "value": vm["baseline_majority"],
            },
        ]

        # --- Hướng 3
        beh_df = add_features(rev, game).merge(lab[["app_id", "label"]], on="app_id", how="inner")
        beh_df = beh_df[
            beh_df["label"].isin(["success", "failure"]) & beh_df["release_year"].notna()
        ].copy()
        beh_df["success"] = (beh_df["label"] == "success").astype(int)
        beh_df = beh_df.dropna(subset=["log_total_reviews"]).reset_index(drop=True)
        for col in BEHAVIOUR_OUTCOMES:
            m = matched_difference(beh_df, col)
            lo_ci, hi_ci = game_bootstrap_ci(beh_df, col, B=200, seed=0)
            ols = ols_success_effect(beh_df, col)
            results += [
                {"variant": vid, "block": "H3", "metric": f"matched_{col}", "value": m["diff"]},
                {"variant": vid, "block": "H3", "metric": f"matched_{col}_ci_low", "value": lo_ci},
                {"variant": vid, "block": "H3", "metric": f"matched_{col}_ci_high", "value": hi_ci},
                {"variant": vid, "block": "H3", "metric": f"ols_{col}", "value": ols["coef"]},
            ]
        summary_rows.append(
            {
                "variant": vid,
                "n_success": n_s,
                "n_failure": n_f,
                "reviews_h3": len(beh_df),
                "reviews_h2_en": len(lab_en),
            }
        )

    out = pd.DataFrame(results)
    SENSITIVITY_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(SENSITIVITY_DIR / "variant_results.csv", index=False)
    pd.DataFrame(summary_rows).to_csv(SENSITIVITY_DIR / "variant_counts.csv", index=False)
    meta = {"seconds": round(time.monotonic() - started), "variants": len(label_variants())}
    (SENSITIVITY_DIR / "run_summary.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Ghi kết quả ({meta['seconds']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
