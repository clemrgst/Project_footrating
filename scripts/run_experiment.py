"""Run one experiment config: tune on train (GroupKFold by match), score validation,
append one line to results/experiments.csv. The test set is dropped before anything.

    uv run python scripts/run_experiment.py configs/experiments/t10_hgb.yaml
    uv run python scripts/run_experiment.py configs/experiments/t12_rf_real.yaml
    uv run python scripts/run_experiment.py configs/experiments/t13_position_real.yaml
"""

import argparse
import json

import pandas as pd

from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.experiments import append_run
from footrating.models import position_aware, random_forest, tuning
from footrating.split import load_frozen_split

# config["model"] -> function returning (fitted search, scores); test rows already dropped
RUNNERS = {
    "hist_gradient_boosting": tuning.run,
    "random_forest": random_forest.run_search,
    "per_position_rf": position_aware.run_search,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    config, seed = load_config(args.config), get_seed()

    data = pd.read_parquet(PROJECT_ROOT / config["data"])
    data = data.merge(load_frozen_split()[["matchId", "split"]], on="matchId", how="inner")
    data = data[data["split"] != "test"]

    search, scores = RUNNERS[config["model"]](data, config, seed)
    line = append_run(
        {
            "run_id": f"{config['task']}-{pd.Timestamp.now():%Y%m%d-%H%M%S}",
            "task": config["task"],
            "model": config["model"],
            "config": args.config,
            "seed": seed,
            "search_budget": config["search_budget"],
            "cv_folds": config.get("cv_folds", config.get("cv")),  # T10 / T12, T13 key
            "best_params": json.dumps(search.best_params_, sort_keys=True),
            **scores,
        }
    )
    print(line.T.to_string(header=False))


if __name__ == "__main__":
    main()
