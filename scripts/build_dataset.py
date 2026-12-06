"""T5 (M1): add recomputed minutes and goals and the target to the player-match table.

    uv run python scripts/build_dataset.py

Reads data/processed/player_match.parquet (T4) and the raw files; writes
data/processed/dataset.parquet and results/join_report.csv. Decision record 0004.
"""

import json

import pandas as pd

from footrating.config import PROJECT_ROOT, load_config
from footrating.data.dataset import agreement, join_target, minutes_goals, validate


def main() -> None:
    paths = load_config()["paths"]
    raw = PROJECT_ROOT / paths["raw"]
    processed = PROJECT_ROOT / paths["processed"]

    player_match = pd.read_parquet(processed / "player_match.parquet")
    mg = minutes_goals(raw, set(player_match["matchId"]))
    playerank = pd.DataFrame(json.loads((raw / "playerank.json").read_text(encoding="utf-8")))
    dataset, report = join_target(player_match, mg, playerank)
    validate(dataset)
    report |= agreement(dataset, pd.read_parquet(processed / "playerank_side_info.parquet"))

    dataset.to_parquet(processed / "dataset.parquet", index=False)
    out = PROJECT_ROOT / paths["results"] / "join_report.csv"
    pd.Series(report, name="value").rename_axis("metric").to_csv(out)
    print(f"data/processed/dataset.parquet: {len(dataset):,} rows, {dataset.shape[1]} columns")
    print(pd.Series(report).to_string())


if __name__ == "__main__":
    main()
