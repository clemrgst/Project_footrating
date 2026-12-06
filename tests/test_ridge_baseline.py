"""Ridge baseline tuned with GroupKFold (T9, M3), on the SYNTHETIC fixture."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from sklearn.model_selection import GroupKFold

from footrating.baselines import alpha_grid, build_ridge_pipeline, run_baselines, tune_ridge
from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
CONFIG = "configs/experiments/t9_ridge.yaml"
FORBIDDEN = {"roleCluster", "minutesPlayed", "goalScored"}


@pytest.fixture
def rows():
    """Fixture rows with a split column: 4 train, 1 validation, 1 test match."""
    df = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(df[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    return df.merge(split[["matchId", "split"]], on="matchId")


@pytest.fixture
def config():
    """The real T9 config with cv = 3: the fixture has only 4 training matches."""
    cfg = load_config(CONFIG)
    cfg["cv"] = 3
    return cfg


def test_config_is_valid():
    cfg = load_config(CONFIG)
    feats = cfg["features"]["numeric"] + cfg["features"]["categorical"]
    assert cfg["cv"] == 5
    assert not FORBIDDEN & set(feats)
    assert cfg["target"] not in feats
    assert cfg["position_col"] in cfg["features"]["categorical"]
    assert "seed" not in cfg  # the seed comes from get_seed()
    alphas = alpha_grid(cfg)
    assert len(alphas) == 13
    np.testing.assert_allclose([alphas[0], alphas[-1]], [1e-3, 1e3])


def test_pipeline_is_deterministic(rows, config):
    feats = config["features"]
    X, y = rows[feats["numeric"] + feats["categorical"]], rows[config["target"]]
    preds = [
        build_ridge_pipeline(feats["numeric"], feats["categorical"], get_seed())
        .fit(X, y)
        .predict(X)
        for _ in range(2)
    ]
    np.testing.assert_array_equal(preds[0], preds[1])


def test_folds_group_by_match_and_alpha_in_grid(rows, config):
    train = rows[rows["split"] == "train"]
    search = tune_ridge(train, config, get_seed())
    assert isinstance(search.cv, GroupKFold)
    assert search.cv.n_splits == 3
    for fit_idx, val_idx in search.cv.split(train, groups=train["matchId"]):
        assert not set(train["matchId"].iloc[fit_idx]) & set(train["matchId"].iloc[val_idx])
    assert search.best_params_["model__alpha"] in alpha_grid(config)
    assert search.best_score_ < 0  # neg MAE, so cv_mae = -best_score_ > 0


def test_run_baselines_never_uses_test_rows(rows, config):
    """Sentinel: a NaN target on test rows would make fit or evaluate raise if they were used."""
    rows.loc[rows["split"] == "test", config["target"]] = np.nan
    results, frame = run_baselines(rows, config, get_seed())
    assert list(results["model"]) == ["position_mean", "ridge"]
    assert list(results.columns) == [
        "model",
        "cv_mae",
        "alpha",
        "val_mae",
        "val_rmse",
        "val_r2",
        "val_spearman_within_match",
        "val_mae_reduction_vs_position_mean",
        "seed",
    ]
    assert results.loc[0, "val_mae_reduction_vs_position_mean"] == 0
    assert (results["seed"] == get_seed()).all()
    valid_matches = set(rows.loc[rows["split"] == "validation", "matchId"])
    assert set(frame["matchId"]) == valid_matches
    assert not frame[["y_true", "pred_position_mean", "pred_ridge"]].isna().any().any()


def test_script_writes_the_four_tables_in_out(rows, config, tmp_path):
    """Runs the script on the fixture (with its split column) into tmp_path, not results/."""
    rows.to_csv(tmp_path / "rows.csv", index=False)
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    results_before = sorted((PROJECT_ROOT / "results").iterdir())
    subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_baselines.py"),
            "--data",
            str(tmp_path / "rows.csv"),
            "--config",
            str(tmp_path / "config.yaml"),
            "--out",
            str(tmp_path / "out"),
        ],
        check=True,
        capture_output=True,
    )
    written = {p.name for p in (tmp_path / "out").iterdir()}
    assert written == {
        "baseline_results.csv",
        "error_by_position.csv",
        "error_by_minutes.csv",
        "largest_errors.csv",
    }
    assert len(pd.read_csv(tmp_path / "out" / "baseline_results.csv")) == 2
    assert sorted((PROJECT_ROOT / "results").iterdir()) == results_before
