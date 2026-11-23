"""Nhãn thành công của game (hướng 4, định nghĩa trong notebooks/GIOI_THIEU.md) và tỷ lệ theo cụm.

Định nghĩa nhãn (chỉ áp dụng cho game có ít nhất `min_reviews` review):
  - Thứ hạng độ phổ biến = tổng review, xếp theo phần trăm trong cùng năm phát hành,
    chỉ xếp trên các game có nhãn của năm đó (người dùng xác nhận ngày 23/11/2026).
  - success : thứ hạng >= top_quantile (top 25%) VÀ cận dưới Wilson 95% của tỷ lệ positive >= 0,80.
  - failure : thứ hạng <= bottom_quantile (bottom 25%) HOẶC tỷ lệ positive < 0,50.
  - Game thỏa cả success lẫn failure được tính là failure. Quy tắc này do người viết code đặt,
    không có trong GIOI_THIEU.md. Người dùng đã xác nhận ngày 23/11/2026.
  - middle  : labelled nhưng không thuộc hai nhóm trên.
  - unlabelled: dưới ngưỡng review.

Gắn cụm: mỗi game được gán cho cụm chứa nhiều tag của nó nhất (trong đồ thị đang xét).
Hòa thì chọn cụm có chỉ số nhỏ hơn. Game không có tag nào trong đồ thị thì không được gán.
"""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

WILSON_Z = 1.96


def wilson_lower(positives: np.ndarray, totals: np.ndarray, z: float = WILSON_Z) -> np.ndarray:
    """Cận dưới Wilson của tỷ lệ positive. Trả về 0 khi tổng bằng 0."""
    positives = np.asarray(positives, dtype=float)
    totals = np.asarray(totals, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = positives / totals
        denom = 1 + z**2 / totals
        centre = p + z**2 / (2 * totals)
        spread = z * np.sqrt(p * (1 - p) / totals + z**2 / (4 * totals**2))
        lower = (centre - spread) / denom
    return np.where(totals > 0, lower, 0.0)


def wilson_interval(successes: int, n: int, z: float = WILSON_Z) -> tuple[float, float]:
    """Khoảng tin cậy Wilson 95% cho một tỷ lệ đơn lẻ."""
    if n == 0:
        return (math.nan, math.nan)
    p = successes / n
    denom = 1 + z**2 / n
    centre = p + z**2 / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return ((centre - spread) / denom, (centre + spread) / denom)


def load_review_frame(state_path: Path) -> pd.DataFrame:
    """Đọc năm phát hành và tổng review của các game đủ điều kiện (chỉ đọc)."""
    conn = sqlite3.connect(f"file:{state_path}?mode=ro", uri=True)
    try:
        query = """
            SELECT s.app_id, s.release_date, rp.total_reviews, rp.total_positive
            FROM app_store s
            LEFT JOIN review_progress rp ON rp.app_id = s.app_id
            WHERE s.eligible = 1
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


def compute_labels(
    frame: pd.DataFrame,
    min_reviews: int = 30,
    top_quantile: float = 0.75,
    bottom_quantile: float = 0.25,
    wilson_threshold: float = 0.80,
    failure_positive_ratio: float = 0.50,
    rank_population: str = "labelled",
    conflict: str = "failure",
) -> pd.DataFrame:
    """Gắn nhãn success / failure / middle / unlabelled cho từng game.

    Args:
        frame: có cột app_id, release_date (YYYY-MM-DD), total_reviews, total_positive.
        rank_population: "labelled" = xếp hạng chỉ trên game có nhãn (mặc định, đã chọn);
            "eligible" = xếp hạng trên mọi game đủ điều kiện cùng năm (dùng cho kiểm tra độ nhạy).
        conflict: "failure" (mặc định) hoặc "success" khi game thỏa cả hai điều kiện.
    """
    if rank_population not in ("labelled", "eligible"):
        raise ValueError(f"rank_population không hợp lệ: {rank_population}")
    if conflict not in ("failure", "success"):
        raise ValueError(f"conflict không hợp lệ: {conflict}")
    df = frame.copy()
    df["release_year"] = pd.to_numeric(df["release_date"].str.slice(0, 4), errors="coerce")
    df["total_reviews"] = df["total_reviews"].fillna(0).astype(int)
    df["total_positive"] = df["total_positive"].fillna(0).astype(int)
    df["pos_ratio"] = np.where(
        df["total_reviews"] > 0, df["total_positive"] / df["total_reviews"].clip(lower=1), np.nan
    )
    df["wilson_lower"] = wilson_lower(df["total_positive"], df["total_reviews"])

    labelled = (df["total_reviews"] >= min_reviews) & df["release_year"].notna()
    df["labelled"] = labelled

    # Thứ hạng phổ biến trong từng năm, chỉ xếp trên các game đã có nhãn (người dùng xác nhận).
    df["popularity_pct"] = np.nan
    pool = labelled if rank_population == "labelled" else df["release_year"].notna()
    ranked = df.loc[pool].groupby("release_year")["total_reviews"].rank(pct=True, method="average")
    df.loc[pool, "popularity_pct"] = ranked

    fail_cond = (df["popularity_pct"] <= bottom_quantile) | (
        df["pos_ratio"] < failure_positive_ratio
    )
    succ_cond = (df["popularity_pct"] >= top_quantile) & (df["wilson_lower"] >= wilson_threshold)
    if conflict == "failure":
        # Game thỏa cả hai điều kiện là failure (mặc định đã chọn).
        failure = labelled & fail_cond
        success = labelled & ~failure & succ_cond
    else:
        success = labelled & succ_cond
        failure = labelled & ~success & fail_cond
    middle = labelled & ~success & ~failure

    df["label"] = "unlabelled"
    df.loc[middle, "label"] = "middle"
    df.loc[failure, "label"] = "failure"
    df.loc[success, "label"] = "success"
    return df[
        [
            "app_id",
            "release_year",
            "total_reviews",
            "total_positive",
            "pos_ratio",
            "wilson_lower",
            "popularity_pct",
            "label",
        ]
    ]


def assign_dominant_community(
    game_tag: pd.DataFrame, tag_to_community: dict[str, int]
) -> pd.DataFrame:
    """Gán mỗi game vào cụm chứa nhiều tag nhất. Trả về (app_id, community)."""
    rows = game_tag[game_tag["tag"].isin(tag_to_community.keys())][["app_id", "tag"]].copy()
    if rows.empty:
        return pd.DataFrame(columns=["app_id", "community"])
    rows["community"] = rows["tag"].map(tag_to_community)
    counts = rows.groupby(["app_id", "community"]).size().reset_index(name="n")
    # Sắp: nhiều tag nhất trước, hòa thì cụm có chỉ số nhỏ hơn.
    counts = counts.sort_values(["app_id", "n", "community"], ascending=[True, False, True])
    dominant = counts.drop_duplicates("app_id", keep="first")
    return dominant[["app_id", "community"]].reset_index(drop=True)


def community_outcomes(assigned: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ success/failure theo cụm, kèm khoảng tin cậy Wilson của tỷ lệ success."""
    merged = assigned.merge(labels[["app_id", "label"]], on="app_id", how="left")
    merged["label"] = merged["label"].fillna("unlabelled")
    rows = []
    for community, group in merged.groupby("community"):
        n_assigned = len(group)
        n_success = int((group["label"] == "success").sum())
        n_failure = int((group["label"] == "failure").sum())
        n_middle = int((group["label"] == "middle").sum())
        n_labelled = n_success + n_failure + n_middle
        low, high = wilson_interval(n_success, n_labelled)
        rows.append(
            {
                "community": int(community),
                "games_assigned": n_assigned,
                "games_labelled": n_labelled,
                "success": n_success,
                "failure": n_failure,
                "success_rate": n_success / n_labelled if n_labelled else math.nan,
                "success_ci_low": low,
                "success_ci_high": high,
                "failure_rate": n_failure / n_labelled if n_labelled else math.nan,
            }
        )
    return pd.DataFrame(rows).sort_values("community").reset_index(drop=True)


def baseline_rate(labels: pd.DataFrame) -> float:
    """Tỷ lệ success trên toàn bộ game đã có nhãn (đường cơ sở để so sánh)."""
    labelled = labels[labels["label"] != "unlabelled"]
    if labelled.empty:
        return math.nan
    return float((labelled["label"] == "success").mean())


def membership_any(game_tag: pd.DataFrame, tag_to_community: dict[str, int]) -> pd.DataFrame:
    """Gán theo mọi cụm: game thuộc cụm nếu có ít nhất một tag trong cụm đó.

    Một game có thể thuộc nhiều cụm nên các cụm không độc lập. Không dùng chi bình phương
    trên bảng này.
    """
    rows = game_tag[game_tag["tag"].isin(tag_to_community.keys())][["app_id", "tag"]].copy()
    if rows.empty:
        return pd.DataFrame(columns=["app_id", "community"])
    rows["community"] = rows["tag"].map(tag_to_community)
    return rows[["app_id", "community"]].drop_duplicates().reset_index(drop=True)


def homogeneity_pvalue(outcomes: pd.DataFrame, min_labelled: int = 100) -> float:
    """p-value chi bình phương: tỷ lệ success có khác nhau giữa các cụm không.

    Chỉ dùng các cụm có ít nhất `min_labelled` game có nhãn. Dùng cho cách gán một cụm mỗi game.
    """
    from scipy.stats import chi2_contingency

    big = outcomes[outcomes["games_labelled"] >= min_labelled]
    if len(big) < 2:
        return math.nan
    table = np.column_stack(
        [big["success"].to_numpy(), (big["games_labelled"] - big["success"]).to_numpy()]
    )
    return float(chi2_contingency(table)[1])
