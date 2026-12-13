"""Rừng ngẫu nhiên (random forest)."""

from __future__ import annotations

from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from webmining.ml.runner import ModelSpec


def build(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            (
                "clf",
                RandomForestClassifier(n_estimators=300, random_state=seed, n_jobs=-1),
            ),
        ]
    )


GRID: dict[str, list] = {
    "clf__max_depth": [None, 8, 16],
    "clf__min_samples_leaf": [1, 5, 20],
}

SPEC = ModelSpec(name="random_forest", title="Rừng ngẫu nhiên", build=build, grid=GRID)
