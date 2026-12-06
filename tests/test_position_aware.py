"""Position-aware model (T13, M4), on the SYNTHETIC fixture only."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyRegressor

from footrating.config import load_config
from footrating.models.position_aware import (
    PerPositionRegressor,
    build_pipeline,
    run,
    tune,
)
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
CONFIG = "configs/experiments/t13_position.yaml"


def _rows() -> pd.DataFrame:
    """Fixture rows with a chronological split by match (4 train, 1 validation, 1 test)."""
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(rows[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    return rows.merge(split[["matchId", "split"]], on="matchId")


def _small_config() -> dict:
    """Experiment config shrunk for the 60-row fixture so `make check` stays fast."""
    cfg = load_config(CONFIG)
    cfg.update(cv=3, min_rows=3, search_budget=2)
    cfg["param_distributions"] = {"n_estimators": [10, 20], "max_depth": [None, 3]}
    return cfg


def test_config_is_valid():
    cfg = load_config(CONFIG)
    assert cfg["model"] == "per_position_rf"
    assert cfg["cv"] == 5 and cfg["search_budget"] == 20 and cfg["min_rows"] == 50
    assert "seed" not in cfg  # the global seed comes from get_seed()
    assert cfg["position_col"] == "position"
    forbidden = {cfg["target"], "roleCluster", "minutesPlayed", "goalScored", "matchId"}
    assert not forbidden & set(cfg["features"])
    columns = set(pd.read_csv(FIXTURE, nrows=0).columns)
    assert set(cfg["features"]) <= columns


def test_routes_by_position_with_global_fallback():
    X = pd.DataFrame({"position": ["A", "A", "A", "B"], "x": [0.0, 1.0, 2.0, 3.0]})
    model = PerPositionRegressor(DummyRegressor(), min_rows=3).fit(X, [1.0, 1.0, 1.0, 10.0])
    # A has 3 rows -> own model (mean 1); B has 1 row < 3 and C is unseen -> global
    # model, mean (1 + 1 + 1 + 10) / 4 = 3.25
    assert set(model.models_) == {"A"}
    pred = model.predict(pd.DataFrame({"position": ["B", "A", "C"], "x": [0.0, 0.0, 0.0]}))
    np.testing.assert_allclose(pred, [3.25, 1.0, 3.25])


def test_clone_and_get_params():
    model = PerPositionRegressor(build_pipeline(seed=0), min_rows=7)
    copy = clone(model)
    assert copy.get_params()["min_rows"] == 7
    assert copy.get_params()["estimator__model__random_state"] == 0
    copy.set_params(estimator__model__max_depth=3)
    assert model.get_params()["estimator__model__max_depth"] is None  # original untouched


def test_pipeline_is_deterministic():
    cfg = _small_config()
    train = _rows().query("split == 'train'")
    X, y = train[cfg["features"]], train[cfg["target"]]
    first = build_pipeline().fit(X, y).predict(X)
    second = build_pipeline().fit(X, y).predict(X)
    np.testing.assert_allclose(first, second, rtol=1e-12)


def test_tune_folds_never_share_a_match():
    cfg = _small_config()
    train = _rows().query("split == 'train'")
    search = tune(train, cfg)
    assert search.n_splits_ == 3
    X, groups = train[cfg["features"] + ["position"]], train["matchId"]
    for fit_idx, val_idx in search.cv.split(X, groups=groups):
        assert not set(groups.iloc[fit_idx]) & set(groups.iloc[val_idx])


def test_run_ignores_test_rows():
    cfg = _small_config()
    rows = _rows()
    scores = run(rows, cfg)
    assert set(scores) == {
        "cv_mae",
        "val_mae",
        "val_rmse",
        "val_r2",
        "val_spearman_within_match",
    }
    assert all(np.isfinite(v) for v in scores.values())

    # Sentinel: a NaN target on test rows must change nothing (a forest cannot fit NaN y).
    rows.loc[rows["split"] == "test", cfg["target"]] = np.nan
    assert run(rows, cfg) == scores
