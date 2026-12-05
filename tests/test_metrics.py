"""Metric functions (T8, M3), checked against values computed by hand."""

import math

import pytest

from footrating.evaluation.metrics import evaluate, mae, r2, rmse, within_match_spearman

# errors: 0, 1, -1, 2
Y_TRUE = [1.0, 2.0, 3.0, 4.0]
Y_PRED = [1.0, 3.0, 2.0, 6.0]


def test_mae():
    # (0 + 1 + 1 + 2) / 4
    assert mae(Y_TRUE, Y_PRED) == pytest.approx(1.0)


def test_rmse():
    # sqrt((0 + 1 + 1 + 4) / 4)
    assert rmse(Y_TRUE, Y_PRED) == pytest.approx(math.sqrt(1.5))


def test_r2():
    # mean 2.5: SS_tot = 2.25 + 0.25 + 0.25 + 2.25 = 5; SS_res = 6; 1 - 6 / 5
    assert r2(Y_TRUE, Y_PRED) == pytest.approx(-0.2)


def test_spearman_is_averaged_over_matches():
    # match 1 ranked right (+1), match 2 ranked backwards (-1): mean 0
    y_true = [1, 2, 3, 1, 2, 3]
    y_pred = [10, 20, 30, 3, 2, 1]
    matches = [1, 1, 1, 2, 2, 2]
    assert within_match_spearman(y_true, y_pred, matches) == pytest.approx(0.0)


def test_spearman_one_swap():
    # ranks d = 0, 1, 1, 0: 1 - 6 * 2 / (4 * (16 - 1)) = 0.8
    assert within_match_spearman([1, 2, 3, 4], [1, 3, 2, 4], [7] * 4) == pytest.approx(0.8)


def test_spearman_skips_undefined_matches():
    # match 2 has one player, match 3 has constant predictions: only match 1 counts
    y_true = [1, 2, 3, 5, 1, 2]
    y_pred = [1, 2, 3, 9, 4, 4]
    matches = [1, 1, 1, 2, 3, 3]
    assert within_match_spearman(y_true, y_pred, matches) == pytest.approx(1.0)
    assert math.isnan(within_match_spearman([1, 2], [4, 4], [1, 1]))


def test_evaluate_returns_the_four_metrics():
    scores = evaluate(Y_TRUE, Y_PRED, [1, 1, 1, 1])
    assert list(scores) == ["mae", "rmse", "r2", "spearman_within_match"]
    assert scores["mae"] == pytest.approx(1.0)
    assert scores["spearman_within_match"] == pytest.approx(0.8)
