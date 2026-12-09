"""M4: slide figures drawn from the comparison CSVs in results/ (no data, no test set).

MAE is shown in units of 10⁻³ on the raw PlayeRank scale, as in the report.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

COLOR = "#4c72b0"  # same blue as results/feature_importance.png
LABELS = {
    "ridge": "Ridge",
    "hist_gradient_boosting": "Gradient boosting (HGB)",
    "random_forest": "Random forest",
    "per_position_rf": "Per-position random forest",
    "position_mean": "Position mean",
}
OBJECTIVE_3 = 10.0  # % MAE reduction against Ridge required by objective 3


def _labels(models: pd.Series) -> list[str]:
    return [LABELS.get(m, m) for m in models]


def plot_test_mae(table: pd.DataFrame, path: Path) -> None:
    """Horizontal bars of test MAE (×10⁻³) with 95 % CI, best model on top."""
    t = table.sort_values("test_mae", ascending=False)
    mae, low, high = (t[c] * 1e3 for c in ("test_mae", "test_mae_ci_low", "test_mae_ci_high"))
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.barh(_labels(t["model"]), mae, xerr=[mae - low, high - mae], color=COLOR, capsize=4)
    for y, (m, h) in enumerate(zip(mae, high, strict=True)):
        ax.text(h + 0.15, y, f"{m:.2f}", va="center", fontsize=9)
    ax.set_xlabel("Test MAE (×10⁻³)")
    ax.set_title("Test MAE by model (95 % bootstrap CI)")
    ax.grid(axis="x", color="0.9")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_vs_ridge(vs_ridge: pd.DataFrame, path: Path) -> None:
    """Relative test MAE reduction against Ridge (%) with 95 % CI; position mean left out."""
    t = vs_ridge[vs_ridge["model"] != "position_mean"].sort_values("test_mae_reduction")
    point, low, high = (t[c] * 100 for c in ("test_mae_reduction", "ci_low", "ci_high"))
    fig, ax = plt.subplots(figsize=(7, 3))
    y = range(len(t))
    ax.errorbar(point, y, xerr=[point - low, high - point], fmt="o", color=COLOR, capsize=4)
    ax.set_yticks(list(y), _labels(t["model"]))
    ax.axvline(0, color="0.3", linewidth=1)
    ax.axvline(OBJECTIVE_3, color="0.3", linewidth=1, linestyle="--")
    ax.text(OBJECTIVE_3, len(t) - 0.5, " Objective 3 (+10 %)", fontsize=9, va="center")
    ax.set_ylim(-0.5, len(t))
    ax.set_xlabel("Test MAE reduction vs Ridge (%)")
    ax.set_title("Test MAE reduction vs Ridge (95 % paired bootstrap CI)")
    ax.grid(axis="x", color="0.9")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
