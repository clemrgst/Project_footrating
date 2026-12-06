"""T14 (M4): bootstrap over matches, checked by hand and on the SYNTHETIC fixture."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from footrating.baselines import PositionMeanRegressor
from footrating.evaluation.bootstrap import (
    bootstrap_draws,
    confidence_table,
    mae_reduction,
    percentile_ci,
    take_matches,
)
from footrating.evaluation.metrics import evaluate

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"

# Two hand-made matches of two players. Absolute errors: 1, 1 in match A, 3, 3 in match B.
MATCHES = np.array(["A", "A", "B", "B"])
Y_TRUE = np.array([1.0, 2.0, 1.0, 2.0])
Y_PRED = np.array([2.0, 3.0, 4.0, 5.0])


def metrics_on(drawn):
    rows, labels = take_matches(MATCHES, np.array(drawn))
    return evaluate(Y_TRUE[rows], Y_PRED[rows], labels)


def test_take_matches_keeps_whole_matches_and_relabels_each_draw():
    rows, labels = take_matches(MATCHES, np.array(["B", "A", "B"]))
    assert rows.tolist() == [2, 3, 0, 1, 2, 3]
    assert labels.tolist() == [0, 0, 1, 1, 2, 2]


def test_mae_and_rmse_on_hand_made_draws():
    assert metrics_on(["A", "A"])["mae"] == pytest.approx(1.0)
    assert metrics_on(["B", "B"])["mae"] == pytest.approx(3.0)
    assert metrics_on(["A", "B"])["mae"] == pytest.approx(2.0)
    # sqrt((1 + 1 + 9 + 9) / 4)
    assert metrics_on(["A", "B"])["rmse"] == pytest.approx(math.sqrt(5.0))


def test_r2_on_hand_made_draw():
    # y = 1, 2, 1, 2: mean 1.5, SS_tot = 1; SS_res = 1 + 1 + 9 + 9 = 20; 1 - 20 / 1
    assert metrics_on(["A", "B"])["r2"] == pytest.approx(-19.0)


def test_a_match_drawn_twice_counts_as_two_matches_for_spearman():
    # Match C ranked backwards (-1), match D ranked right (+1). Drawing C twice and D once
    # must give (-1 - 1 + 1) / 3; merging both copies of C into one group would not.
    matches = np.array(["C", "C", "C", "D", "D", "D"])
    y_true = np.array([1.0, 2.0, 3.0, 1.0, 2.0, 3.0])
    y_pred = np.array([3.0, 2.0, 1.0, 1.0, 2.0, 3.0])
    rows, labels = take_matches(matches, np.array(["C", "C", "D"]))
    rho = evaluate(y_true[rows], y_pred[rows], labels)["spearman_within_match"]
    assert rho == pytest.approx(-1 / 3)


def test_percentile_ci_on_known_values():
    # numpy linear interpolation: 0.025 * 999 = 24.975 and 0.975 * 999 = 974.025
    low, high = percentile_ci(np.arange(1000), level=0.95)
    assert low == pytest.approx(24.975)
    assert high == pytest.approx(974.025)


def test_one_match_gives_a_zero_width_interval():
    draws = bootstrap_draws(Y_TRUE[:2], {"m": Y_PRED[:2]}, MATCHES[:2], n_boot=20, seed=42)
    assert (draws["mae"] == 1.0).all()
    table = confidence_table(Y_TRUE[:2], {"m": Y_PRED[:2]}, MATCHES[:2], draws).iloc[0]
    assert table["mae_ci_low"] == table["mae"] == table["mae_ci_high"] == pytest.approx(1.0)


def test_mae_reduction_is_paired_on_the_same_draws():
    # Errors of "ref" are twice those of "m" in every match: reduction 0.5 in every draw.
    ref = Y_TRUE + 2 * (Y_PRED - Y_TRUE)
    draws = bootstrap_draws(Y_TRUE, {"m": Y_PRED, "ref": ref}, MATCHES, n_boot=50, seed=42)
    red = mae_reduction(draws, reference="ref")
    assert set(red["model"]) == {"m", "ref"}
    assert np.allclose(red.loc[red["model"] == "m", "mae_reduction"], 0.5)
    assert np.allclose(red.loc[red["model"] == "ref", "mae_reduction"], 0.0)


# --- synthetic fixture: 6 matches of 10 players ---------------------------------------------


def fixture_predictions():
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    first = rows["matchId"].isin(sorted(rows["matchId"].unique())[:4])
    model = PositionMeanRegressor("position").fit(
        rows[first][["position"]], rows[first]["playerankScore"]
    )
    noise = np.random.default_rng(0).normal(0, 0.005, len(rows))
    preds = {
        "position_mean": model.predict(rows[["position"]]),
        "noisy": rows["playerankScore"].to_numpy() + noise,
    }
    return rows["playerankScore"].to_numpy(), preds, rows["matchId"].to_numpy()


def test_draws_have_one_row_per_model_and_draw():
    y, preds, matches = fixture_predictions()
    draws = bootstrap_draws(y, preds, matches, n_boot=30, seed=42)
    assert len(draws) == 60
    assert list(draws.columns) == ["draw", "model", "mae", "rmse", "r2", "spearman_within_match"]


def test_same_seed_same_draws_other_seed_other_draws():
    y, preds, matches = fixture_predictions()
    a = bootstrap_draws(y, preds, matches, n_boot=30, seed=42)
    b = bootstrap_draws(y, preds, matches, n_boot=30, seed=42)
    c = bootstrap_draws(y, preds, matches, n_boot=30, seed=43)
    pd.testing.assert_frame_equal(a, b)
    assert not a["mae"].equals(c["mae"])


def test_point_estimate_is_evaluate_on_the_whole_set():
    y, preds, matches = fixture_predictions()
    draws = bootstrap_draws(y, preds, matches, n_boot=30, seed=42)
    table = confidence_table(y, preds, matches, draws).set_index("model")
    for name, pred in preds.items():
        for metric, value in evaluate(y, pred, matches).items():
            assert table.loc[name, metric] == pytest.approx(value)
            assert table.loc[name, f"{metric}_ci_low"] <= table.loc[name, f"{metric}_ci_high"]


def test_perfect_predictions_give_a_zero_mae_interval():
    y, _, matches = fixture_predictions()
    draws = bootstrap_draws(y, {"perfect": y.copy()}, matches, n_boot=30, seed=42)
    table = confidence_table(y, {"perfect": y.copy()}, matches, draws).iloc[0]
    assert table["mae_ci_low"] == table["mae_ci_high"] == 0.0
