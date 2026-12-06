"""M3: position-mean and Ridge baselines (specification, Section 8).

The position-mean baseline predicts the mean target of the player's position, computed on
the training set only. It is the floor every model must beat. The Ridge baseline (T9) is
tuned by GroupKFold by match on the training set only; the test set is never used here.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from footrating.evaluation.metrics import evaluate


class PositionMeanRegressor(RegressorMixin, BaseEstimator):
    """Predict the training mean of y for each position.

    X must be a DataFrame with a `position` column. A position not seen in training gets
    the overall training mean.
    """

    def __init__(self, position_col: str = "position"):
        self.position_col = position_col

    def fit(self, X: pd.DataFrame, y):
        y = pd.Series(np.asarray(y), index=X.index)
        self.means_ = y.groupby(X[self.position_col]).mean().to_dict()
        self.global_mean_ = float(y.mean())
        return self

    def predict(self, X: pd.DataFrame):
        return X[self.position_col].map(self.means_).fillna(self.global_mean_).to_numpy()


def build_ridge_pipeline(numeric: list[str], categorical: list[str], seed: int) -> Pipeline:
    """Median imputer and scaler on numeric columns, one-hot position, then Ridge."""
    prep = ColumnTransformer(
        [
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ]
    )
    return Pipeline([("prep", prep), ("model", Ridge(random_state=seed))])


def alpha_grid(config: dict[str, Any]) -> np.ndarray:
    start, stop, num = config["alpha_logspace"]
    return np.logspace(start, stop, num)


def tune_ridge(train: pd.DataFrame, config: dict[str, Any], seed: int) -> GridSearchCV:
    """Grid search over alpha, GroupKFold(config["cv"]) grouped by match, scored by MAE.

    Fitted on the training rows only; the best alpha is refitted on the whole training set.
    """
    feats = config["features"]
    search = GridSearchCV(
        build_ridge_pipeline(feats["numeric"], feats["categorical"], seed),
        {"model__alpha": alpha_grid(config)},
        scoring="neg_mean_absolute_error",
        cv=GroupKFold(n_splits=config["cv"]),
    )
    X = train[feats["numeric"] + feats["categorical"]]
    return search.fit(X, train[config["target"]], groups=train[config["group_col"]])


def run_baselines(
    rows: pd.DataFrame, config: dict[str, Any], seed: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fit both baselines on train, score them on validation. `rows` needs a `split` column.

    Test rows are dropped first and never read. Returns the results table (one row per
    baseline) and the validation rows with their true value and both predictions.
    """
    rows = rows[rows["split"] != "test"]
    train, valid = rows[rows["split"] == "train"], rows[rows["split"] == "validation"]
    target, group, position = config["target"], config["group_col"], config["position_col"]
    feats = config["features"]["numeric"] + config["features"]["categorical"]

    mean_model = PositionMeanRegressor(position).fit(train[[position]], train[target])
    search = tune_ridge(train, config, seed)

    frame = valid[[group, "playerId", position, config["minutes_col"]]].copy()
    frame["y_true"] = valid[target].to_numpy()
    frame["pred_position_mean"] = mean_model.predict(valid[[position]])
    frame["pred_ridge"] = search.predict(valid[feats])

    results = pd.DataFrame(
        [
            {"model": name, **evaluate(frame["y_true"], frame[f"pred_{name}"], frame[group])}
            for name in ("position_mean", "ridge")
        ]
    )
    results.columns = ["model"] + [f"val_{c}" for c in results.columns[1:]]
    results.insert(1, "cv_mae", [np.nan, float(-search.best_score_)])
    results.insert(2, "alpha", [np.nan, float(search.best_params_["model__alpha"])])
    base_mae = results.loc[0, "val_mae"]
    results["val_mae_reduction_vs_position_mean"] = 1 - results["val_mae"] / base_mae
    results["seed"] = seed
    return results, frame
