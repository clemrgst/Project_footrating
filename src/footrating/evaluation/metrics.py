"""M3: evaluation metrics (specification, Section 9).

MAE is the primary metric. Within-match Spearman answers "does the model rank the
players of a match correctly?": one Spearman correlation per match, averaged over matches.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


def mae(y_true, y_pred) -> float:
    return float(mean_absolute_error(y_true, y_pred))


def rmse(y_true, y_pred) -> float:
    return float(root_mean_squared_error(y_true, y_pred))


def r2(y_true, y_pred) -> float:
    return float(r2_score(y_true, y_pred))


def within_match_spearman(y_true, y_pred, match_ids) -> float:
    """Mean over matches of the Spearman correlation between true and predicted scores.

    A match is skipped when its correlation is undefined: fewer than two players, or all
    true or all predicted values equal. Returns NaN if every match is skipped.
    """
    df = pd.DataFrame({"true": np.asarray(y_true), "pred": np.asarray(y_pred)})
    df["match"] = np.asarray(match_ids)
    rhos = []
    for _, g in df.groupby("match"):
        if len(g) < 2 or g["true"].nunique() < 2 or g["pred"].nunique() < 2:
            continue
        rhos.append(spearmanr(g["true"], g["pred"]).statistic)
    return float(np.mean(rhos)) if rhos else float("nan")


def evaluate(y_true, y_pred, match_ids) -> dict[str, float]:
    """All four metrics in one dict, in the order of the results tables."""
    return {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "r2": r2(y_true, y_pred),
        "spearman_within_match": within_match_spearman(y_true, y_pred, match_ids),
    }
