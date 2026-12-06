"""M2: cleaning rules applied to data/processed/dataset.parquet (T6).

Each rule is a fixed row filter (no statistic is estimated from the data), so it can be
applied to every set without leakage. Rules and reasons: decision record 0006.
"""

from __future__ import annotations

import pandas as pd

KEYS = ["matchId", "playerId"]
TARGET = "playerankScore"


def clean(df: pd.DataFrame, min_minutes: float) -> tuple[pd.DataFrame, dict[str, int]]:
    """Apply the rules in order; return the clean table and the rows dropped by each rule."""
    report = {"rows_in": len(df)}
    steps = [
        ("dropped_duplicate_key", lambda d: ~d.duplicated(subset=KEYS)),
        ("dropped_missing_target", lambda d: d[TARGET].notna()),
        ("dropped_missing_role", lambda d: d["role"].notna()),
        ("dropped_missing_minutes", lambda d: d["minutes"].notna()),
        ("dropped_low_minutes", lambda d: d["minutes"] >= min_minutes),
    ]
    for name, keep in steps:
        mask = keep(df)
        report[name] = int((~mask).sum())
        df = df[mask]
    report["rows_out"] = len(df)
    return df.reset_index(drop=True), report


def missing_share(df: pd.DataFrame) -> pd.Series:
    """Share of missing values per column, columns with at least one missing value only."""
    share = df.isna().mean()
    return share[share > 0].sort_values(ascending=False)
