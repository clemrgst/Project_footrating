"""Slide figures from the T14 comparison CSVs (reads results/ only, never data/ or test).

    uv run python scripts/plot_comparison.py

Reads results/comparison_table.csv and results/comparison_vs_ridge.csv, writes
results/comparison_mae.png and results/comparison_vs_ridge.png.
"""

import pandas as pd

from footrating.config import PROJECT_ROOT, load_config
from footrating.evaluation.figures import plot_test_mae, plot_vs_ridge


def main() -> None:
    results = PROJECT_ROOT / load_config()["paths"]["results"]
    plot_test_mae(pd.read_csv(results / "comparison_table.csv"), results / "comparison_mae.png")
    plot_vs_ridge(
        pd.read_csv(results / "comparison_vs_ridge.csv"), results / "comparison_vs_ridge.png"
    )
    print("wrote", results / "comparison_mae.png", "and", results / "comparison_vs_ridge.png")


if __name__ == "__main__":
    main()
