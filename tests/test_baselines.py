"""Position-mean baseline (T8, M3)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from footrating.baselines import PositionMeanRegressor
from footrating.config import load_config
from footrating.evaluation.metrics import evaluate
from footrating.split import split_matches

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"


def test_predicts_training_mean_per_position():
    X = pd.DataFrame({"position": ["GK", "GK", "DEF"]})
    model = PositionMeanRegressor().fit(X, [1.0, 3.0, 5.0])
    # GK: (1 + 3) / 2 = 2; DEF: 5; unseen FWD: overall mean (1 + 3 + 5) / 3 = 3
    pred = model.predict(pd.DataFrame({"position": ["DEF", "GK", "FWD"]}))
    np.testing.assert_allclose(pred, [5.0, 2.0, 3.0])


def test_fit_on_train_only_and_evaluate_on_validation():
    """End-to-end on the SYNTHETIC fixture: means come from train matches only."""
    rows = pd.read_csv(FIXTURE, parse_dates=["dateutc"])
    split = split_matches(rows[["matchId", "dateutc"]].drop_duplicates(), load_config()["split"])
    rows = rows.merge(split[["matchId", "split"]], on="matchId")
    train, valid = rows[rows["split"] == "train"], rows[rows["split"] == "validation"]

    model = PositionMeanRegressor().fit(train, train["playerankScore"])
    expected = train.groupby("position")["playerankScore"].mean()
    assert model.means_ == pytest.approx(expected.to_dict())

    scores = evaluate(valid["playerankScore"], model.predict(valid), valid["matchId"])
    assert all(np.isfinite(v) for v in scores.values())
