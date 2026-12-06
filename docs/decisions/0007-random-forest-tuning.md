# 0007 — Random Forest tuned with GroupKFold by match on the training set (T12)

- **Date / author / module:** 2026-12-06 · Paul · M4
- **Status:** proposed
- **Context:** the specification (Sections 7 and 9) asks for a Random Forest tuned by
  `GroupKFold` cross-validation grouped by match on the training set, then checked on the
  validation set; the test set is used once, in T14 (`docs/repartition.md`). T10 provides
  the shared experiment script and the writing of `results/experiments.csv`. The real
  features (T7) are not merged yet, so T12 is built and tested on the synthetic fixture
  `tests/fixtures/sample_player_match.csv`.
- **Choice:**
  - Pipeline: median `SimpleImputer` on numeric features, `OneHotEncoder(handle_unknown=
    "ignore")` on the position, then `RandomForestRegressor(random_state=seed,
    n_jobs=-1)`. No scaler: tree splits do not depend on the scale of a feature.
  - Tuning: `RandomizedSearchCV` with `GroupKFold(5)` grouped by `matchId`, on the
    training set only, scored by MAE; the best configuration is refitted on the whole
    training set, then scored once on the validation set with
    `footrating.evaluation.metrics.evaluate`.
  - Search space: on the fixture config `t12_rf.yaml`, `n_estimators` [200, 500],
    `max_depth` [None, 10, 20], `min_samples_leaf` [1, 5, 20], `max_features`
    [1.0, 0.5, "sqrt"] (54 combinations). For the real run (`t12_rf_real.yaml`), a reduced
    grid shared with T13: `n_estimators` [100, 200], `max_depth` [None, 10, 20],
    `min_samples_leaf` [1, 5, 20], `max_features` ["sqrt", 0.33] (36 combinations). Budget
    of 20 candidates, the same as `configs/experiments/t10_hgb.yaml` on main.
  - Real-run features: the 67 numeric columns of `t10_hgb.yaml` (T4/T5 counts and the 35
    T7 features) and `role` one-hot encoded; data `data/processed/features.parquet`.
    `t12_rf.yaml` stays the fixture config read by `tests/test_random_forest.py`;
    `scripts/run_experiment.py` calls `random_forest.run_search` (same scores as `run`,
    plus the fitted search for `best_params`).
  - Seed: the global seed from `footrating.config.get_seed()`, used by the forest and by
    the random search; no seed in `configs/experiments/t12_rf.yaml`.
  - Determinism: with `n_jobs=-1` the forest sums the tree predictions in a
    thread-dependent order, so two runs with the same seed can differ by about 1e-18; the
    determinism test compares predictions with `rtol=1e-12` instead of exact equality.
  - Test set: `run` drops the rows with `split == "test"` before anything else. The
    following train and validation filters would already exclude them; the explicit
    filter is kept so the exclusion is visible at review.
- **Alternatives rejected:**
  - A T12 experiment script and its own writing of `results/experiments.csv`: T10
    provides one shared script (`scripts/run_experiment.py`) for every model, so runs of
    T10, T12 and T13 have the same format and the same CV procedure.
  - Changing `.gitignore` in T12 so that `src/footrating/models/` is tracked: the fix
    (`models/` → `/models/`) belongs to T10 and was merged separately (`b5c0c47`), to
    avoid two conflicting edits of the same line.
  - `n_jobs=1` for bit-exact predictions: much slower on the real table, for differences
    far below any reported precision.
  - The 54-combination grid on the real data: single fits timed on the training rows
    (2026-12-06, 8 cores) cost 0.30 s per tree with `max_features` 1.0, 0.09 s with 0.5
    and 0.03 s with "sqrt"; the 20 sampled candidates gave an estimated upper bound of
    about 60 min. The 67 features are strongly redundant (counts, per-90 values, rates),
    so dropping 1.0 and 0.5 is the cheapest cut.
- **Consequences:** T12 adds `build_pipeline`, `tune` and `run` in
  `src/footrating/models/random_forest.py` and the config
  `configs/experiments/t12_rf.yaml`; no number is written to `results/` until the real run.
- **Leakage check:** every transformation is fitted inside the Pipeline, so within each
  fold it only sees that fold's training matches; folds hold whole matches; the test rows
  are dropped before tuning and never reach `fit`, `predict` or `evaluate`. The features
  list excludes `roleCluster`, `minutesPlayed`, `goalScored` and the target.
- **How to verify:** `make check` runs `tests/test_random_forest.py`: config validity
  (`cv` = 5, budget ≤ grid size, no forbidden column, no seed), determinism with the same
  seed, no `matchId` in both parts of a fold (`cv` = 3 on the fixture), and a sentinel
  test where a NaN target on test rows would make `fit` or `evaluate` raise.
- **Results (validation, from `results/experiments.csv`):** run `T12-20261206-194957`,
  commit `033fba2`, seed 42, 5 folds, budget 20. CV MAE 0.00577; validation MAE 0.00576,
  RMSE 0.00971, R² 0.722, within-match Spearman 0.816 (rounded). Best parameters:
  `max_depth` None, `max_features` 0.33, `min_samples_leaf` 5, `n_estimators` 200.
  `max_features` and `n_estimators` are at the upper edge of the reduced grid and
  `max_depth` at "no limit": the optimum may lie outside the grid. Duration: NOT VERIFIED.
  Reproduce: `uv run python scripts/run_experiment.py configs/experiments/t12_rf_real.yaml`.
  On the same validation set, the Ridge baseline (T9, decision 0009) has a lower MAE
  (0.00542); no CI yet, the comparison with CIs is T14's.
- **Open points:**
  - Grid edge: a wider grid (`max_features` 0.5, 300–500 trees) could improve the forest;
    to be tried only if time allows, chosen on CV, never on test.
- **Files:** `src/footrating/models/random_forest.py`, `configs/experiments/t12_rf.yaml`,
  `tests/test_random_forest.py`.
