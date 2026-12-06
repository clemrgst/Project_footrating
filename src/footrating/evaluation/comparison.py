"""M4: final comparison of the frozen models on the test set (T14, decision 0011).

The test set is used once, by scripts/make_comparison_table.py. Before any prediction on
test rows, every model is refitted on the training set with its frozen hyperparameters and
must reproduce its logged validation scores.
"""

from __future__ import annotations

import json
import math
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from footrating.baselines import PositionMeanRegressor, build_ridge_pipeline
from footrating.config import PROJECT_ROOT, load_config
from footrating.evaluation.bootstrap import (
    bootstrap_draws,
    confidence_table,
    mae_reduction,
    percentile_ci,
)
from footrating.evaluation.metrics import evaluate, mae
from footrating.experiments import git_commit
from footrating.models import position_aware, random_forest, tuning
from footrating.split import load_frozen_split

TABLE = "comparison_table.csv"
METRICS = ["mae", "rmse", "r2", "spearman_within_match"]
RTOL = 1e-9  # the forest sums trees in a thread-dependent order (decision 0007)


def path(p: str | Path) -> Path:
    return PROJECT_ROOT / p  # an absolute p stays as it is


def frozen_models(config: dict[str, Any]) -> list[dict[str, Any]]:
    """One entry per model: name, source, model config, hyperparameters, logged validation."""
    runs = pd.read_csv(path(config["experiments"])).set_index("run_id")
    baselines = pd.read_csv(path(config["baselines"])).set_index("model")
    models = []
    for name, spec in config["models"].items():
        if "run_id" in spec:
            run_id = spec["run_id"]
            if run_id not in runs.index:
                raise ValueError(f"{name}: run {run_id} not in {config['experiments']}")
            line = runs.loc[run_id]
            if line["model"] != name:
                raise ValueError(f"{name}: run {run_id} is a {line['model']} run")
            model_config, params = load_config(line["config"]), json.loads(line["best_params"])
            source = run_id
        else:
            line = baselines.loc[name]
            model_config = load_config(spec["config"])
            params = {"model__alpha": float(line["alpha"])} if name == "ridge" else {}
            source = config["baselines"]
        logged = {m: float(line[f"val_{m}"]) for m in METRICS}
        models.append(
            {"name": name, "source": source, "config": model_config, "params": params} | logged
        )
    return models


def build(name: str, config: dict[str, Any], seed: int):
    """Unfitted estimator and its input columns, as in the model's own task."""
    if name == "position_mean":
        return PositionMeanRegressor(config["position_col"]), [config["position_col"]]
    if name == "per_position_rf":
        columns = config["features"] + [config["position_col"]]
        return position_aware.build_model(config, seed), columns
    if name == "hist_gradient_boosting":
        num, cat = config["numeric"], config["categorical"]
        return tuning.make_pipeline(name, num, cat, seed), num + cat
    num, cat = config["features"]["numeric"], config["features"]["categorical"]
    builder = {"ridge": build_ridge_pipeline, "random_forest": random_forest.build_pipeline}
    return builder[name](num, cat, seed), num + cat


def require_clean_git() -> None:
    out = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=True
    )
    if out.stdout.strip():
        raise RuntimeError("commit or remove every change first: git_commit must name this code")


def make_comparison(
    config: dict[str, Any], seed: int, results: Path, check_git: bool = True
) -> pd.DataFrame:
    """Refit, check validation, then score the test set once. Returns the comparison table."""
    if (results / TABLE).exists():
        raise FileExistsError(f"{results / TABLE} exists: the test set has already been used")
    if check_git:
        require_clean_git()
    target, position = config["target"], config["position_col"]
    models = frozen_models(config)

    data = pd.read_parquet(path(config["data"]))
    split = load_frozen_split(path(config["split"]))[["matchId", "split"]]
    data = data.merge(split, on="matchId", how="inner")
    train, valid = data[data["split"] == "train"], data[data["split"] == "validation"]

    for m in models:
        estimator, columns = build(m["name"], m["config"], seed)
        m["fitted"] = estimator.set_params(**m["params"]).fit(train[columns], train[target])
        m["columns"] = columns
        scores = evaluate(valid[target], m["fitted"].predict(valid[columns]), valid["matchId"])
        for metric, value in scores.items():
            if not math.isclose(value, m[metric], rel_tol=RTOL):
                raise RuntimeError(
                    f"{m['name']}: validation {metric} {value} differs from the logged {m[metric]}"
                )

    # The test rows are read from here on, once.
    test = data[data["split"] == "test"]
    y = test[target].to_numpy()
    preds = {m["name"]: m["fitted"].predict(test[m["columns"]]) for m in models}
    draws = bootstrap_draws(y, preds, test["matchId"], config["n_boot"], seed)

    level, reference = config["level"], config["reference"]
    tests = confidence_table(y, preds, test["matchId"], draws, level).set_index("model")
    table = pd.DataFrame(
        [{"model": m["name"], "source": m["source"]} | {f"val_{k}": m[k] for k in METRICS}
         for m in models]
    ).set_index("model")  # fmt: skip
    table = table.join(tests.add_prefix("test_")).reset_index()
    table = table.assign(
        n_test_matches=test["matchId"].nunique(),
        n_test_rows=len(test),
        n_boot=config["n_boot"],
        level=level,
        seed=seed,
        git_commit=git_commit(),
        date=datetime.now().isoformat(timespec="seconds"),
    ).sort_values("val_mae")

    reductions = mae_reduction(draws, reference)
    vs_ref = []
    for name, pred in preds.items():
        if name == reference:
            continue
        low, high = percentile_ci(
            reductions.loc[reductions["model"] == name, "mae_reduction"], level
        )
        point = 1 - mae(y, pred) / mae(y, preds[reference])
        vs_ref.append(
            {"model": name, "reference": reference, "test_mae_reduction": point,
             "ci_low": low, "ci_high": high, "excludes_zero": low > 0 or high < 0}
        )  # fmt: skip

    frame = test[["matchId", "playerId", position]].assign(y_true=y)
    by_position = [
        {"model": name, position: role, "n_rows": len(g), "test_mae": mae(g["y_true"], g[name])}
        for name, pred in preds.items()
        for role, g in frame.assign(**{name: pred}).groupby(position)
    ]
    frame = frame.assign(**{f"pred_{name}": pred for name, pred in preds.items()})

    results.mkdir(parents=True, exist_ok=True)
    write = {"index": False, "lineterminator": "\n"}
    pd.DataFrame(vs_ref).to_csv(results / "comparison_vs_ridge.csv", **write)
    pd.DataFrame(by_position).to_csv(results / "comparison_by_position.csv", **write)
    path(config["predictions"]).parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path(config["predictions"]), index=False)
    table.to_csv(results / TABLE, **write)  # last: its presence marks the test as used
    return table
