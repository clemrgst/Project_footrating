"""M2: EDA tables and figures called by notebooks/eda.ipynb (T6). No model is fitted here.

EDA uses the training matches only, so nothing seen here can influence choices with
validation or test information.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

TARGET = "playerankScore"


def target_by_role(df: pd.DataFrame) -> pd.DataFrame:
    """Count, mean, std and quantiles of the target, overall and per role."""
    overall = df[TARGET].describe().rename("all")
    per_role = df.groupby("role", observed=True)[TARGET].describe().T
    return pd.concat([overall, per_role], axis=1).T


def plot_target_by_role(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7, 4))
    for role, g in df.groupby("role", observed=True):
        ax.hist(g[TARGET], bins=60, histtype="step", label=str(role), density=True)
    ax.set_xlabel(TARGET)
    ax.set_ylabel("density")
    ax.legend(title="role")
    return fig


def target_by_minutes(df: pd.DataFrame, width: int = 10) -> pd.DataFrame:
    """Mean, std and count of the target per bin of recomputed minutes (low-minute rule)."""
    bins = (df["minutes"] // width * width).rename("minutes_bin")
    return df.groupby(bins)[TARGET].agg(["count", "mean", "std"])


def correlations(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Spearman correlation of each feature with the target, overall and per role."""
    out = {"all": df[features].corrwith(df[TARGET], method="spearman")}
    for role, g in df.groupby("role", observed=True):
        out[str(role)] = g[features].corrwith(g[TARGET], method="spearman")
    return pd.DataFrame(out).sort_values("all", ascending=False)
