# 0002 — Metric definitions and position-mean baseline

- **Date / author / module:** 2026-12-05 · Clément · M3
- **Status:** proposed
- **Context:** the specification (Sections 8 and 9) fixes four metrics (MAE primary, RMSE,
  R², within-match Spearman) and a position-mean baseline, but not two edge cases: a match
  where Spearman is undefined, and a position seen in validation or test but not in train.
- **Choice:** within-match Spearman is the plain mean, over matches, of the Spearman
  correlation between true and predicted scores; a match is skipped when the correlation
  is undefined (fewer than two players, or all true or all predicted values equal). The
  baseline predicts the training mean of each position, and the overall training mean for
  an unseen position. MAE, RMSE and R² use scikit-learn.
- **Alternatives rejected:**
  - Count an undefined match as 0: it would penalise a model for ties it cannot avoid
    (for example the baseline, when every player of a match has the same position).
  - Weight matches by number of players: every match should count the same in "does the
    model rank the players of a match correctly?".
  - Raise an error on an unseen position: the four positions should all be in train, so
    the fallback only guards against a rare case without stopping a run.
- **Consequences:** every model reports the same four numbers through
  `footrating.evaluation.metrics.evaluate`; the baseline is a scikit-learn estimator, so T9
  and T14 can treat it like any other model.
- **Leakage check:** the baseline means are fitted on the training set only
  (`tests/test_baselines.py` checks it on the synthetic fixture); the metrics only compare
  predictions with true values and fit nothing.
- **How to verify:** `make check` runs `tests/test_metrics.py` (values computed by hand in
  the comments) and `tests/test_baselines.py`.
- **Files:** `src/footrating/evaluation/metrics.py`, `src/footrating/baselines.py`,
  `tests/test_metrics.py`, `tests/test_baselines.py`.
