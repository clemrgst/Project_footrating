"""Real-run configs of T9, T12, T13 and the model dispatch of scripts/run_experiment.py.

The configs are checked against t10_hgb.yaml (features.parquet is not in the repository);
the dispatch runs on the SYNTHETIC fixture with the fixture configs, shrunk.
"""

import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

from footrating.config import PROJECT_ROOT, load_config
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
FORBIDDEN = {"playerankScore", "roleCluster", "minutesPlayed", "goalScored", "matchId"}
T10_NUMERIC = load_config("configs/experiments/t10_hgb.yaml")["numeric"]
SCORES = {"cv_mae", "val_mae", "val_rmse", "val_r2", "val_spearman_within_match"}


def _script():
    path = PROJECT_ROOT / "scripts" / "run_experiment.py"
    spec = importlib.util.spec_from_file_location("run_experiment", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows() -> pd.DataFrame:
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(rows[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    return rows.merge(split[["matchId", "split"]], on="matchId")


def test_real_configs_use_t10_features_role_and_five_folds():
    t9 = load_config("configs/experiments/t9_ridge_real.yaml")
    t12 = load_config("configs/experiments/t12_rf_real.yaml")
    t13 = load_config("configs/experiments/t13_position_real.yaml")
    assert t9["features"]["numeric"] == t12["features"]["numeric"] == T10_NUMERIC
    assert t13["features"] == T10_NUMERIC
    assert t9["features"]["categorical"] == t12["features"]["categorical"] == ["role"]
    assert t9["position_col"] == t13["position_col"] == "role"
    for cfg, feats in (
        (t9, t9["features"]["numeric"]),
        (t12, t12["features"]["numeric"]),
        (t13, t13["features"]),
    ):
        assert cfg["cv"] == 5
        assert "seed" not in cfg
        assert not FORBIDDEN & set(feats)
    assert t12["data"] == t13["data"] == "data/processed/features.parquet"


def test_t12_and_t13_share_the_reduced_grid_with_budget_20():
    t12 = load_config("configs/experiments/t12_rf_real.yaml")
    t13 = load_config("configs/experiments/t13_position_real.yaml")
    assert t12["param_grid"] == t13["param_distributions"]
    assert t12["search_budget"] == t13["search_budget"] == 20
    assert 20 <= math.prod(len(v) for v in t12["param_grid"].values())


@pytest.mark.parametrize(
    ("config_path", "shrink"),
    [
        ("configs/experiments/t12_rf.yaml", {"cv": 3, "search_budget": 2}),
        ("configs/experiments/t13_position.yaml", {"cv": 3, "search_budget": 2, "min_rows": 3}),
    ],
)
def test_dispatch_returns_search_and_same_scores_as_run(config_path, shrink):
    cfg = load_config(config_path) | shrink
    grid = "param_grid" if "param_grid" in cfg else "param_distributions"
    cfg[grid] = {"n_estimators": [10], "max_depth": [None, 3]}
    rows = _rows()
    rows = rows[rows["split"] != "test"]
    search, scores = _script().RUNNERS[cfg["model"]](rows, cfg, 42)
    assert set(scores) == SCORES
    assert set(search.best_params_) == set(search.param_distributions)
    module = {"random_forest": "random_forest", "per_position_rf": "position_aware"}
    run = importlib.import_module(f"footrating.models.{module[cfg['model']]}").run
    assert run(rows, cfg, 42) == pytest.approx(scores, rel=1e-12)
