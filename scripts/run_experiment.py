"""Run one experiment config: tune on train (GroupKFold by match), score validation,
append one line to results/experiments.csv. The test set is dropped before anything.

    uv run python scripts/run_experiment.py configs/experiments/t10_hgb.yaml
"""

import argparse
import json

import pandas as pd

from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.experiments import append_run
from footrating.models.tuning import run
from footrating.split import load_frozen_split


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    config, seed = load_config(args.config), get_seed()

    data = pd.read_parquet(PROJECT_ROOT / config["data"])
    data = data.merge(load_frozen_split()[["matchId", "split"]], on="matchId", how="inner")
    data = data[data["split"] != "test"]

    search, scores = run(data, config, seed)
    line = append_run(
        {
            "run_id": f"{config['task']}-{pd.Timestamp.now():%Y%m%d-%H%M%S}",
            "task": config["task"],
            "model": config["model"],
            "config": args.config,
            "seed": seed,
            "search_budget": config["search_budget"],
            "cv_folds": config["cv_folds"],
            "best_params": json.dumps(search.best_params_, sort_keys=True),
            **scores,
        }
    )
    print(line.T.to_string(header=False))


if __name__ == "__main__":
    main()
