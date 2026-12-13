"""Đọc và lọc dữ liệu cho dashboard hướng 4 (Phần 7). Không huấn luyện lại trong dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from webmining.ml.data import SUCCESS


def _read_csv(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path) if path.is_file() else None


def load_model_table(ml_dir: Path) -> pd.DataFrame | None:
    """Bảng so sánh mô hình (model_comparison.csv). None nếu chưa có."""
    return _read_csv(ml_dir / "model_comparison.csv")


def load_importance(ml_dir: Path) -> pd.DataFrame | None:
    """Độ quan trọng đặc trưng theo nhóm (importance_gradient_boosting.csv)."""
    return _read_csv(ml_dir / "importance_gradient_boosting.csv")


def load_price_bands(ml_dir: Path) -> pd.DataFrame | None:
    """Tỷ lệ success theo khoảng giá (success_by_price_band.csv)."""
    return _read_csv(ml_dir / "success_by_price_band.csv")


def load_robustness(ml_dir: Path) -> pd.DataFrame | None:
    """Kết quả kiểm tra độ bền (robustness.csv)."""
    return _read_csv(ml_dir / "robustness.csv")


def load_best_params(ml_dir: Path, model_names: list[str]) -> dict[str, dict]:
    """Tham số tốt nhất của từng mô hình. Mô hình chưa có file thì bỏ qua."""
    out: dict[str, dict] = {}
    for name in model_names:
        path = ml_dir / name / "best_params.json"
        if path.is_file():
            out[name] = json.loads(path.read_text(encoding="utf-8"))
    return out


def load_labelled_features(ml_dir: Path) -> pd.DataFrame | None:
    """Bảng đặc trưng của game có nhãn mặc định (features.parquet). Chỉ giữ cột cần cho lọc."""
    path = ml_dir / "features.parquet"
    if not path.is_file():
        return None
    frame = pd.read_parquet(path)
    keep = ["app_id", "label", "release_year"] + [
        c for c in frame.columns if c.startswith("genre_")
    ]
    return frame[keep].copy()


def genre_options(frame: pd.DataFrame) -> list[tuple[str, str]]:
    """Cặp (tên cột, tên hiển thị) cho các thể loại one-hot. Bỏ cột "khác" đưa về cuối."""
    cols = [c for c in frame.columns if c.startswith("genre_") and c != "genre_khac"]
    options = [(c, c[len("genre_"):].replace("_", " ")) for c in sorted(cols)]
    if "genre_khac" in frame.columns:
        options.append(("genre_khac", "other genres"))
    return options


def filter_games(
    frame: pd.DataFrame,
    year_range: tuple[int, int],
    genre_column: str | None,
) -> pd.DataFrame:
    """Lọc theo khoảng năm (gồm hai đầu) và một cột thể loại (None = tất cả game)."""
    lo, hi = year_range
    out = frame[(frame["release_year"] >= lo) & (frame["release_year"] <= hi)]
    if genre_column is not None:
        out = out[out[genre_column] == 1]
    return out


def success_by_year(filtered: pd.DataFrame) -> pd.DataFrame:
    """Số game và tỷ lệ success theo năm phát hành."""
    if filtered.empty:
        return pd.DataFrame(columns=["release_year", "games", "success_rate"])
    grouped = filtered.groupby("release_year")["label"]
    out = pd.DataFrame(
        {
            "release_year": grouped.size().index,
            "games": grouped.size().to_numpy(),
            "success_rate": grouped.apply(lambda s: (s == SUCCESS).mean()).to_numpy(),
        }
    )
    return out.reset_index(drop=True)
