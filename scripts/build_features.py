"""T7 (M2): add the row-wise features to data/processed/dataset_clean.parquet.

    uv run python scripts/build_features.py

Writes data/processed/features.parquet and results/features_report.csv (per feature: share
of missing values, as a zero or missing denominator gives NaN; median and max). Decision
record 0010.
"""

import pandas as pd

from footrating.config import PROJECT_ROOT, load_config
from footrating.features import FEATURES, add_features, feature_report


def main() -> None:
    config = load_config()
    processed = PROJECT_ROOT / config["paths"]["processed"]
    df = add_features(pd.read_parquet(processed / "dataset_clean.parquet"))
    df.to_parquet(processed / "features.parquet", index=False)
    report = feature_report(df)
    report.to_csv(PROJECT_ROOT / config["paths"]["results"] / "features_report.csv")
    print(f"features.parquet: {len(df)} rows, {len(FEATURES)} features added")
    print(report.to_string())


if __name__ == "__main__":
    main()
