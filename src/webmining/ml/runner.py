"""Khung huấn luyện chung cho các mô hình hướng 4 (Phần 4).

Mỗi mô hình khai báo một `ModelSpec` trong thư mục riêng của nó. Hàm `run_model` làm phần còn lại:
dò siêu tham số bằng GroupKFold trên train, refit, đánh giá một lần trên test,
ghi đầu ra và báo cáo.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from math import prod
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GridSearchCV, GroupKFold

from webmining.ml import logbox
from webmining.ml.data import TARGET, feature_columns, split_frames, to_matrix
from webmining.ml.evaluate import bootstrap_ci, compute_metrics
from webmining.ml.splits import group_key


@dataclass(frozen=True)
class ModelSpec:
    """Mô tả một mô hình.

    name:      đường dẫn tương đối trong data/processed/ml/ và report/ml/ (ví dụ "logreg").
    title:     tên hiển thị trong log và báo cáo.
    build:     hàm nhận seed, trả về estimator chưa huấn luyện (thường là Pipeline).
    grid:      lưới siêu tham số. Rỗng thì không dò, huấn luyện trực tiếp.
    features:  hàm chọn cột đặc trưng từ bảng đầy đủ.
    """

    name: str
    title: str
    build: Callable[[int], Any]
    grid: dict[str, list[Any]] = field(default_factory=dict)
    features: Callable[[pd.DataFrame], list[str]] = feature_columns


def _param_label(params: dict[str, Any]) -> str:
    if not params:
        return "(mặc định)"
    return ", ".join(f"{k.split('__')[-1]}={v}" for k, v in params.items())


def _cv_summary(search: GridSearchCV) -> pd.DataFrame:
    results = pd.DataFrame(search.cv_results_).sort_values("rank_test_score")
    return pd.DataFrame(
        {
            "tham số": results["params"].map(_param_label),
            "AUC CV trung bình": results["mean_test_score"].astype(float),
            "độ lệch chuẩn": results["std_test_score"].astype(float),
            "hạng": results["rank_test_score"].astype(int),
            "thời gian fit TB (s)": results["mean_fit_time"].astype(float),
        }
    )


def run_model(
    spec: ModelSpec,
    frame: pd.DataFrame,
    out_dir: Path,
    report_dir: Path,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    """Huấn luyện, đánh giá và ghi đầu ra của một mô hình. Trả về dict kết quả test."""
    seed = int(cfg["random_seed"])
    cv_folds = int(cfg["cv_folds"])
    reps = int(cfg["bootstrap_reps"])

    logbox.banner(f"TRAINING · {spec.title}")
    started = time.monotonic()

    train_df, test_df = split_frames(frame)
    cols = spec.features(frame)
    X_train = to_matrix(train_df, cols)
    X_test = to_matrix(test_df, cols)
    y_train = train_df[TARGET].to_numpy()
    y_test = test_df[TARGET].to_numpy()

    logbox.section("1. Data")
    logbox.kv(
        [
            ("train", f"{len(train_df):,} games · success rate {y_train.mean():.3f}"),
            ("test", f"{len(test_df):,} games · success rate {y_test.mean():.3f}"),
            ("features", len(cols)),
        ]
    )

    cv_table = pd.DataFrame()
    best_params: dict[str, Any] = {}
    if spec.grid:
        n_candidates = prod(len(v) for v in spec.grid.values())
        n_fits = n_candidates * cv_folds
        logbox.section(f"2. Hyperparameter search · GroupKFold {cv_folds} folds on train")
        logbox.kv(
            [
                ("candidate combinations", n_candidates),
                ("folds", cv_folds),
                ("total fits", n_fits),
            ]
        )
        groups = group_key(train_df).to_numpy()
        splits = list(GroupKFold(n_splits=cv_folds).split(X_train, y_train, groups))
        search = GridSearchCV(
            spec.build(seed),
            spec.grid,
            scoring="roc_auc",
            cv=splits,
            refit=True,
            n_jobs=1,
            error_score="raise",
        )
        search_started = time.monotonic()
        search.fit(X_train, y_train)
        logbox.ok(f"Search finished in {time.monotonic() - search_started:.1f}s")

        cv_table = _cv_summary(search)
        logbox.table(
            ["parameters", "mean CV AUC", "std", "rank", "mean fit time (s)"],
            cv_table.values.tolist(),
        )
        best_params = {k: _json_value(v) for k, v in search.best_params_.items()}
        logbox.ok(f"Best parameters: {_param_label(search.best_params_)}")
        estimator = search.best_estimator_
    else:
        logbox.section("2. Training (no hyperparameter search)")
        fit_started = time.monotonic()
        estimator = spec.build(seed).fit(X_train, y_train)
        logbox.ok(f"Training finished in {time.monotonic() - fit_started:.1f}s")

    logbox.section("3. Evaluation on test set")
    proba = estimator.predict_proba(X_test)[:, 1]
    metrics = compute_metrics(y_test, proba)
    cis = bootstrap_ci(y_test, proba, reps=reps, seed=seed)
    logbox.table(
        ["metric", "value", "95% CI low", "95% CI high"],
        [
            [m, metrics[m], cis[m][0], cis[m][1]]
            for m in ("auc", "f1", "accuracy")
        ],
    )
    logbox.kv([("bootstrap", f"{reps} resamples by game · seed {seed}")])

    logbox.section("4. Writing outputs")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "best_params.json").write_text(
        json.dumps(best_params, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not cv_table.empty:
        cv_table.to_csv(out_dir / "cv_results.csv", index=False)
    payload = {
        "name": spec.name,
        "title": spec.title,
        "features": cols,
        "n_train": int(len(train_df)),
        "n_test": int(len(test_df)),
        "metrics": metrics,
        "bootstrap_ci": {m: list(v) for m, v in cis.items()},
        "bootstrap_reps": reps,
        "seed": seed,
    }
    (out_dir / "test_metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    pd.DataFrame(
        {"app_id": test_df["app_id"].to_numpy(), "y_true": y_test, "proba": proba}
    ).to_parquet(out_dir / "test_predictions.parquet", index=False)
    joblib.dump(estimator, out_dir / "model.joblib")

    elapsed = time.monotonic() - started
    write_report(
        report_dir / "ket_qua.md",
        spec=spec,
        payload=payload,
        best_params=best_params,
        cv_table=cv_table,
        elapsed=elapsed,
    )
    logbox.ok(f"Outputs: {out_dir}")
    logbox.ok(f"Report: {report_dir / 'ket_qua.md'}")
    logbox.ok(f"Total time: {elapsed:.1f}s")
    return payload


def _json_value(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    return value


def _vn(value: float, digits: int = 3) -> str:
    """Số thập phân theo kiểu Việt Nam (dấu phẩy)."""
    if value != value:
        return "—"
    return f"{value:.{digits}f}".replace(".", ",")


def write_report(
    path: Path,
    *,
    spec: ModelSpec,
    payload: dict[str, Any],
    best_params: dict[str, Any],
    cv_table: pd.DataFrame,
    elapsed: float,
) -> None:
    metrics = payload["metrics"]
    cis = payload["bootstrap_ci"]
    lines: list[str] = [
        f"# Kết quả huấn luyện: {spec.title}",
        "",
        "File này do `src/webmining/ml/runner.py` sinh ra khi chạy script huấn luyện. "
        "Không sửa tay; chạy lại script để cập nhật.",
        "",
        "## Dữ liệu",
        "",
        f"- Train (phát hành trước năm cắt): {payload['n_train']:,} game.",
        f"- Test (phát hành từ năm cắt): {payload['n_test']:,} game.",
        f"- Số đặc trưng: {len(payload['features'])}.",
        f"- Hạt giống ngẫu nhiên: {payload['seed']}.",
        "",
        "Đặc trưng:",
        "",
        "```",
        ", ".join(payload["features"]),
        "```",
        "",
    ]

    if best_params:
        lines += ["## Dò siêu tham số", "",
                  f"Tham số tốt nhất: `{_param_label(best_params)}`.", "",
                  "Dò bằng GroupKFold trên tập train, chỉ số là AUC. Tập test không được dùng.",
                  "", "| " + " | ".join(cv_table.columns) + " |",
                  "|" + "|".join("---" for _ in cv_table.columns) + "|"]
        for row in cv_table.itertuples(index=False):
            cells = [str(row[0]),
                     _vn(row[1]), _vn(row[2]), str(int(row[3])), _vn(row[4], 2)]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")

    lines += [
        "## Kết quả trên tập test",
        "",
        "Ngưỡng phân loại 0,5. Lớp dương là success. Khoảng tin cậy 95% bằng bootstrap theo game.",
        "",
        "| Chỉ số | Giá trị | KTC 95% dưới | KTC 95% trên |",
        "|---|---|---|---|",
    ]
    for m, label in (("auc", "AUC"), ("f1", "F1"), ("accuracy", "Độ chính xác")):
        lo, hi = cis[m]
        lines.append(f"| {label} | {_vn(metrics[m])} | {_vn(lo)} | {_vn(hi)} |")
    lines += [
        "",
        f"Tỷ lệ success trong test: {_vn(metrics['success_rate'])}.",
        "",
        "## Thời gian",
        "",
        f"Tổng thời gian chạy: {_vn(elapsed, 1)} giây.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def run_from_script(spec: ModelSpec, features_path: Path, splits_path: Path,
                    out_root: Path, report_root: Path, cfg: dict[str, Any]) -> int:
    """Điểm vào chung cho các script huấn luyện. Trả về mã thoát."""
    from webmining.ml.data import load_modelling_frame

    try:
        frame = load_modelling_frame(features_path, splits_path)
    except FileNotFoundError as exc:
        logbox.warn(str(exc))
        return 1
    run_model(
        spec,
        frame,
        out_dir=out_root / spec.name,
        report_dir=report_root / spec.name,
        cfg=cfg,
    )
    return 0
