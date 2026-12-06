"""T14 (M4): score the frozen models ONCE on the test set, with bootstrap CIs over matches.

    uv run python scripts/make_comparison_table.py configs/experiments/t14_comparison.yaml

Refuses to run if results/comparison_table.csv exists or if the git working tree is not
clean. Refits each model on train with its frozen hyperparameters and stops if it does not
reproduce its logged validation scores; only then reads the test rows. Writes
results/comparison_table.csv, comparison_vs_ridge.csv, comparison_by_position.csv and
data/processed/test_predictions.parquet (not tracked). Decision record 0011.
"""

import argparse

from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.evaluation.comparison import make_comparison


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config")
    args = parser.parse_args()
    results = PROJECT_ROOT / load_config()["paths"]["results"]
    table = make_comparison(load_config(args.config), get_seed(), results)
    print(table.T.to_string(header=False))


if __name__ == "__main__":
    main()
