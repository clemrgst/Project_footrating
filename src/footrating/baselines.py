"""M3: position-mean baseline (specification, Section 8).

Predicts the mean target of the player's position, computed on the training set only.
It is the floor every model must beat.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin


class PositionMeanRegressor(RegressorMixin, BaseEstimator):
    """Predict the training mean of y for each position.

    X must be a DataFrame with a `position` column. A position not seen in training gets
    the overall training mean.
    """

    def __init__(self, position_col: str = "position"):
        self.position_col = position_col

    def fit(self, X: pd.DataFrame, y):
        y = pd.Series(np.asarray(y), index=X.index)
        self.means_ = y.groupby(X[self.position_col]).mean().to_dict()
        self.global_mean_ = float(y.mean())
        return self

    def predict(self, X: pd.DataFrame):
        return X[self.position_col].map(self.means_).fillna(self.global_mean_).to_numpy()
