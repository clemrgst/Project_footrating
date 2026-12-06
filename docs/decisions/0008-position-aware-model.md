# 0008 — Position-aware model: one random forest per position (T13)

- **Date / author / module:** 2026-12-06 · Paul · M4
- **Status:** proposed (review by Clément, owner of M4)
- **Context:** the specification asks for a model that takes the player's position into
  account (`docs/repartition.md`, T13). A goalkeeper and a forward are rated on different
  actions, so one set of feature effects for every position may fit them poorly. T10 and
  T12 already give global models; T13 tests whether separate models per position do
  better. The position must not come from PlayeRank: `roleCluster` is published with the
  target in `playerank.json`.
- **Choice:**
  - `PerPositionRegressor` (`src/footrating/models/position_aware.py`): a clone of the
    base pipeline (median imputer + `RandomForestRegressor`) is fitted for each position
    that has at least `min_rows` training rows, plus one global model fitted on every
    training row. A position that is too small, or not seen in training, is predicted by
    the global model. The position column only routes the rows; it is dropped before the
    inner pipeline.
  - Hyperparameters are shared by all positions: one `RandomizedSearchCV` over the
    `estimator__model__*` parameters, `GroupKFold(5)` by `matchId` on the training set
    only, scored by MAE.
  - Budget: 20 candidates, the same as `configs/experiments/t10_hgb.yaml` on main. For the
    real run (`t13_position_real.yaml`) the grid is the reduced grid of T12 (decision 0007:
    36 combinations), so T12 and T13 try the same 20 candidates and differ only by the
    per-position split. The search runs with `n_jobs=-1` (candidates and folds in parallel;
    each forest keeps its `random_state`).
  - The position is read from the Wyscout players file, never from `roleCluster`.
  - Seed: the global seed (`footrating.config.get_seed()`), used by the forests and by
    the random search; no seed in the experiment config.
  - `min_rows` is 50 in `configs/experiments/t13_position.yaml` and 3 in the tests on the
    60-row synthetic fixture.
- **Alternatives rejected:**
  - B — interactions position × features in a Ridge regression: linear effects only,
    while T10 and T12 are tree models; the comparison would mix "per position" with
    "linear versus trees".
  - C — one global model with the position one-hot encoded: already covered by T10 and
    T12, so it would add no new comparison.
  - Hyperparameters tuned per position: multiplies the search space by the number of
    positions for the same budget, and the smallest position group would be tuned on few
    rows.
  - The fixture grid (`n_estimators` up to 400, `max_features` up to 1.0) on the real data:
    one per-position fit (global + 3 positions, one core) cost 3.2 s per tree with
    `max_features` 1.0 and 0.25 s with "sqrt"; the estimated upper bound was about 8.5 h
    sequential, 1 h 30 with `n_jobs=-1`.
- **Consequences:** five forests are fitted per candidate and per fold (four positions +
  the global model), so tuning costs about five times a single forest. Inside a fold, a
  position below `min_rows` falls back to the global model, so the set of per-position
  models can differ from fold to fold; goalkeepers are absent from the rated rows: 0 GK
  in dataset.parquet (T5, counted by Clément on 2026-12-06: MD 17,811, DF 15,997,
  FW 10,325); on the real table the model therefore fits three position models (DF, MD,
  FW), each far above min_rows, and the GK branch is never used. `run` returns `cv_mae`
  and the four validation metrics (`val_*`) only.
- **Leakage check:** the split is the frozen chronological split by match
  (`docs/decisions/0001-chronological-split.md`); test rows are dropped before anything is
  fitted. The imputer and the forests are fitted inside the pipeline, on training rows
  only; the folds are grouped by `matchId`. The position comes from the players file, not
  from `playerank.json`.
- **How to verify:** `make check` runs `tests/test_position_aware.py` on the synthetic
  fixture: config keys and forbidden features; routing and fallback on a hand-made set;
  `clone` and `get_params`; identical predictions for two fits (rtol 1e-12); no `matchId`
  on both sides of a fold; `run` returns only `cv_mae` and `val_*`, and a NaN target on
  the test rows changes nothing.
- **Results (validation, from `results/experiments.csv`):** run `T13-20261206-200713`,
  commit `033fba2`, seed 42, 5 folds, budget 20; three position models (training rows:
  MD 12,231, DF 11,125, FW 7,048), GK branch unused. CV MAE 0.00588; validation MAE
  0.00591, RMSE 0.00995, R² 0.708, within-match Spearman 0.813 (rounded). Best parameters
  identical to T12, at the same grid edges. Duration: NOT VERIFIED. Reproduce:
  `uv run python scripts/run_experiment.py configs/experiments/t13_position_real.yaml`.
  T13 is worse than T12 on validation on all four metrics (MAE 0.00591 vs 0.00576, about
  +2.6 %; R² 0.708 vs 0.722): one forest per position does not help here. Hypothesis, not
  tested: T12 already sees `role` one-hot and can split on it, with all 30,404 training
  rows, while each position forest sees 7,000 to 12,000 rows.
- **Open points:**
  - Features and position column fixed for the real run (`t13_position_real.yaml`:
    `role`, the 67 numeric columns of `t10_hgb.yaml`).
  - The global fallback model does not see the position.
  - The report must state that the model does not rate goalkeepers.
  - The base pipeline duplicates T12's; to be factored out once T10, T12 and T13 are
    merged.
- **Files:** `src/footrating/models/position_aware.py`,
  `configs/experiments/t13_position.yaml`, `tests/test_position_aware.py`.
