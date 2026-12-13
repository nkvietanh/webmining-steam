"""Hai mô hình cơ sở để so sánh.

- prior: luôn dự đoán tỷ lệ success của tập train (không dùng đặc trưng).
- year:  hồi quy logistic chỉ dùng năm phát hành.
Nếu một mô hình phức tạp không hơn hai cơ sở này thì không đáng kể.
"""

from __future__ import annotations

from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from webmining.ml.runner import ModelSpec


def build_prior(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("clf", DummyClassifier(strategy="prior")),
        ]
    )


def build_year(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, random_state=seed)),
        ]
    )


def _year_only(frame) -> list[str]:
    return ["release_year"]


PRIOR = ModelSpec(name="baseline/prior", title="Cơ sở: tỷ lệ train", build=build_prior)
YEAR = ModelSpec(
    name="baseline/year",
    title="Cơ sở: chỉ năm phát hành",
    build=build_year,
    features=_year_only,
)

SPECS = (PRIOR, YEAR)
