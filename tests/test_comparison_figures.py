"""Slide figures: each plotting function writes a non-empty PNG from a small table."""

import pandas as pd

from footrating.evaluation.figures import plot_test_mae, plot_vs_ridge


def test_plot_test_mae_writes_png(tmp_path):
    table = pd.DataFrame(
        {
            "model": ["ridge", "random_forest"],
            "test_mae": [0.0054, 0.0058],
            "test_mae_ci_low": [0.0052, 0.0056],
            "test_mae_ci_high": [0.0056, 0.0060],
        }
    )
    path = tmp_path / "mae.png"
    plot_test_mae(table, path)
    assert path.exists() and path.stat().st_size > 0


def test_plot_vs_ridge_writes_png(tmp_path):
    vs_ridge = pd.DataFrame(
        {
            "model": ["position_mean", "random_forest", "unknown_model"],
            "test_mae_reduction": [-1.3, -0.07, 0.02],
            "ci_low": [-1.4, -0.09, -0.01],
            "ci_high": [-1.2, -0.05, 0.05],
        }
    )
    path = tmp_path / "vs_ridge.png"
    plot_vs_ridge(vs_ridge, path)
    assert path.exists() and path.stat().st_size > 0
