"""Phân tích cấp game và mô hình đa mức cho hướng 3.

Review của cùng một game không độc lập. Hai cách xử lý:
  - Cấp game: lấy trung vị của biến trong từng game, mỗi game là một quan sát độc lập.
  - Đa mức: mô hình tuyến tính với intercept ngẫu nhiên theo game.
"""

from __future__ import annotations

import math

import pandas as pd
import statsmodels.formula.api as smf

from webmining.behaviour.stats import ols_success_effect


def game_level_frame(df: pd.DataFrame, outcomes: list[str]) -> pd.DataFrame:
    """Một dòng mỗi game: trung vị của các biến kết quả, nhãn, năm và log tổng review."""
    meta = df.groupby("app_id").agg(
        success=("success", "first"),
        release_year=("release_year", "first"),
        log_total_reviews=("log_total_reviews", "first"),
        n_reviews=("success", "size"),
    )
    med = df.groupby("app_id")[outcomes].median()
    return meta.join(med).reset_index()


def game_level_effects(df: pd.DataFrame, outcomes: list[str]) -> pd.DataFrame:
    """OLS có kiểm soát trên cấp game (HC3). Mỗi game một quan sát nên SE không cần cụm."""
    gl = game_level_frame(df, outcomes)
    rows = []
    for col in outcomes:
        g = gl.dropna(subset=[col])
        est = ols_success_effect(g, col)
        rows.append({"biến": col, **est, "n_games": len(g)})
    return pd.DataFrame(rows)


def mixed_effects(df: pd.DataFrame, outcomes: list[str]) -> pd.DataFrame:
    """Mô hình đa mức: biến ~ success + C(năm) + log tổng review + (1 | game)."""
    rows = []
    for col in outcomes:
        d = df[[col, "success", "release_year", "log_total_reviews", "app_id"]].dropna()
        d = d.assign(release_year=d["release_year"].astype(int))
        model = smf.mixedlm(
            f"{col} ~ success + C(release_year) + log_total_reviews",
            data=d,
            groups=d["app_id"],
        )
        fit = model.fit(reml=True, method="powell")
        coef = float(fit.params["success"])
        se = float(fit.bse["success"])
        rows.append(
            {
                "biến": col,
                "coef": coef,
                "ci_low": coef - 1.96 * se,
                "ci_high": coef + 1.96 * se,
                "p": float(fit.pvalues["success"]),
                "n_reviews": int(fit.nobs),
                "n_games": int(d["app_id"].nunique()),
                "var_game": float(fit.cov_re.iloc[0, 0]) if fit.cov_re.size else math.nan,
            }
        )
    return pd.DataFrame(rows)
