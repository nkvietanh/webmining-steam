"""Phân tích hành vi người dùng (hướng 3): so sánh review của game success và failure.

Phương pháp (theo notebooks/GIOI_THIEU.md, hướng 3):
  - Mann-Whitney hai phía cho từng biến hành vi, hiệu chỉnh Holm, kèm hiệu ứng rank-biserial.
  - OLS trên biến đã log-transform: outcome ~ success + C(năm phát hành) + log(tổng review của game),
    sai số HC3. Hệ số của success là chênh lệch có kiểm soát năm phát hành và độ phổ biến.
  - Độ bền: ngưỡng số review tối thiểu của game, SE cụm theo game, và ngưỡng Wilson thay thế cho nhãn.

Đầu vào: data/processed/behaviour/reviews_behaviour.parquet, data/state.sqlite,
  data/processed/network/game_labels.parquet, configs/default.yaml (mục behaviour, analysis.success).

Đầu ra:
  data/processed/behaviour/descriptives.csv
  data/processed/behaviour/mann_whitney.csv
  data/processed/behaviour/ols_main.csv
  data/processed/behaviour/robustness.csv
  report/behaviour/ket_qua.md, report/behaviour/figures/forest_ols.png

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/behaviour/analyze_behaviour.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from webmining.behaviour.game_level import game_level_effects, mixed_effects
from webmining.behaviour.matching import game_bootstrap_ci, matched_difference
from webmining.behaviour.stats import mann_whitney_effect, ols_success_effect
from webmining.config import load_config
from webmining.network.outcomes import compute_labels, load_review_frame
from webmining.paths import ROOT
from webmining.reporting import md_table
from webmining.text.stats import holm_adjust

PROCESSED = ROOT / "data" / "processed" / "behaviour"
LABELS = ROOT / "data" / "processed" / "network" / "game_labels.parquet"
STATE_DB = ROOT / "data" / "state.sqlite"
REPORT = ROOT / "report" / "behaviour"
FIGURES = REPORT / "figures"

SUCCESS_COLOR = "#2a78d6"  # slot 1 (dataviz)

# Biến hành vi (đã biến đổi). Mô tả hiển thị bằng tiếng Việt.
OUTCOMES = {
    "log_hours_at_review": "log(1 + giờ chơi tại lúc viết review)",
    "log_hours_forever": "log(1 + tổng giờ chơi)",
    "log_words": "log(1 + số từ của review)",
    "log_votes_up": "log(1 + số vote hữu ích)",
    "weighted_vote_score": "điểm hữu ích có trọng số (0 đến 1)",
    "log_author_reviews": "log(1 + số review của người viết)",
}
LOG_OUTCOMES = {k for k in OUTCOMES if k.startswith("log_")}


def add_features(rev: pd.DataFrame, game: pd.DataFrame) -> pd.DataFrame:
    # Nhãn lấy từ bảng game (cùng nguồn với cột label của review), tránh trùng cột khi ghép.
    df = rev.drop(columns=["label", "success"], errors="ignore").merge(
        game, on="app_id", how="left"
    )
    df["log_hours_at_review"] = np.log1p(df["playtime_at_review"] / 60.0)
    df["log_hours_forever"] = np.log1p(df["playtime_forever"] / 60.0)
    df["log_words"] = np.log1p(df["review_words"])
    df["log_votes_up"] = np.log1p(df["votes_up"])
    df["log_author_reviews"] = np.log1p(df["author_num_reviews"])
    df["voted_up_int"] = df["voted_up"].astype(int)
    df["log_total_reviews"] = np.log(df["total_reviews"].clip(lower=1))
    return df


def game_table(state_path: Path, labels: pd.DataFrame, alt_labels: pd.DataFrame) -> pd.DataFrame:
    frame = load_review_frame(state_path)
    frame["release_year"] = pd.to_numeric(frame["release_date"].str.slice(0, 4), errors="coerce")
    frame["total_reviews"] = frame["total_reviews"].fillna(0)
    game = frame[["app_id", "release_year", "total_reviews"]]
    game = game.merge(labels[["app_id", "label"]], on="app_id", how="left")
    game = game.merge(
        alt_labels[["app_id", "label"]].rename(columns={"label": "label_alt"}),
        on="app_id",
        how="left",
    )
    return game


def descriptives(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, desc in OUTCOMES.items():
        for name in ("success", "failure"):
            s = df.loc[df["label"] == name, col].dropna()
            rows.append(
                {
                    "biến": col,
                    "mô tả": desc,
                    "nhóm": name,
                    "n": len(s),
                    "trung vị": float(s.median()),
                    "trung bình": float(s.mean()),
                }
            )
    return pd.DataFrame(rows)


def mann_whitney_table(df: pd.DataFrame, alpha: float) -> pd.DataFrame:
    rows = []
    for col in OUTCOMES:
        a = df.loc[df["label"] == "success", col].to_numpy()
        b = df.loc[df["label"] == "failure", col].to_numpy()
        res = mann_whitney_effect(a, b)
        rows.append({"biến": col, "mô tả": OUTCOMES[col], **res})
    out = pd.DataFrame(rows)
    out["p_holm"] = holm_adjust(out["p"].tolist())
    out["có ý nghĩa (Holm)"] = out["p_holm"] < alpha
    return out


def ols_table(df: pd.DataFrame, cluster: bool = False, popularity: bool = True) -> pd.DataFrame:
    rows = []
    for col in OUTCOMES:
        est = ols_success_effect(df, col, cluster=cluster, popularity=popularity)
        if col in LOG_OUTCOMES:
            pct = (math.exp(est["coef"]) - 1) * 100
            pct_low = (math.exp(est["ci_low"]) - 1) * 100
            pct_high = (math.exp(est["ci_high"]) - 1) * 100
        else:
            pct = pct_low = pct_high = np.nan
        rows.append(
            {
                "biến": col,
                "mô tả": OUTCOMES[col],
                **est,
                "% khác biệt": pct,
                "% CI thấp": pct_low,
                "% CI cao": pct_high,
            }
        )
    return pd.DataFrame(rows)


def robustness_table(
    rev: pd.DataFrame, game: pd.DataFrame, labels: pd.DataFrame, alt_labels: pd.DataFrame, cfg: dict
) -> pd.DataFrame:
    rows = []
    base = rev.copy()

    def run(check: str, data: pd.DataFrame, cluster: bool = False, popularity: bool = True):
        for col in OUTCOMES:
            if data.empty:
                continue
            est = ols_success_effect(data, col, cluster=cluster, popularity=popularity)
            rows.append(
                {
                    "kiểm tra": check,
                    "biến": col,
                    "hệ số success": est["coef"],
                    "CI thấp": est["ci_low"],
                    "CI cao": est["ci_high"],
                    "p": est["p"],
                    "n": est["n"],
                }
            )

    run("chính (HC3)", base)
    run("SE cụm theo game", base, cluster=True)
    run("không kiểm soát độ phổ biến (chỉ năm)", base, popularity=False)
    # Nếu hiệu ứng chỉ là cảm xúc (review tiêu cực dài hơn), kiểm soát voted_up sẽ làm hệ số giảm.
    for col in OUTCOMES:
        est = ols_success_effect(base, col, extra=("voted_up_int",))
        rows.append(
            {
                "kiểm tra": "có kiểm soát voted_up",
                "biến": col,
                "hệ số success": est["coef"],
                "CI thấp": est["ci_low"],
                "CI cao": est["ci_high"],
                "p": est["p"],
                "n": est["n"],
            }
        )
    for t in cfg["min_reviews_robust"]:
        sub = base[base["total_reviews"] >= t]
        run(f"game có ≥ {t} review", sub)

    alt = base.drop(columns=["label", "label_alt"], errors="ignore").merge(
        alt_labels[["app_id", "label"]].rename(columns={"label": "label_alt"}),
        on="app_id",
        how="left",
    )
    alt = alt[alt["label_alt"].isin(["success", "failure"])].copy()
    alt["success"] = (alt["label_alt"] == "success").astype(int)
    run(f"nhãn Wilson ≥ {cfg['wilson_alt']}", alt)
    return pd.DataFrame(rows)


def plot_forest(ols: pd.DataFrame, path: Path) -> None:
    rows = ols[ols["biến"].isin(LOG_OUTCOMES)].copy()
    rows = rows.iloc[::-1]
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(9, 0.6 * len(rows) + 1.8))
    ax.errorbar(
        rows["% khác biệt"],
        y,
        xerr=[rows["% khác biệt"] - rows["% CI thấp"], rows["% CI cao"] - rows["% khác biệt"]],
        fmt="o",
        color=SUCCESS_COLOR,
        ecolor=SUCCESS_COLOR,
        capsize=3,
    )
    ax.axvline(0, color="#52514e", lw=0.8)
    ax.set_yticks(y, rows["mô tả"], fontsize=8)
    ax.set_xlabel("% khác biệt của success so với failure (OLS, sai số HC3, có kiểm soát)")
    ax.set_title(
        "Hành vi người chơi: success so với failure\n(OLS có kiểm soát năm và độ phổ biến)",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def matched_table(df: pd.DataFrame, B: int = 500) -> pd.DataFrame:
    """Chênh lệch có so khớp theo tầng (năm × decile tổng review), CI bootstrap theo game."""
    rows = []
    for col in OUTCOMES:
        m = matched_difference(df, col)
        lo, hi = game_bootstrap_ci(df, col, B=B, seed=0)
        rows.append(
            {
                "biến": col,
                "mô tả": OUTCOMES[col],
                "chênh lệch": m["diff"],
                "ci_low": lo,
                "ci_high": hi,
                "số tầng dùng": m["strata_used"],
            }
        )
    return pd.DataFrame(rows)


def build_report(
    counts: dict,
    desc: pd.DataFrame,
    mw: pd.DataFrame,
    matched: pd.DataFrame,
    ols: pd.DataFrame,
    game_eff: pd.DataFrame,
    mixed: pd.DataFrame,
    rob: pd.DataFrame,
    cfg: dict,
) -> str:
    lines = [
        "# Hướng 3: hành vi người dùng trong review",
        "",
        "Báo cáo này được sinh tự động bởi `scripts/behaviour/analyze_behaviour.py`. "
        "Nhận xét bằng văn bản nằm ở [nhan_xet.md](nhan_xet.md).",
        "",
        "## Dữ liệu và phương pháp",
        "",
        f"- Game success: {counts['games_success']:,}; failure: {counts['games_failure']:,}.",
        f"- Review sau khử trùng: {counts['reviews']:,} (success {counts['reviews_success']:,}, "
        f"failure {counts['reviews_failure']:,}).",
        "- **Đối tượng ước lượng chính:** chênh lệch giữa review success và failure trong cùng tầng "
        "(năm phát hành × decile tổng review của game). Đây là so sánh trong cùng mức phổ biến, "
        "không phải hiệu ứng tổng thể.",
        "- **Khoảng tin cậy:** bootstrap theo game (500 lần), vì review cùng game không độc lập.",
        "- **Kiểm tra phụ:** OLS log-transform ~ success + C(năm) + log(tổng review), sai số HC3; "
        "phân tích cấp game (trung vị mỗi game); mô hình đa mức với intercept ngẫu nhiên theo game.",
        "- Mann-Whitney hai phía, hiệu chỉnh Holm; hiệu ứng rank-biserial dương nghĩa là success lớn hơn.",
        "- Nhãn phụ thuộc tổng review, nên mọi kiểm soát độ phổ biến chỉ là một phần cơ chế tạo nhãn.",
        "",
        "## 1. Thống kê mô tả",
        "",
        md_table(desc),
        "",
        "## 2. Mann-Whitney",
        "",
        md_table(
            mw[
                [
                    "biến",
                    "n_success",
                    "n_failure",
                    "median_success",
                    "median_failure",
                    "rank_biserial",
                    "p",
                    "p_holm",
                    "có ý nghĩa (Holm)",
                ]
            ]
        ),
        "",
        "## 3. So khớp theo tầng (kết quả chính)",
        "",
        "Chênh lệch trên thang log(1 + x) cho các biến log. Khoảng tin cậy bootstrap theo game.",
        "",
        md_table(matched),
        "",
        "## 4. Kiểm soát bằng OLS (kiểm tra phụ)",
        "",
        "Hệ số success là chênh lệch trên thang log. Cột % là chênh lệch tương đối đã đổi về phần trăm.",
        "",
        md_table(
            ols[
                [
                    "biến",
                    "coef",
                    "ci_low",
                    "ci_high",
                    "p",
                    "% khác biệt",
                    "% CI thấp",
                    "% CI cao",
                    "n",
                ]
            ]
        ),
        "",
        "![Chênh lệch có kiểm soát](figures/forest_ols.png)",
        "",
        "## 5. Phân tích cấp game và đa mức",
        "",
        "Cấp game: mỗi game một quan sát (trung vị của review). Đa mức: intercept ngẫu nhiên theo game.",
        "",
        "**Cấp game (OLS HC3):**",
        "",
        md_table(game_eff),
        "",
        "**Đa mức (REML):**",
        "",
        md_table(mixed),
        "",
        "## 6. Độ bền",
        "",
        "Các kiểm tra: SE cụm theo game, game có ngưỡng review tối thiểu cao hơn, nhãn dùng ngưỡng "
        f"Wilson {cfg['wilson_alt']} thay vì 0,80, không kiểm soát độ phổ biến, và kiểm soát voted_up.",
        "",
        md_table(rob),
        "",
        "## Ghi chú",
        "",
        "- Đây là tương quan có kiểm soát, không phải nhân quả.",
        "- Dữ liệu chỉ gồm game còn trên Steam tại thời điểm thu thập (thiên lệch sống sót).",
        "- Review được lấy là tối đa 200 review gần nhất mỗi game (bộ lọc `recent`).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    cfg_all = load_config()
    cfg = cfg_all["behaviour"]
    succ = cfg_all["analysis"]["success"]
    src = PROCESSED / "reviews_behaviour.parquet"
    if not src.is_file():
        print(
            "Thiếu reviews_behaviour.parquet. Chạy scripts/behaviour/extract_behaviour.py trước.",
            file=sys.stderr,
        )
        return 1

    rev = pd.read_parquet(src)
    labels = pd.read_parquet(LABELS)
    labels = labels[labels["label"].isin(cfg["population_labels"])]
    alt_labels = compute_labels(
        load_review_frame(STATE_DB),
        min_reviews=int(succ["min_reviews_label"]),
        top_quantile=float(succ["popularity_top_quantile"]),
        bottom_quantile=float(succ["failure_popularity_bottom_quantile"]),
        wilson_threshold=float(cfg["wilson_alt"]),
        failure_positive_ratio=float(succ["failure_positive_ratio"]),
    )
    game = game_table(STATE_DB, labels, alt_labels)
    df = add_features(rev, game)
    df = df[df["label"].isin(["success", "failure"]) & df["release_year"].notna()].copy()
    df["success"] = (df["label"] == "success").astype(int)
    df = df.dropna(subset=["log_total_reviews"]).reset_index(drop=True)
    print(f"Review phân tích: {len(df):,}", flush=True)

    counts = {
        "games_success": int(game["label"].eq("success").sum()),
        "games_failure": int(game["label"].eq("failure").sum()),
        "reviews": len(df),
        "reviews_success": int((df["label"] == "success").sum()),
        "reviews_failure": int((df["label"] == "failure").sum()),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    desc = descriptives(df)
    desc.to_csv(PROCESSED / "descriptives.csv", index=False)
    print("Mann-Whitney...", flush=True)
    mw = mann_whitney_table(df, float(cfg["alpha"]))
    mw.to_csv(PROCESSED / "mann_whitney.csv", index=False)
    print("OLS...", flush=True)
    ols = ols_table(df)
    ols.to_csv(PROCESSED / "ols_main.csv", index=False)
    print("Độ bền...", flush=True)
    rob = robustness_table(df, game, labels, alt_labels, cfg)
    rob.to_csv(PROCESSED / "robustness.csv", index=False)

    FIGURES.mkdir(parents=True, exist_ok=True)
    plot_forest(ols, FIGURES / "forest_ols.png")
    REPORT.mkdir(parents=True, exist_ok=True)
    matched = matched_table(df)
    matched.to_csv(PROCESSED / "matched.csv", index=False)
    game_eff = game_level_effects(df, list(OUTCOMES))
    game_eff.to_csv(PROCESSED / "game_level.csv", index=False)
    mixed = mixed_effects(df, list(OUTCOMES))
    mixed.to_csv(PROCESSED / "mixed.csv", index=False)
    text = build_report(counts, desc, mw, matched, ols, game_eff, mixed, rob, cfg)
    (REPORT / "ket_qua.md").write_text(text, encoding="utf-8")
    (PROCESSED / "summary.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")
    print(f"Ghi báo cáo: {REPORT / 'ket_qua.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
