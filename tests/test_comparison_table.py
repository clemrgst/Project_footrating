"""T14 (M4): the one-shot comparison on the test set, run on the SYNTHETIC fixture only.

Every run below writes in a temporary folder; results/ and the real test set are never read.
"""

import copy
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from footrating.baselines import run_baselines
from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.evaluation.comparison import make_comparison
from footrating.evaluation.metrics import evaluate
from footrating.experiments import append_run
from footrating.models import position_aware, random_forest, tuning
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"
SEED = get_seed()
RUNNERS = {
    "hist_gradient_boosting": tuning.run,
    "random_forest": random_forest.run_search,
    "per_position_rf": position_aware.run_search,
}


def dump(config: dict, path: Path) -> str:
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return str(path)


@pytest.fixture(scope="module")
def setup(tmp_path_factory):
    """Fixture data, frozen split, tuned runs and baselines, all in a temporary folder."""
    tmp = tmp_path_factory.mktemp("t14")
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(rows[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    split.to_csv(tmp / "split.csv", index=False)
    rows.to_parquet(tmp / "data.parquet", index=False)
    data = rows.merge(split[["matchId", "split"]], on="matchId")
    numeric = ["minutes", "passes", "accurate_passes", "shots"]

    ridge = load_config("configs/experiments/t9_ridge.yaml") | {"cv": 3}
    configs = {
        "hist_gradient_boosting": {
            "task": "T10", "model": "hist_gradient_boosting", "numeric": numeric,
            "categorical": ["position"], "cv_folds": 3, "search_budget": 2,
            "param_distributions": {"max_iter": [10, 20], "min_samples_leaf": [2, 5]},
        },
        "random_forest": load_config("configs/experiments/t12_rf.yaml")
        | {"cv": 3, "search_budget": 2,
           "param_grid": {"n_estimators": [10], "max_depth": [None, 3]}},
        "per_position_rf": load_config("configs/experiments/t13_position.yaml")
        | {"cv": 3, "search_budget": 2, "min_rows": 3,
           "param_distributions": {"n_estimators": [10], "max_depth": [None, 3]}},
    }  # fmt: skip
    models = {
        "position_mean": {"config": dump(ridge, tmp / "ridge.yaml")},
        "ridge": {"config": str(tmp / "ridge.yaml")},
    }
    for i, (name, config) in enumerate(configs.items()):
        search, scores = RUNNERS[name](data[data["split"] != "test"], config, SEED)
        run_id = f"RUN-{i}"
        append_run(
            {"run_id": run_id, "task": f"T{i}", "model": name,
             "config": dump(config, tmp / f"{name}.yaml"), "seed": SEED,
             "search_budget": 2, "cv_folds": 3,
             "best_params": json.dumps(search.best_params_, sort_keys=True), **scores},
            path=tmp / "experiments.csv",
        )  # fmt: skip
        models[name] = {"run_id": run_id}
    results, _ = run_baselines(data, ridge, SEED)
    results.to_csv(tmp / "baseline_results.csv", index=False)

    config = {
        "task": "T14", "data": str(tmp / "data.parquet"), "split": str(tmp / "split.csv"),
        "target": "playerankScore", "position_col": "position",
        "experiments": str(tmp / "experiments.csv"),
        "baselines": str(tmp / "baseline_results.csv"),
        "predictions": str(tmp / "test_predictions.parquet"),
        "n_boot": 20, "level": 0.95, "reference": "ridge", "models": models,
    }  # fmt: skip
    return config, data


def run(config, tmp_path):
    return make_comparison(config, SEED, tmp_path / "results", check_git=False)


def test_writes_the_three_tables_and_the_predictions(setup, tmp_path):
    config, data = setup
    table = run(config, tmp_path)
    out = tmp_path / "results"
    assert sorted(p.name for p in out.iterdir()) == [
        "comparison_by_position.csv", "comparison_table.csv", "comparison_vs_ridge.csv",
    ]  # fmt: skip
    assert set(table["model"]) == set(config["models"])
    assert table["val_mae"].is_monotonic_increasing
    for m in ["mae", "rmse", "r2", "spearman_within_match"]:
        assert {f"val_{m}", f"test_{m}", f"test_{m}_ci_low", f"test_{m}_ci_high"} <= set(table)
    test = data[data["split"] == "test"]
    assert (table["n_test_matches"] == test["matchId"].nunique()).all()
    assert (table["n_test_rows"] == len(test)).all()
    vs_ridge = pd.read_csv(out / "comparison_vs_ridge.csv")
    assert set(vs_ridge["model"]) == set(config["models"]) - {"ridge"}
    by_position = pd.read_csv(out / "comparison_by_position.csv")
    assert (by_position.groupby("model")["n_rows"].sum() == len(test)).all()


def test_test_scores_are_evaluate_on_the_saved_predictions(setup, tmp_path):
    config, _ = setup
    table = run(config, tmp_path).set_index("model")
    preds = pd.read_parquet(config["predictions"])
    for name in config["models"]:
        scores = evaluate(preds["y_true"], preds[f"pred_{name}"], preds["matchId"])
        assert table.loc[name, "test_mae"] == pytest.approx(scores["mae"])
        assert table.loc[name, "test_r2"] == pytest.approx(scores["r2"])


def test_refuses_a_second_run(setup, tmp_path):
    config, _ = setup
    run(config, tmp_path)
    with pytest.raises(FileExistsError):
        run(config, tmp_path)


def test_refuses_a_missing_run(setup, tmp_path):
    config = copy.deepcopy(setup[0])
    config["models"]["random_forest"]["run_id"] = "RUN-404"
    with pytest.raises(ValueError, match="not in"):
        run(config, tmp_path)
    assert not (tmp_path / "results").exists()


def test_refuses_a_run_of_another_model(setup, tmp_path):
    config = copy.deepcopy(setup[0])
    config["models"]["random_forest"]["run_id"] = config["models"]["per_position_rf"]["run_id"]
    with pytest.raises(ValueError, match="per_position_rf run"):
        run(config, tmp_path)


def test_stops_before_the_test_set_if_validation_is_not_reproduced(setup, tmp_path):
    config = copy.deepcopy(setup[0])
    runs = pd.read_csv(config["experiments"])
    runs.loc[runs["model"] == "random_forest", "val_mae"] *= 1.01
    runs.to_csv(tmp_path / "tampered.csv", index=False)
    config["experiments"] = str(tmp_path / "tampered.csv")
    config["predictions"] = str(tmp_path / "test_predictions.parquet")
    with pytest.raises(RuntimeError, match="random_forest: validation mae"):
        run(config, tmp_path)
    assert not (tmp_path / "results").exists()
    assert not (tmp_path / "test_predictions.parquet").exists()


def test_real_config_is_complete():
    config = load_config("configs/experiments/t14_comparison.yaml")
    assert "seed" not in config
    assert config["reference"] in config["models"]
    assert isinstance(config["n_boot"], int) and config["n_boot"] > 0
    assert 0 < config["level"] < 1
    assert str(config["predictions"]).startswith("data/")  # never tracked
    assert set(config["models"]) == {
        "position_mean", "ridge", "hist_gradient_boosting", "random_forest", "per_position_rf",
    }  # fmt: skip
    assert (PROJECT_ROOT / config["split"]).exists()
