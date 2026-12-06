"""M4: position-aware model (T13).

One copy of the base pipeline per position with at least `min_rows` training rows, plus a
global model fitted on every training row, used for a position that is too small or
unseen. Hyperparameters are shared by all positions. The position comes from the Wyscout
players file (`position` column), never from PlayeRank's `roleCluster`, which is published
with the target.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline

from footrating.config import get_seed
from footrating.evaluation.metrics import evaluate


class PerPositionRegressor(RegressorMixin, BaseEstimator):
    """Fit a clone of `estimator` per position, with a global fallback model.

    X must be a DataFrame with a `position_col` column; that column routes the rows and is
    dropped before the inner estimator sees them.
    """

    def __init__(self, estimator, position_col: str = "position", min_rows: int = 50):
        self.estimator = estimator
        self.position_col = position_col
        self.min_rows = min_rows

    def fit(self, X: pd.DataFrame, y):
        y = np.asarray(y)
        positions = X[self.position_col].to_numpy()
        features = X.drop(columns=self.position_col)
        self.global_model_ = clone(self.estimator).fit(features, y)
        self.models_ = {}
        for position in pd.unique(positions):
            mask = positions == position
            if mask.sum() >= self.min_rows:
                self.models_[position] = clone(self.estimator).fit(features[mask], y[mask])
        return self

    def predict(self, X: pd.DataFrame):
        positions = X[self.position_col].to_numpy()
        features = X.drop(columns=self.position_col)
        pred = np.asarray(self.global_model_.predict(features), dtype=float)
        for position, model in self.models_.items():
            mask = positions == position
            if mask.any():
                pred[mask] = model.predict(features[mask])
        return pred


def build_pipeline(seed: int | None = None) -> Pipeline:
    """Base pipeline (median imputer + random forest), fitted on train only."""
    seed = get_seed() if seed is None else seed
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestRegressor(random_state=seed)),
        ]
    )


def build_model(config: dict[str, Any], seed: int | None = None) -> PerPositionRegressor:
    return PerPositionRegressor(build_pipeline(seed), config["position_col"], config["min_rows"])


def tune(train: pd.DataFrame, config: dict[str, Any], seed: int | None = None):
    """Random search on the training rows, folds grouped by match. Returns the fitted search."""
    seed = get_seed() if seed is None else seed
    X = train[config["features"] + [config["position_col"]]]
    params = {f"estimator__model__{k}": v for k, v in config["param_distributions"].items()}
    search = RandomizedSearchCV(
        build_model(config, seed),
        params,
        n_iter=config["search_budget"],
        scoring="neg_mean_absolute_error",
        cv=GroupKFold(n_splits=config["cv"]),
        random_state=seed,
        n_jobs=-1,  # candidates and folds in parallel; each forest keeps its random_state
    )
    return search.fit(X, train[config["target"]], groups=train[config["group_col"]])


def run(rows: pd.DataFrame, config: dict[str, Any], seed: int | None = None) -> dict[str, float]:
    """Tune on train, score on validation. Test rows are dropped first and never read.

    `rows` needs a `split` column ("train", "validation", "test").
    """
    return run_search(rows, config, seed)[1]


def run_search(
    rows: pd.DataFrame, config: dict[str, Any], seed: int | None = None
) -> tuple[RandomizedSearchCV, dict[str, float]]:
    """Same as `run`, but also returns the fitted search (for scripts/run_experiment.py)."""
    rows = rows[rows["split"] != "test"]
    train, valid = rows[rows["split"] == "train"], rows[rows["split"] == "validation"]
    search = tune(train, config, seed)
    X_valid = valid[config["features"] + [config["position_col"]]]
    scores = evaluate(valid[config["target"]], search.predict(X_valid), valid[config["group_col"]])
    scores = {f"val_{k}": v for k, v in scores.items()}
    return search, {"cv_mae": float(-search.best_score_), **scores}
