"""T10: GroupKFold tuning and the experiments.csv format, on the SYNTHETIC fixture."""

from pathlib import Path

import pandas as pd
import pytest

from footrating.config import load_config
from footrating.experiments import COLUMNS, append_run
from footrating.models.tuning import run, tune
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
CONFIG = {
    "model": "hist_gradient_boosting",
    "cv_folds": 2,
    "search_budget": 2,
    "categorical": ["position"],
    "numeric": ["minutes", "passes", "accurate_passes", "shots"],
    "param_distributions": {"max_iter": [10, 20], "min_samples_leaf": [2, 5]},
}


def fixture_with_split() -> pd.DataFrame:
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(rows[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    return rows.merge(split[["matchId", "split"]], on="matchId")


def test_run_refuses_the_test_set():
    with pytest.raises(ValueError, match="test set"):
        run(fixture_with_split(), CONFIG, seed=42)


def test_tune_refuses_validation_rows():
    data = fixture_with_split()
    with pytest.raises(ValueError, match="training rows only"):
        tune(data[data["split"] != "test"], CONFIG, seed=42)


def test_run_scores_validation_and_is_reproducible():
    data = fixture_with_split()
    data = data[data["split"] != "test"]
    search1, scores1 = run(data, CONFIG, seed=42)
    search2, scores2 = run(data, CONFIG, seed=42)
    assert set(scores1) == {"cv_mae", "val_mae", "val_rmse", "val_r2", "val_spearman_within_match"}
    assert scores1 == scores2
    assert search1.best_params_ == search2.best_params_
    # GroupKFold: no match in both the fitting and the scoring part of a fold
    train = data[data["split"] == "train"]
    for fit_idx, score_idx in search1.cv.split(train, groups=train["matchId"]):
        fit_m = set(train["matchId"].iloc[fit_idx])
        assert not fit_m & set(train["matchId"].iloc[score_idx])


def test_append_run_writes_the_fixed_columns(tmp_path):
    out = tmp_path / "experiments.csv"
    row = {c: 0 for c in COLUMNS if c not in ("git_commit", "date")}
    append_run(row, out)
    append_run(row, out)
    df = pd.read_csv(out)
    assert list(df.columns) == COLUMNS and len(df) == 2
    with pytest.raises(ValueError):
        append_run({"run_id": 1}, out)
