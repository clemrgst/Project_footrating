"""T6: cleaning rules and EDA helpers on a SYNTHETIC table."""

import numpy as np
import pandas as pd

from footrating.cleaning import clean, missing_share
from footrating.eda import correlations, target_by_minutes, target_by_role

DF = pd.DataFrame(
    {
        "matchId": [1, 1, 1, 1, 1, 2],
        "playerId": [1, 1, 2, 3, 4, 5],
        "role": ["FW", "FW", "GK", None, "DF", "MD"],
        "minutes": [90.0, 90.0, 5.0, 90.0, np.nan, 45.0],
        "passes": [10, 10, 2, 5, 3, 30],
        "playerankScore": [0.02, 0.02, 0.0, 0.01, 0.01, np.nan],
    }
)


def test_clean_applies_each_rule_once_and_reports_it():
    out, report = clean(DF, min_minutes=10)
    assert out["playerId"].tolist() == [1]
    assert report == {
        "rows_in": 6, "dropped_duplicate_key": 1, "dropped_missing_target": 1,
        "dropped_missing_role": 1, "dropped_missing_minutes": 1, "dropped_low_minutes": 1,
        "rows_out": 1,
    }  # fmt: skip


def test_missing_share_lists_only_columns_with_missing_values():
    assert missing_share(DF).to_dict() == {
        "role": 1 / 6, "minutes": 1 / 6, "playerankScore": 1 / 6,
    }  # fmt: skip


def test_eda_helpers():
    df = pd.DataFrame(
        {
            "role": ["FW", "FW", "GK", "GK"],
            "minutes": [5.0, 95.0, 90.0, 12.0],
            "passes": [1, 2, 3, 4],
            "playerankScore": [0.0, 0.1, 0.2, 0.3],
        }
    )
    assert target_by_role(df).loc["all", "count"] == 4
    assert target_by_minutes(df)["count"].to_dict() == {0.0: 1, 10.0: 1, 90.0: 2}
    assert correlations(df, ["passes"]).loc["passes", "all"] == 1.0
