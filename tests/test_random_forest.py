"""Random Forest tuned with GroupKFold (T12, M4), on the SYNTHETIC fixture."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.model_selection import GroupKFold

from footrating.config import get_seed, load_config
from footrating.models.random_forest import build_pipeline, run, tune
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
FORBIDDEN = {"roleCluster", "minutesPlayed", "goalScored"}


@pytest.fixture
def rows():
    """Fixture rows with a split column: 4 train, 1 validation, 1 test match."""
    df = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(df[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    return df.merge(split[["matchId", "split"]], on="matchId")


@pytest.fixture
def config():
    """The real T12 config with cv = 3 and a tiny grid, so the tests stay fast."""
    cfg = load_config("configs/experiments/t12_rf.yaml")
    cfg["cv"] = 3
    cfg["search_budget"] = 2
    cfg["param_grid"] = {"n_estimators": [10], "max_depth": [None, 3]}
    return cfg


def test_config_is_valid():
    cfg = load_config("configs/experiments/t12_rf.yaml")
    grid_size = math.prod(len(values) for values in cfg["param_grid"].values())
    feats = cfg["features"]["numeric"] + cfg["features"]["categorical"]
    assert cfg["cv"] == 5
    assert 1 <= cfg["search_budget"] <= grid_size
    assert not FORBIDDEN & set(feats)
    assert cfg["target"] not in feats
    assert "seed" not in cfg  # the seed comes from get_seed()


def test_pipeline_is_deterministic(rows, config):
    feats = config["features"]
    X, y = rows[feats["numeric"] + feats["categorical"]], rows[config["target"]]
    preds = [
        build_pipeline(feats["numeric"], feats["categorical"], get_seed()).fit(X, y).predict(X)
        for _ in range(2)
    ]
    # Same seed, same trees. n_jobs=-1 sums the tree predictions in a thread-dependent
    # order, so results can differ in the last bits (about 1e-18): compare with rtol.
    np.testing.assert_allclose(preds[0], preds[1], rtol=1e-12)


def test_folds_group_by_match(rows, config):
    train = rows[rows["split"] == "train"]
    search = tune(train, config, get_seed())
    assert isinstance(search.cv, GroupKFold)
    assert search.cv.n_splits == 3
    folds = search.cv.split(train, groups=train["matchId"])
    for fit_idx, val_idx in folds:
        fit_matches = set(train["matchId"].iloc[fit_idx])
        val_matches = set(train["matchId"].iloc[val_idx])
        assert not fit_matches & val_matches
    assert search.best_score_ < 0  # neg MAE, so cv_mae = -best_score_ > 0


def test_test_rows_never_used(rows, config):
    """Sentinel: a NaN target on test rows would make fit or evaluate raise if they were used."""
    rows.loc[rows["split"] == "test", config["target"]] = np.nan
    result = run(rows, config, get_seed())
    assert set(result) == {
        "cv_mae",
        "val_mae",
        "val_rmse",
        "val_r2",
        "val_spearman_within_match",
    }
    assert not any("test" in key for key in result)
    assert result["cv_mae"] > 0
    assert all(math.isfinite(result[k]) for k in ("cv_mae", "val_mae", "val_rmse", "val_r2"))
