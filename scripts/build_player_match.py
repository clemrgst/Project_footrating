"""T4 (M1): build data/processed/player_match.parquet from the raw Wyscout files.

    uv run python scripts/build_player_match.py

Rows: the matches of configs/split_matches.csv. Schema: docs/decisions/0003-player-match-table.md.
"""

from footrating.config import PROJECT_ROOT, load_config
from footrating.data.player_match import build_player_match, validate
from footrating.split import load_frozen_split


def main() -> None:
    paths = load_config()["paths"]
    raw_dir = PROJECT_ROOT / paths["raw"]
    out = PROJECT_ROOT / paths["processed"] / "player_match.parquet"

    match_ids = load_frozen_split()["matchId"].tolist()
    df = build_player_match(raw_dir, match_ids)
    validate(df, match_ids)

    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"{out.relative_to(PROJECT_ROOT)}: {len(df):,} rows, {df.shape[1]} columns")
    print(f"matches: {df['matchId'].nunique():,} (split file: {len(set(match_ids)):,})")
    print(df.groupby("competition", observed=True).size().rename("rows").to_string())


if __name__ == "__main__":
    main()
