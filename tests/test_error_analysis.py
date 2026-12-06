"""Error analysis of the baselines (T9, M3), on hand-made values."""

import numpy as np
import pandas as pd

from footrating.evaluation.error_analysis import error_by_group, largest_errors, minutes_band


def frame():
    return pd.DataFrame(
        {
            "position": ["DF", "DF", "FW", "FW"],
            "minutes": [10, 30, 60, 90],
            "y_true": [1.0, 2.0, 3.0, 4.0],
            "pred_position_mean": [2.0, 2.0, 2.0, 2.0],
            "pred_ridge": [1.5, 1.0, 3.0, 5.0],
        }
    )


def test_minutes_band_edges():
    bands = minutes_band([0, 29, 30, 60, 61, 90])
    assert list(bands) == ["<30", "<30", "30-60", "30-60", ">60", ">60"]


def test_minutes_band_missing_minutes():
    """Recomputed minutes may be missing (decision 0004): never counted as ">60"."""
    assert list(minutes_band([np.nan, 45])) == ["missing", "30-60"]


def test_error_by_position():
    out = error_by_group(frame(), "position").set_index("group")
    # DF: |2-1|, |2-2| -> 0.5; ridge errors +0.5, -1 -> MAE 0.75, bias -0.25
    # FW: |2-3|, |2-4| -> 1.5; ridge errors 0, +1 -> MAE 0.5, bias +0.5
    np.testing.assert_allclose(out["n"], [2, 2])
    np.testing.assert_allclose(out["mae_position_mean"], [0.5, 1.5])
    np.testing.assert_allclose(out["mae_ridge"], [0.75, 0.5])
    np.testing.assert_allclose(out["mae_reduction"], [1 - 0.75 / 0.5, 1 - 0.5 / 1.5])
    np.testing.assert_allclose(out["bias_ridge"], [-0.25, 0.5])


def test_error_by_minutes_band_in_band_order():
    f = frame()
    out = error_by_group(f, minutes_band(f["minutes"]))
    # <30: row 1 (ridge err 0.5); 30-60: rows 2, 3 (1, 0); >60: row 4 (1)
    assert list(out["group"]) == ["<30", "30-60", ">60"]
    np.testing.assert_allclose(out["n"], [1, 2, 1])
    np.testing.assert_allclose(out["mae_ridge"], [0.5, 0.5, 1.0])


def test_largest_errors_sorted():
    out = largest_errors(frame(), k=2)
    # absolute ridge errors: 0.5, 1, 0, 1 -> rows 2 and 4 (tie kept in original order)
    assert list(out["minutes"]) == [30, 90]
    np.testing.assert_allclose(out["error_ridge"], [-1.0, 1.0])
    np.testing.assert_allclose(out["abs_error_ridge"], [1.0, 1.0])
