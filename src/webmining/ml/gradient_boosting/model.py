"""Tăng cường gradient (HistGradientBoostingClassifier)."""

from __future__ import annotations

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from webmining.ml.runner import ModelSpec


def build(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            (
                "clf",
                HistGradientBoostingClassifier(random_state=seed, early_stopping=False),
            ),
        ]
    )


GRID: dict[str, list] = {
    "clf__learning_rate": [0.05, 0.1],
    "clf__max_leaf_nodes": [15, 31],
    "clf__max_iter": [200, 400],
}

SPEC = ModelSpec(
    name="gradient_boosting",
    title="Tăng cường gradient",
    build=build,
    grid=GRID,
)
