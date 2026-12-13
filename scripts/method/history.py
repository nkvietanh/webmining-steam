"""Bước 2 hướng 5: tính đặc trưng lịch sử nhà phát hành trên dữ liệu thật.

Cách dùng (từ thư mục gốc dự án):
  uv run python scripts/method/history.py

Tham chiếu: mọi game có nhãn (lịch sử chỉ lấy game phát hành trước năm y - L).
Prior: tỷ lệ success của tập train. Mặc định k = 5, L = 1.
Chỉ kiểm tra tín hiệu trên tập train; tập test không dùng ở bước này.
Ghi data/processed/method/history.parquet và history_stats.json.
"""

from __future__ import annotations

import json
import sys

import pandas as pd
from sklearn.metrics import roc_auc_score

from webmining.method.history import history_features
from webmining.ml.data import load_modelling_frame, split_frames
from webmining.ml.logbox import banner, kv, ok, section, table, warn
from webmining.paths import ML_DIR, PROCESSED

OUT_PARQUET = PROCESSED / "method" / "history.parquet"
OUT_STATS = PROCESSED / "method" / "history_stats.json"
K = 5.0
LAG = 1


def _auc(part: pd.DataFrame) -> float:
    if part["y"].nunique() < 2:
        return float("nan")
    return float(roc_auc_score(part["y"], part["hist_rate"]))


def main() -> int:
    banner("METHOD · STEP 2 · publisher history feature")
    try:
        frame = load_modelling_frame(ML_DIR / "features.parquet", ML_DIR / "splits.parquet")
    except FileNotFoundError as exc:
        warn(str(exc))
        return 1
    train, test = split_frames(frame)
    prior = float(train["y"].mean())
    section("1. Inputs")
    kv([("k", K), ("lag", LAG), ("prior (train success rate)", f"{prior:.4f}")])

    hist = history_features(frame, k=K, lag=LAG, prior=prior)
    out = pd.concat([frame[["app_id", "release_year", "y", "split_time"]], hist], axis=1)

    section("2. Coverage: games with at least one past publisher game")
    rows = []
    splits = (("train", out["split_time"] == "train"), ("test", out["split_time"] == "test"))
    for name, mask in splits:
        part = out[mask]
        covered = int((part["hist_missing"] == 0).sum())
        rows.append([name, len(part), covered, covered / len(part)])
    table(["split", "games", "covered", "share"], rows)

    section("3. Signal check on train only (AUC of hist_rate, covered games)")
    tr = out[(out["split_time"] == "train") & (out["hist_missing"] == 0)]
    train_auc = _auc(tr)
    kv([("covered train games", f"{len(tr):,}"), ("train AUC", f"{train_auc:.4f}")])

    section("3b. Lag sensitivity on train only (lag = 0, 1, 2, 3)")
    lag_rows = []
    for lag in (0, 1, 2, 3):
        h = history_features(frame, k=K, lag=lag, prior=prior)
        sub = frame[["y", "split_time"]].join(h)
        sub = sub[(sub["split_time"] == "train") & (sub["hist_missing"] == 0)]
        lag_rows.append({"lag": lag, "covered_train": int(len(sub)), "train_auc": _auc(sub)})
    table(["lag", "covered train", "train AUC"],
          [[r["lag"], r["covered_train"], r["train_auc"]] for r in lag_rows])

    section("4. Output")
    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT_PARQUET, index=False)
    stats = {
        "k": K,
        "lag": LAG,
        "prior": prior,
        "coverage": {
            r[0]: {"games": int(r[1]), "covered": int(r[2]), "share": float(r[3])} for r in rows
        },
        "train_auc_covered": train_auc,
        "train_covered_games": int(len(tr)),
        "lag_sensitivity_train": lag_rows,
    }
    OUT_STATS.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    kv([("features", OUT_PARQUET), ("stats", OUT_STATS)])
    ok("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
