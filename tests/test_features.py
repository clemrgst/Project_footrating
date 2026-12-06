"""T7 (M2): features computed from one row only, on the hand-written T5-shaped fixture.

Expected values are computed by hand from tests/fixtures/sample_dataset.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from footrating.config import load_config
from footrating.features import FEATURES, PER90, RATES, SHARE, add_features, feature_report

FIXTURE = Path(__file__).parent / "fixtures" / "sample_dataset.csv"
FORBIDDEN = {"roleCluster", "minutesPlayed", "goalScored", "playerankScore"}


@pytest.fixture
def rows() -> pd.DataFrame:
    return pd.read_csv(FIXTURE)


@pytest.fixture
def feats(rows) -> pd.DataFrame:
    return add_features(rows).set_index("playerId")


def test_feature_list():
    assert len(RATES) == 7
    assert list(SHARE) == ["final_third_share"]
    assert len(PER90) == 27
    assert not {"saves", "gk_exits", "yellow_cards", "red_cards"} & set(PER90)
    assert "goals" in PER90
    assert len(FEATURES) == len(set(FEATURES)) == 35


def test_no_forbidden_column():
    sources = {col for pair in [*RATES.values(), *SHARE.values()] for col in pair}
    assert not FORBIDDEN & (set(FEATURES) | sources | set(PER90))


def test_target_not_read(rows):
    out = add_features(rows.drop(columns="playerankScore"))
    assert set(FEATURES) <= set(out.columns)


@pytest.mark.parametrize(
    ("player", "feature", "expected"),
    [
        (1, "passes_accurate_rate", 30 / 40),
        (1, "crosses_accurate_rate", 1 / 4),
        (1, "shots_accurate_rate", 1 / 2),
        (1, "duels_won_rate", 6 / 10),
        (1, "air_duels_won_rate", 1 / 2),
        (1, "defending_duels_won_rate", 2 / 4),
        (1, "dribbles_won_rate", 2 / 3),
        (1, "final_third_share", 15 / 60),
        (1, "passes_p90", 40.0),
        (1, "goals_p90", 1.0),
        (2, "passes_p90", 20.0),
        (2, "goals_p90", 4.0),
        (2, "shots_accurate_rate", 1.0),
        (3, "passes_accurate_rate", 1.0),
        (4, "final_third_share", 1 / 5),
        (5, "events_p90", 0.0),
        (6, "events_p90", 180.0),
        (6, "shots_p90", 9.0),
        (6, "passes_accurate_rate", 10 / 12),
    ],
)
def test_hand_computed_values(feats, player, feature, expected):
    assert feats.loc[player, feature] == pytest.approx(expected)


@pytest.mark.parametrize(
    ("player", "feature"),
    [
        (2, "crosses_accurate_rate"),  # 0 crosses
        (4, "passes_accurate_rate"),  # 0 passes
        (5, "final_third_share"),  # 0 events
        (5, "dribbles_won_rate"),  # 0 dribbles
    ],
)
def test_zero_denominator_gives_nan(feats, player, feature):
    assert np.isnan(feats.loc[player, feature])


@pytest.mark.parametrize("player", [3, 4])  # minutes 0, minutes missing
def test_no_minutes_gives_nan_per90(feats, player):
    per90 = [f"{c}_p90" for c in PER90]
    assert feats.loc[player, per90].isna().all()


def test_no_inf_and_rates_in_unit_interval(feats):
    values = feats[FEATURES].to_numpy(dtype=float)
    assert not np.isinf(values).any()
    shares = feats[[*RATES, *SHARE]]
    assert ((shares >= 0) & (shares <= 1) | shares.isna()).all().all()


def test_each_row_uses_only_itself(rows):
    full = add_features(rows)
    part = rows.sample(frac=1, random_state=0).iloc[:3]
    pd.testing.assert_frame_equal(add_features(part), full.loc[part.index])


def test_input_not_modified(rows):
    before = rows.copy()
    add_features(rows)
    pd.testing.assert_frame_equal(rows, before)


def test_feature_report(rows):
    report = feature_report(add_features(rows))
    assert list(report.columns) == ["missing_share", "median", "max"]
    assert list(report.index) == FEATURES
    # passes_p90 over players 1-6: 40, 20, NaN (0 min), NaN (missing), 0, 108
    assert report.loc["passes_p90", "missing_share"] == pytest.approx(2 / 6)
    assert report.loc["passes_p90", "median"] == pytest.approx(30.0)
    assert report.loc["passes_p90", "max"] == pytest.approx(108.0)


def test_t10_config_uses_the_features(rows):
    cfg = load_config("configs/experiments/t10_hgb.yaml")
    assert cfg["data"] == "data/processed/features.parquet"
    assert set(FEATURES) <= set(cfg["numeric"])
    assert not FORBIDDEN & set(cfg["numeric"] + cfg["categorical"])
    assert set(cfg["numeric"] + cfg["categorical"]) <= set(add_features(rows).columns)
