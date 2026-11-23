"""Thống kê cho hướng 3: hiệu ứng Mann-Whitney, mô hình OLS có kiểm soát."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import mannwhitneyu


def rank_biserial(u: float, n1: int, n2: int) -> float:
    """Hiệu ứng kích thước rank-biserial, trong [-1, 1]. Dương: nhóm 1 lớn hơn."""
    return 2.0 * u / (n1 * n2) - 1.0


def mann_whitney_effect(a: np.ndarray, b: np.ndarray) -> dict:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    u, p = mannwhitneyu(a, b, alternative="two-sided")
    return {
        "n_success": len(a),
        "n_failure": len(b),
        "median_success": float(np.median(a)),
        "median_failure": float(np.median(b)),
        "U": float(u),
        "p": float(p),
        "rank_biserial": rank_biserial(u, len(a), len(b)),
    }


def ols_success_effect(
    df: pd.DataFrame,
    outcome: str,
    cluster: bool = False,
    popularity: bool = True,
    extra: tuple[str, ...] = (),
):
    """OLS: outcome ~ success + C(release_year) + log_total_reviews.

    SE: HC3 (theo kế hoạch). Nếu cluster=True, SE cụm theo app_id (kiểm tra độ bền).
    Trả về (coef, ci_low, ci_high, p, n) cho biến success.
    """
    cols = [outcome, "success", "release_year", "log_total_reviews", "app_id", *extra]
    data = df[cols].dropna()
    formula = f"{outcome} ~ success + C(release_year)"
    if popularity:
        formula += " + log_total_reviews"
    for name in extra:
        formula += f" + {name}"
    model = smf.ols(formula, data=data)
    if cluster:
        fit = model.fit(cov_type="cluster", cov_kwds={"groups": data["app_id"]})
    else:
        fit = model.fit(cov_type="HC3")
    ci = fit.conf_int().loc["success"]
    return {
        "coef": float(fit.params["success"]),
        "ci_low": float(ci[0]),
        "ci_high": float(ci[1]),
        "p": float(fit.pvalues["success"]),
        "n": int(fit.nobs),
    }
