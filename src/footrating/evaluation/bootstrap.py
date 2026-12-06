"""M4: bootstrap confidence intervals over matches (T14).

A draw resamples whole matches with replacement, so all players of a match stay together.
Each drawn match gets its own label, so a match drawn twice counts as two matches in the
within-match Spearman. Every model is scored on the same draws, so differences between
models are paired. Metrics come from `footrating.evaluation.metrics.evaluate`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from footrating.evaluation.metrics import evaluate


def take_matches(match_ids, drawn) -> tuple[np.ndarray, np.ndarray]:
    """Row indices of the drawn matches, in draw order, and one new label per drawn match."""
    match_ids = np.asarray(match_ids)
    rows_of = {m: np.flatnonzero(match_ids == m) for m in np.unique(match_ids)}
    rows = [rows_of[m] for m in drawn]
    labels = [np.full(len(r), i) for i, r in enumerate(rows)]
    return np.concatenate(rows), np.concatenate(labels)


def bootstrap_draws(y_true, preds: dict, match_ids, n_boot: int, seed: int) -> pd.DataFrame:
    """Metrics of every model on `n_boot` draws of the matches (one row per draw and model)."""
    y_true, match_ids = np.asarray(y_true), np.asarray(match_ids)
    matches = np.unique(match_ids)
    rng = np.random.default_rng(seed)
    records = []
    for draw in range(n_boot):
        rows, labels = take_matches(match_ids, rng.choice(matches, size=len(matches)))
        for name, pred in preds.items():
            scores = evaluate(y_true[rows], np.asarray(pred)[rows], labels)
            records.append({"draw": draw, "model": name, **scores})
    return pd.DataFrame(records)


def percentile_ci(values, level: float = 0.95) -> tuple[float, float]:
    """Percentile interval of the bootstrap values."""
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(values, [tail, 100 - tail])
    return float(low), float(high)


def confidence_table(
    y_true, preds: dict, match_ids, draws: pd.DataFrame, level: float = 0.95
) -> pd.DataFrame:
    """One row per model: each metric on the whole set, then its bootstrap interval."""
    records = []
    for name, pred in preds.items():
        row = {"model": name}
        model_draws = draws[draws["model"] == name]
        for metric, value in evaluate(y_true, pred, match_ids).items():
            low, high = percentile_ci(model_draws[metric], level)
            row |= {metric: value, f"{metric}_ci_low": low, f"{metric}_ci_high": high}
        records.append(row)
    return pd.DataFrame(records)


def mae_reduction(draws: pd.DataFrame, reference: str) -> pd.DataFrame:
    """Relative MAE reduction against `reference` in each draw: 1 - MAE_model / MAE_ref."""
    ref = draws.loc[draws["model"] == reference, ["draw", "mae"]].rename(columns={"mae": "ref"})
    out = draws[["draw", "model", "mae"]].merge(ref, on="draw")
    out["mae_reduction"] = 1 - out["mae"] / out["ref"]
    return out[["draw", "model", "mae_reduction"]]
