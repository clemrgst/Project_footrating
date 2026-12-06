"""M4: Random Forest tuned with GroupKFold by match on the training set (T12).

Every transformation is fitted inside the Pipeline, so within each fold it only sees that
fold's training matches. The test set is never used here: it is used once, in T14.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from footrating.evaluation.metrics import evaluate


def build_pipeline(numeric: list[str], categorical: list[str], seed: int) -> Pipeline:
    """Median imputer on numeric columns, one-hot position, then a Random Forest.

    No scaler: tree splits do not depend on the scale of a feature.
    """
    prep = ColumnTransformer(
        [
            ("num", SimpleImputer(strategy="median"), list(numeric)),
            ("cat", OneHotEncoder(handle_unknown="ignore"), list(categorical)),
        ]
    )
    model = RandomForestRegressor(random_state=seed, n_jobs=-1)
    return Pipeline([("prep", prep), ("model", model)])


def tune(train: pd.DataFrame, config: dict[str, Any], seed: int) -> RandomizedSearchCV:
    """Random search over config["param_grid"], GroupKFold(config["cv"]) grouped by matchId.

    The best configuration is refitted on the whole training set.
    """
    feats = config["features"]
    search = RandomizedSearchCV(
        build_pipeline(feats["numeric"], feats["categorical"], seed),
        {f"model__{name}": values for name, values in config["param_grid"].items()},
        n_iter=config["search_budget"],
        scoring="neg_mean_absolute_error",
        cv=GroupKFold(n_splits=config["cv"]),
        random_state=seed,
    )
    X = train[feats["numeric"] + feats["categorical"]]
    search.fit(X, train[config["target"]], groups=train["matchId"])
    return search


def run(rows: pd.DataFrame, config: dict[str, Any], seed: int) -> dict[str, float]:
    """Tune on train, score on validation. `rows` needs a `split` column.

    Test rows are dropped first. Returns cv_mae and the four validation metrics.
    """
    return run_search(rows, config, seed)[1]


def run_search(
    rows: pd.DataFrame, config: dict[str, Any], seed: int
) -> tuple[RandomizedSearchCV, dict[str, float]]:
    """Same as `run`, but also returns the fitted search (for scripts/run_experiment.py)."""
    rows = rows[rows["split"] != "test"]
    train = rows[rows["split"] == "train"]
    valid = rows[rows["split"] == "validation"]
    search = tune(train, config, seed)
    feats = config["features"]
    pred = search.predict(valid[feats["numeric"] + feats["categorical"]])
    scores = evaluate(valid[config["target"]], pred, valid["matchId"])
    return search, {"cv_mae": -search.best_score_, **{f"val_{k}": v for k, v in scores.items()}}
