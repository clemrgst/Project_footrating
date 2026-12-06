"""M2: features computed from one row only (T7): success rates, a spatial share, per-90 values.

Each value uses columns of the same row (one player in one match), so no statistic is
estimated from other rows and the function can be applied to every set without leakage.
A zero or missing denominator gives NaN (never inf); the models' Pipelines impute it on
the training rows only (median imputer) or handle it natively (gradient boosting).
Per-90 values use `minutes` recomputed in T5, never PlayeRank's minutesPlayed.
"""

from __future__ import annotations

import pandas as pd

from footrating.data.player_match import COUNTS, PAIRS

# name -> (numerator, denominator)
RATES = {f"{part}_rate": (part, total) for part, total in PAIRS}
SHARE = {"final_third_share": ("events_final_third", "events")}
# No goalkeeper is rated (saves, gk_exits); cards happen at most once or twice a match.
NOT_PER90 = {"saves", "gk_exits", "yellow_cards", "red_cards"}
PER90 = [c for c in [*COUNTS, "goals"] if c not in NOT_PER90]
FEATURES = [*RATES, *SHARE, *(f"{c}_p90" for c in PER90)]


def _ratio(num: pd.Series, den: pd.Series) -> pd.Series:
    """num / den, NaN where den is 0 or missing."""
    den = den.astype(float)
    return num / den.where(den > 0)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with the FEATURES columns added."""
    new = {name: _ratio(df[num], df[den]) for name, (num, den) in {**RATES, **SHARE}.items()}
    new |= {f"{c}_p90": _ratio(90 * df[c], df["minutes"]) for c in PER90}
    return pd.concat([df, pd.DataFrame(new, index=df.index)], axis=1)


def feature_report(df: pd.DataFrame) -> pd.DataFrame:
    """Missing share, median and max of each feature (median and max ignore NaN)."""
    f = df[FEATURES]
    report = pd.DataFrame({"missing_share": f.isna().mean(), "median": f.median(), "max": f.max()})
    return report.rename_axis("feature")
