"""M3: error analysis of the baselines on the validation set (T9).

Every function takes the validation frame returned by `footrating.baselines.run_baselines`:
one row per player-match with `y_true`, `pred_position_mean` and `pred_ridge`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MINUTES_BANDS = ("<30", "30-60", ">60", "missing")


def minutes_band(minutes) -> pd.Series:
    """Minutes band of each row: "<30", "30-60" (30 and 60 included), ">60", or "missing"
    when the minutes are unknown (decision record 0004: `minutes` may be missing).

    Ordered categorical, so a groupby lists the bands in that order.
    """
    minutes = pd.Series(minutes, dtype=float)
    # NaN fails every comparison, so missing minutes fall to the default band.
    band = np.select(
        [minutes < 30, minutes <= 60, minutes > 60], MINUTES_BANDS[:3], MINUTES_BANDS[3]
    )
    return pd.Series(pd.Categorical(band, MINUTES_BANDS, ordered=True), index=minutes.index)


def error_by_group(frame: pd.DataFrame, by) -> pd.DataFrame:
    """Per group: row count, MAE of both baselines, MAE reduction and mean signed error of Ridge.

    `by` is a column name or a Series aligned with `frame`. Signed error = prediction - true
    value, so a positive bias means Ridge over-rates the group.
    """
    err_mean = (frame["pred_position_mean"] - frame["y_true"]).abs()
    err_ridge = frame["pred_ridge"] - frame["y_true"]
    groups = frame[by] if isinstance(by, str) else by
    out = pd.DataFrame(
        {
            "n": err_ridge.groupby(groups).size(),
            "mae_position_mean": err_mean.groupby(groups).mean(),
            "mae_ridge": err_ridge.abs().groupby(groups).mean(),
            "bias_ridge": err_ridge.groupby(groups).mean(),
        }
    )
    out.insert(3, "mae_reduction", 1 - out["mae_ridge"] / out["mae_position_mean"])
    return out.rename_axis("group").reset_index()


def largest_errors(frame: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    """The k rows with the largest absolute Ridge error, largest first."""
    out = frame.assign(error_ridge=frame["pred_ridge"] - frame["y_true"])
    out["abs_error_ridge"] = out["error_ridge"].abs()
    return out.nlargest(k, "abs_error_ridge").reset_index(drop=True)
