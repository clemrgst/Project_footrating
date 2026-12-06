"""T11: permutation importance table on the SYNTHETIC fixture."""

from pathlib import Path

import numpy as np
import pandas as pd

from footrating.evaluation.importance import importance_table
from footrating.models.tuning import make_pipeline

FIXTURE = Path(__file__).parent / "fixtures" / "sample_player_match.csv"


def test_importance_finds_the_only_informative_feature():
    rng = np.random.default_rng(0)
    df = pd.read_csv(FIXTURE)
    df["noise"] = rng.normal(size=len(df))
    df["playerankScore"] = df["passes"] / 100  # the target depends on passes only
    features = ["passes", "noise", "position"]
    model = make_pipeline("hist_gradient_boosting", ["passes", "noise"], ["position"], seed=0)
    model.set_params(model__min_samples_leaf=2).fit(df[features], df["playerankScore"])

    table = importance_table(model, df, features, "position", seed=0, repeats=3)
    assert set(table["scope"]) == {"all", *df["position"].unique()}
    top = table[(table["scope"] == "all") & (table["rank"] == 1)]["feature"].item()
    assert top == "passes"
    assert set(table.columns) == {"scope", "feature", "mae_increase", "std", "n_rows", "rank"}
