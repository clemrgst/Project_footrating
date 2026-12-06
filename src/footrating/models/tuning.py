"""M4: tune a model with GroupKFold by match on the training set, then score validation (T10).

The test set is never read here: it is used once, in T14.
"""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from footrating.evaluation.metrics import evaluate

MODELS = {"hist_gradient_boosting": HistGradientBoostingRegressor}
TARGET = "playerankScore"


def make_pipeline(model: str, numeric: list[str], categorical: list[str], seed: int) -> Pipeline:
    """Numeric columns as they are, one-hot categorical columns (fitted inside the Pipeline)."""
    pre = ColumnTransformer(
        [
            ("num", "passthrough", numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
        ]
    )
    return Pipeline([("pre", pre), ("model", MODELS[model](random_state=seed))])


def tune(train: pd.DataFrame, config: dict, seed: int) -> RandomizedSearchCV:
    """Random search over config["param_distributions"], n_iter = config["search_budget"],
    scored by MAE with GroupKFold grouped by matchId on the training rows only."""
    if "split" in train and set(train["split"]) != {"train"}:
        raise ValueError("tune() must receive training rows only")
    pipe = make_pipeline(config["model"], config["numeric"], config["categorical"], seed)
    search = RandomizedSearchCV(
        pipe,
        {f"model__{k}": v for k, v in config["param_distributions"].items()},
        n_iter=config["search_budget"],
        scoring="neg_mean_absolute_error",
        cv=GroupKFold(n_splits=config["cv_folds"]),
        random_state=seed,
        n_jobs=-1,
    )
    search.fit(
        train[config["numeric"] + config["categorical"]], train[TARGET], groups=train["matchId"]
    )
    return search


def run(data: pd.DataFrame, config: dict, seed: int) -> tuple[RandomizedSearchCV, dict]:
    """Tune on train, score the refitted best model on validation. Test rows are refused."""
    if "test" in set(data["split"]):
        raise ValueError("the test set is used once, in T14: drop it before run()")
    train, valid = data[data["split"] == "train"], data[data["split"] == "validation"]
    search = tune(train, config, seed)
    pred = search.predict(valid[config["numeric"] + config["categorical"]])
    scores = evaluate(valid[TARGET], pred, valid["matchId"])
    return search, {"cv_mae": -search.best_score_, **{f"val_{k}": v for k, v in scores.items()}}
