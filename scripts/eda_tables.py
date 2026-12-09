"""T6 (M2): save the EDA tables and figure used in the report, training matches only.

    uv run python scripts/eda_tables.py

Writes results/target_by_minutes.csv (before cleaning: evidence for the 10-minute rule,
decision record 0006), results/target_by_role.csv and results/target_by_role.png (after
cleaning). Validation and test matches are never read, so no choice can use their target.
"""

import pandas as pd

from footrating.config import PROJECT_ROOT, load_config
from footrating.eda import plot_target_by_role, target_by_minutes, target_by_role
from footrating.split import load_frozen_split


def main() -> None:
    config = load_config()
    processed = PROJECT_ROOT / config["paths"]["processed"]
    results = PROJECT_ROOT / config["paths"]["results"]
    split = load_frozen_split()
    train_ids = split.loc[split["split"] == "train", "matchId"]

    raw = pd.read_parquet(processed / "dataset.parquet")
    clean = pd.read_parquet(processed / "dataset_clean.parquet")
    raw, clean = raw[raw["matchId"].isin(train_ids)], clean[clean["matchId"].isin(train_ids)]

    target_by_minutes(raw).to_csv(results / "target_by_minutes.csv")
    target_by_role(clean).rename_axis("scope").to_csv(results / "target_by_role.csv")
    plot_target_by_role(clean).savefig(results / "target_by_role.png", dpi=150, bbox_inches="tight")
    print(target_by_minutes(raw).round(4).to_string())
    print(target_by_role(clean).round(4).to_string())


if __name__ == "__main__":
    main()
