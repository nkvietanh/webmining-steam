"""Kiểm tra độ bền của mô hình hướng 4 (Phần 6).

Cách dùng (từ thư mục gốc dự án, sau khi đã chạy Phần 2–4):
  uv run python scripts/ml/robustness.py

Mô hình: tăng cường gradient với siêu tham số đã chọn ở Phần 4 (không dò lại).
Chạy lại trên:
  - 12 biến thể nhãn trong sensitivity (data/processed/sensitivity/game_label_variants.parquet);
  - nhãn mặc định, chỉ giữ game có ít nhất ml.min_reviews_robust review.
Biến thể mặc định phải cho đúng AUC của mô hình chính (kiểm tra tự động).

Ghi:
  data/processed/ml/robustness.csv
  data/processed/ml/robustness_label_counts.csv
  data/processed/ml/robustness/raw_fields_union.parquet (cache)
  report/ml/ket_qua_do_ben.md
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from webmining.config import load_config
from webmining.ml.baseline.model import build_year
from webmining.ml.data import feature_columns, split_frames, to_matrix
from webmining.ml.evaluate import compute_metrics
from webmining.ml.features import build_feature_table
from webmining.ml.gradient_boosting.model import build as build_gbm
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.ml.raw_fields import extract_raw_fields
from webmining.ml.robustness import build_variant_frame, paired_auc_difference
from webmining.paths import ML_DIR, NETWORK_DIR, RAW_STEAMSPY, RAW_STORE, REPORT, SENSITIVITY_DIR

DEFAULT_VARIANT = "labelled|failure|w0.80"
VARIANTS = SENSITIVITY_DIR / "game_label_variants.parquet"
GAMES = NETWORK_DIR / "games.parquet"
GENRES = NETWORK_DIR / "game_genre.parquet"
FEATURES = ML_DIR / "features.parquet"
GBM_PARAMS = ML_DIR / "gradient_boosting" / "best_params.json"
GBM_RESULT = ML_DIR / "gradient_boosting" / "test_metrics.json"
RAW_CACHE = ML_DIR / "robustness" / "raw_fields_union.parquet"
OUT_CSV = ML_DIR / "robustness.csv"
OUT_COUNTS = ML_DIR / "robustness_label_counts.csv"
OUT_REPORT = REPORT / "ml" / "ket_qua_do_ben.md"


def _union_features(variants: pd.DataFrame, features: pd.DataFrame, genres_keys: list[str]):
    """Đặc trưng cho mọi game có nhãn ở ít nhất một biến thể (cùng cách với Phần 2)."""
    labelled = variants[variants["label"].isin(["success", "failure"])]
    union_ids = sorted(int(a) for a in labelled["app_id"].unique())

    if RAW_CACHE.is_file():
        raw = pd.read_parquet(RAW_CACHE)
    else:
        raw, summary = extract_raw_fields(union_ids, RAW_STEAMSPY, RAW_STORE)
        RAW_CACHE.parent.mkdir(parents=True, exist_ok=True)
        raw.to_parquet(RAW_CACHE, index=False)
        kv([(k, v) for k, v in summary.items()])
    raw = raw[raw["app_id"].isin(union_ids)]

    default = variants[variants["variant"] == DEFAULT_VARIANT].set_index("app_id")
    games = pd.read_parquet(GAMES)
    base = (
        games[games["app_id"].isin(union_ids)][
            ["app_id", "developer", "publisher", "price_cents", "n_genres"]
        ]
        .merge(raw, on="app_id", how="inner")
        .merge(default[["release_year", "total_reviews"]].reset_index(), on="app_id")
    )
    base["label"] = "middle"  # chỗ giữ; nhãn thật được gán theo từng biến thể
    genre_pairs = pd.read_parquet(GENRES)
    frame = build_feature_table(base, genre_pairs, genres_keys)
    return frame, default["total_reviews"]


def _check_against_main(frame: pd.DataFrame, features: pd.DataFrame) -> None:
    ids = set(features["app_id"])
    sub = frame[frame["app_id"].isin(ids)].set_index("app_id").sort_index()
    ref = features.set_index("app_id").sort_index()
    cols = [c for c in features.columns if c not in ("app_id", "label", "developer", "publisher")]
    for col in cols:
        a = sub[col].astype("float64").to_numpy()
        b = ref[col].astype("float64").to_numpy()
        same = np.allclose(a, b, equal_nan=True)
        if not same:
            raise ValueError(f"Đặc trưng {col} dựng lại không khớp features.parquet")
    ok(f"Rebuilt features match features.parquet on {len(ids):,} games")


def _fit_and_score(frame: pd.DataFrame, params: dict, seed: int, reps: int, cut: int) -> dict:
    cols = feature_columns(frame)
    train, test = split_frames(frame)
    model = build_gbm(seed).set_params(**params).fit(to_matrix(train, cols), train["y"])
    year = build_year(seed).fit(to_matrix(train, ["release_year"]), train["y"])
    p_model = model.predict_proba(to_matrix(test, cols))[:, 1]
    p_year = year.predict_proba(to_matrix(test, ["release_year"]))[:, 1]
    metrics = compute_metrics(test["y"], p_model)
    year_auc = compute_metrics(test["y"], p_year)["auc"]
    diff, lo, hi = paired_auc_difference(test["y"], p_model, p_year, reps=reps, seed=seed)
    return {
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "test_success_rate": float(test["y"].mean()),
        "auc": metrics["auc"],
        "f1": metrics["f1"],
        "accuracy": metrics["accuracy"],
        "auc_year_only": year_auc,
        "auc_diff": diff,
        "auc_diff_lo": lo,
        "auc_diff_hi": hi,
    }


def _write_report(df: pd.DataFrame, reps: int, min_reviews: int) -> None:
    lines = [
        "# Kiểm tra độ bền: mô hình hướng 4",
        "",
        "File này do `scripts/ml/robustness.py` sinh ra. Không sửa tay.",
        "",
        "Mô hình: tăng cường gradient với siêu tham số đã chọn ở Phần 4, không dò lại. "
        "Tập test: game phát hành từ năm cắt trở đi, nhãn của từng biến thể. "
        f"Hiệu AUC = mô hình − cơ sở \"chỉ năm\", bootstrap ghép cặp {reps} lần theo game.",
        "",
        f"Dòng \"≥ {min_reviews} review\" chỉ giữ game có ít nhất {min_reviews} review.",
        "",
        "| Kiểm tra | Train | Test | Tỷ lệ success | AUC | AUC chỉ năm | Hiệu AUC | KTC hiệu |",
        "|---|---|---|---|---|---|---|---|",
    ]

    def v(x: float, d: int = 3) -> str:
        return "—" if x != x else f"{x:.{d}f}".replace(".", ",")

    for _, r in df.iterrows():
        lines.append(
            f"| {r['check']} | {r['n_train']:,} | {r['n_test']:,} | {v(r['test_success_rate'])} | "
            f"{v(r['auc'])} | {v(r['auc_year_only'])} | {v(r['auc_diff'])} | "
            f"[{v(r['auc_diff_lo'])}; {v(r['auc_diff_hi'])}] |"
        )
    lines.append("")
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    banner("ROBUSTNESS · gradient boosting · Part 6")
    cfg = load_config()["ml"]
    seed = int(cfg["random_seed"])
    reps = int(cfg["bootstrap_reps"])
    cut = int(cfg["test_cut_year"])
    min_reviews = int(cfg["min_reviews_robust"])

    for path in (VARIANTS, GAMES, GENRES, FEATURES, GBM_PARAMS, GBM_RESULT):
        if not path.is_file():
            warn(f"Missing {path}")
            return 1

    section("1. Inputs")
    variants = pd.read_parquet(VARIANTS)
    features = pd.read_parquet(FEATURES)
    params = json.loads(GBM_PARAMS.read_text(encoding="utf-8"))
    main_auc = json.loads(GBM_RESULT.read_text(encoding="utf-8"))["metrics"]["auc"]
    genre_keys = [c[len("genre_"):] for c in features.columns
                  if c.startswith("genre_") and c != "genre_khac"]
    kv([
        ("label rows (variants)", f"{len(variants):,}"),
        ("genre columns", len(genre_keys)),
        ("GBM params", params),
    ])

    section("2. Rebuild features for every game labelled under any variant")
    frame_all, total_reviews = _union_features(variants, features, genre_keys)
    kv([("games", f"{frame_all['app_id'].nunique():,}")])
    _check_against_main(frame_all, features)

    section("3. Fit and score each variant (fixed hyperparameters)")
    rows = []
    for vid in sorted(variants["variant"].unique()):
        labels = variants[variants["variant"] == vid].set_index("app_id")["label"]
        frame = build_variant_frame(frame_all, labels, total_reviews, cut)
        train, test = split_frames(frame)
        if train["y"].nunique() < 2 or test["y"].nunique() < 2:
            warn(f"{vid}: one class missing, skipped")
            continue
        result = _fit_and_score(frame, params, seed, reps, cut)
        rows.append({"check": vid, **result})
    default_label = variants[variants["variant"] == DEFAULT_VARIANT].set_index("app_id")["label"]
    frame_min = build_variant_frame(
        frame_all, default_label, total_reviews, cut, min_reviews=min_reviews
    )
    rows.append({"check": f"default, ≥ {min_reviews} reviews",
                 **_fit_and_score(frame_min, params, seed, reps, cut)})

    df = pd.DataFrame(rows)
    table(
        ["check", "train", "test", "AUC", "AUC year-only", "AUC diff", "diff lo", "diff hi"],
        [[r["check"], r["n_train"], r["n_test"], r["auc"], r["auc_year_only"], r["auc_diff"],
          r["auc_diff_lo"], r["auc_diff_hi"]] for _, r in df.iterrows()],
    )

    section("4. Label counts per variant")
    counts = (
        variants.assign(is_labelled=variants["label"].isin(["success", "failure"]))
        .groupby("variant")["label"]
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("success", "failure"):
        if col not in counts:
            counts[col] = 0
    counts["labelled_total"] = counts["success"] + counts["failure"]
    counts = counts[["variant", "success", "failure", "labelled_total"]]
    table(
        ["variant", "success", "failure", "labelled total"],
        [[r.variant, r.success, r.failure, r.labelled_total] for r in counts.itertuples()],
    )
    counts.to_csv(OUT_COUNTS, index=False)

    section("5. Sanity check")
    default_auc = df.loc[df["check"] == DEFAULT_VARIANT, "auc"].iloc[0]
    if abs(default_auc - main_auc) > 1e-6:
        warn(f"Default variant AUC {default_auc:.6f} differs from main model {main_auc:.6f}")
        return 1
    ok(f"Default variant reproduces main model AUC {main_auc:.4f}")

    section("6. Output")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False)
    _write_report(df, reps, min_reviews)
    kv([("table", OUT_CSV), ("label counts", OUT_COUNTS), ("report", OUT_REPORT)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
