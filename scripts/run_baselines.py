"""T9 (M3): fit the position-mean and Ridge baselines on train, score them on validation, and
write the error analysis.

    uv run python scripts/run_baselines.py --data <player-match table (.parquet or .csv)>

If the table has no `split` column, the frozen split (configs/split_matches.csv) is joined
on matchId. The test set is never read. Writes four CSV files in --out (default results/):
baseline_results.csv, error_by_position.csv, error_by_minutes.csv, largest_errors.csv.
"""

import argparse
from pathlib import Path

import pandas as pd

from footrating.baselines import run_baselines
from footrating.config import PROJECT_ROOT, get_seed, load_config
from footrating.evaluation.error_analysis import error_by_group, largest_errors, minutes_band
from footrating.split import load_frozen_split


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--config", default="configs/experiments/t9_ridge.yaml")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "results")
    args = parser.parse_args()

    config = load_config(args.config)
    read = pd.read_parquet if args.data.suffix == ".parquet" else pd.read_csv
    rows = read(args.data)
    if "split" not in rows.columns:
        rows = rows.merge(load_frozen_split()[["matchId", "split"]], on="matchId")

    results, frame = run_baselines(rows, config, get_seed())
    tables = {
        "baseline_results.csv": results,
        "error_by_position.csv": error_by_group(frame, config["position_col"]),
        "error_by_minutes.csv": error_by_group(frame, minutes_band(frame[config["minutes_col"]])),
        "largest_errors.csv": largest_errors(frame, k=10),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(args.out / name, index=False, lineterminator="\n")
        print(f"{name} written ({len(table)} rows)")
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
