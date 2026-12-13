"""Hồi quy logistic có chuẩn hóa (mô hình tuyến tính)."""

from __future__ import annotations

from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from webmining.ml.runner import ModelSpec


def build(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, random_state=seed)),
        ]
    )


GRID: dict[str, list] = {"clf__C": [0.01, 0.1, 1.0, 10.0]}

SPEC = ModelSpec(name="logreg", title="Hồi quy logistic", build=build, grid=GRID)
