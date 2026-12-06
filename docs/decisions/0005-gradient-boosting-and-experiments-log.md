# 0005 — Gradient boosting with GroupKFold, and the experiments log format (T10)

- **Date / author / module:** 2026-12-06 · Clément · M4
- **Status:** accepted (two runs on the real data, 2026-12-06)
- **Context:** the specification (Sections 7 and 9) asks for gradient boosting tuned with
  `GroupKFold` by match on the training set, then checked on validation; T12 and T13 must
  log their runs the same way so T14 can compare them.
- **Choice:**
  - Model: scikit-learn `HistGradientBoostingRegressor` in a `Pipeline` (one-hot `role`
    fitted inside it; numeric columns as they are, missing `minutes` handled natively).
  - Tuning: `RandomizedSearchCV`, MAE scoring, `GroupKFold(5)` grouped by `matchId` on the
    training rows only; the search budget (`search_budget` = number of candidates) and the
    grid are written in `configs/experiments/t10_hgb.yaml`; the best model is refitted on
    all training rows and scored once on validation. The global seed comes from
    `configs/default.yaml`.
  - Log: one line per run appended to `results/experiments.csv` with the columns of
    `footrating.experiments.COLUMNS`: `run_id`, `task`, `model`, `config`, `seed`,
    `search_budget`, `cv_folds`, `cv_mae`, `val_mae`, `val_rmse`, `val_r2`,
    `val_spearman_within_match`, `best_params`, `git_commit`, `date`. T12 and T13 reuse
    `scripts/run_experiment.py` with their own config.
- **Alternatives rejected:**
  - LightGBM or XGBoost (named in the specification): same histogram-based algorithm as
    `HistGradientBoostingRegressor`, but a new dependency to lock and install on both
    machines. Can be added later through the `MODELS` dictionary if time allows.
  - Exhaustive grid search: 324 combinations × 5 folds is too slow for the time left; a
    fixed random budget is reproducible with the seed.
  - Plain `KFold`: players of one match would be in both the fitting and the scoring part
    of a fold, which overstates the CV score.
- **Consequences:** until T7 is merged, the features are the T4 counts plus `minutes` and
  `goals` (T5); the T7 per-90 features are added to the config when they exist.
  `.gitignore` now ignores `/models/` (the root folder for trained models) instead of every
  `models/` folder, so `src/footrating/models/` is tracked.
- **Leakage check:** `run()` refuses data that contains test rows, and `tune()` refuses
  anything but training rows (`tests/test_tuning.py`); the encoder is fitted inside the
  Pipeline on each CV fold.
- **How to verify:** `make check` runs `tests/test_tuning.py`;
  `uv run python scripts/run_experiment.py configs/experiments/t10_hgb.yaml` appends one
  line to `results/experiments.csv` and prints it.
- **Results (validation, `results/experiments.csv`):** without the T7 features, MAE
  0.00577, R² 0.728, within-match Spearman 0.817; with them, MAE 0.00560, R² 0.734,
  Spearman 0.824. In both runs the best parameters are at the edge of the grid
  (`max_iter` 800, `max_leaf_nodes` 63). The comparison with the Ridge baseline (T9) and
  the test-set scores come from T14.
- **Files:** `src/footrating/models/tuning.py`, `src/footrating/experiments.py`,
  `scripts/run_experiment.py`, `configs/experiments/t10_hgb.yaml`, `tests/test_tuning.py`,
  `.gitignore`, `results/experiments.csv`.
