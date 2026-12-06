"""T6 (M2): apply the cleaning rules to data/processed/dataset.parquet.

    uv run python scripts/clean_dataset.py

Writes data/processed/dataset_clean.parquet and results/cleaning_report.csv (rows dropped
by each rule). Decision record 0006.
"""

import pandas as pd

from footrating.cleaning import clean, missing_share
from footrating.config import PROJECT_ROOT, load_config


def main() -> None:
    config = load_config()
    processed = PROJECT_ROOT / config["paths"]["processed"]
    df = pd.read_parquet(processed / "dataset.parquet")
    print("missing values (share):")
    print(missing_share(df).to_string() or "none")
    clean_df, report = clean(df, config["cleaning"]["min_minutes"])
    clean_df.to_parquet(processed / "dataset_clean.parquet", index=False)
    out = PROJECT_ROOT / config["paths"]["results"] / "cleaning_report.csv"
    pd.Series(report, name="rows").rename_axis("step").to_csv(out)
    print(pd.Series(report).to_string())


if __name__ == "__main__":
    main()
