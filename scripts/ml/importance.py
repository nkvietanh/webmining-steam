"""Độ quan trọng đặc trưng cho mô hình tăng cường gradient trên tập test (hướng 4, Phần 5).

Cách dùng (từ thư mục gốc dự án, sau khi đã chạy scripts/ml/gradient_boosting/train.py):
  uv run python scripts/ml/importance.py

Đọc data/processed/ml/gradient_boosting/model.joblib và tập test.
Ghi:
  data/processed/ml/importance_gradient_boosting.csv
  data/processed/ml/success_by_price_band.csv
  report/ml/figures/permutation_importance_gradient_boosting.png
"""

from __future__ import annotations

import sys

import joblib
import pandas as pd

from webmining.config import load_config
from webmining.ml.data import (
    BASE_FEATURES,
    feature_columns,
    load_modelling_frame,
    split_frames,
    to_matrix,
)
from webmining.ml.importance import feature_groups, group_permutation_importance
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.paths import ML_DIR, REPORT

MODEL = ML_DIR / "gradient_boosting" / "model.joblib"
OUT_CSV = ML_DIR / "importance_gradient_boosting.csv"
OUT_PRICE = ML_DIR / "success_by_price_band.csv"
PRICE_BINS = [-1, 0, 499, 999, 1999, 100000]
PRICE_LABELS = ["free (0)", "0-4.99", "5-9.99", "10-19.99", "20+"]
OUT_FIG = REPORT / "ml" / "figures" / "permutation_importance_gradient_boosting.png"
BAR_COLOR = "#2a78d6"  # ô màu phân loại 1 của bảng mẫu dataviz
INK = "#1f2328"
GRID = "#d9d9d9"


def _plot(df: pd.DataFrame, path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = df.iloc[::-1].reset_index(drop=True)  # barh vẽ từ dưới lên: mức cao nhất ở trên
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(ordered) + 1.4), dpi=150)
    ypos = range(len(ordered))
    ax.barh(
        list(ypos),
        ordered["auc_drop_mean"],
        xerr=ordered["auc_drop_std"],
        color=BAR_COLOR,
        ecolor=INK,
        capsize=3,
        height=0.65,
    )
    ax.set_yticks(list(ypos))
    ax.set_yticklabels(ordered["group"])
    # nhãn giá trị đặt sau đầu thanh sai số để không đè lên thanh lỗi
    for y, row in zip(ypos, ordered.itertuples(index=False), strict=True):
        ax.text(
            row.auc_drop_mean + row.auc_drop_std + 0.003,
            y,
            f"{row.auc_drop_mean:.3f}".replace(".", ","),
            va="center",
            color=INK,
            fontsize=9,
        )
    ax.set_xlim(0, float((ordered["auc_drop_mean"] + ordered["auc_drop_std"]).max()) * 1.15)
    ax.set_xlabel(
        "Mức giảm AUC trên tập test khi xáo trộn nhóm (trung bình ± độ lệch chuẩn)", color=INK
    )
    ax.set_title("Độ quan trọng đặc trưng · tăng cường gradient · tập test", color=INK, loc="left")
    ax.tick_params(colors=INK)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> int:
    banner("PERMUTATION IMPORTANCE · gradient boosting · test set")
    cfg = load_config()["ml"]
    seed = int(cfg["random_seed"])
    repeats = int(cfg["permutation_repeats"])

    if not MODEL.is_file():
        warn(f"Missing {MODEL}. Run scripts/ml/gradient_boosting/train.py first.")
        return 1
    try:
        frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    except FileNotFoundError as exc:
        warn(str(exc))
        return 1

    _, test = split_frames(frame)
    cols = feature_columns(frame)
    model = joblib.load(MODEL)
    n_expected = model.named_steps["imputer"].n_features_in_
    if n_expected != len(cols):
        warn(f"Model expects {n_expected} features, feature table has {len(cols)}")
        return 1

    X_test = to_matrix(test, cols)
    y_test = test["y"]
    groups = feature_groups(cols, BASE_FEATURES)

    section("1. Setup")
    kv([
        ("test games", f"{len(test):,}"),
        ("features", len(cols)),
        ("groups", len(groups)),
        ("repeats per group", repeats),
        ("seed", seed),
    ])

    section("2. Shuffling each group on the test set")
    result = group_permutation_importance(
        model, X_test, y_test, groups, n_repeats=repeats, seed=seed
    )
    table(
        ["group", "columns", "AUC drop (mean)", "std"],
        [
            [r["group"], r["n_columns"], r["auc_drop_mean"], r["auc_drop_std"]]
            for _, r in result.iterrows()
        ],
    )
    ok(f"Baseline test AUC: {result['baseline_auc'].iloc[0]:.4f}")

    section("3. Success rate by price band (labelled games with a price)")
    priced = frame[frame["price_cents"].notna()]
    bands = pd.cut(priced["price_cents"], PRICE_BINS, labels=PRICE_LABELS)
    by_band = (
        priced.assign(price_band=bands)
        .groupby("price_band", observed=True)["y"]
        .agg(success_rate="mean", games="size")
        .reset_index()
    )
    total = pd.DataFrame(
        [{"price_band": "all priced", "success_rate": priced["y"].mean(), "games": len(priced)}]
    )
    by_band = pd.concat([by_band, total], ignore_index=True)
    table(
        ["price band (USD)", "success rate", "games"],
        [[r.price_band, r.success_rate, r.games] for r in by_band.itertuples(index=False)],
    )
    kv([("games with a price", f"{len(priced):,}")])

    section("4. Output")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT_CSV, index=False)
    by_band.to_csv(OUT_PRICE, index=False)
    _plot(result, OUT_FIG)
    kv([("table", OUT_CSV), ("price table", OUT_PRICE), ("figure", OUT_FIG)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
