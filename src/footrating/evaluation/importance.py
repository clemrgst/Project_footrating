"""M4: permutation importance on validation, overall and per position (T11).

The model is refitted on train with the best parameters logged by T10; importances are
measured on validation (never on test), as the increase in MAE when a column is shuffled.
"""

from __future__ import annotations

import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline

TARGET = "playerankScore"


def importance_table(
    model: Pipeline,
    valid: pd.DataFrame,
    features: list[str],
    group: str,
    seed: int,
    repeats: int = 10,
) -> pd.DataFrame:
    """One row per (scope, feature): scope is "all" or one value of `group` (e.g. a role)."""
    scopes = [("all", valid)] + [(str(k), g) for k, g in valid.groupby(group, observed=True)]
    rows = []
    for scope, part in scopes:
        r = permutation_importance(
            model, part[features], part[TARGET], scoring="neg_mean_absolute_error",
            n_repeats=repeats, random_state=seed, n_jobs=-1,
        )  # fmt: skip
        for f, mean, std in zip(features, r.importances_mean, r.importances_std, strict=True):
            rows.append(
                {
                    "scope": scope,
                    "feature": f,
                    "mae_increase": mean,
                    "std": std,
                    "n_rows": len(part),
                }
            )
    out = pd.DataFrame(rows)
    out["rank"] = (
        out.groupby("scope")["mae_increase"].rank(ascending=False, method="first").astype(int)
    )
    return out.sort_values(["scope", "rank"], ignore_index=True)
