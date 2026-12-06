# 0011 — Comparison table on the test set with bootstrap CIs over matches (T14)

- **Date / author / module:** 2026-12-06 · Paul · M4
- **Status:** proposed (review by Clément, owner of M4)
- **Context:** the specification (Sections 5 and 9) asks for final scores reported once on
  the test set, with bootstrap 95 % confidence intervals over test matches and a breakdown
  by position; objective 3 needs an interval on the MAE reduction of an advanced model
  against Ridge, objective 4 the within-match Spearman of the best model. The test set
  (272 matches, decision 0001) is used once, here (`docs/repartition.md`, T14). T10, T12
  and T13 log `best_params` in `results/experiments.csv`; T9 writes its chosen alpha in
  `results/baseline_results.csv` (decision 0009).
- **Choice:**
  - Models: position-mean baseline, Ridge (T9), gradient boosting (T10, run
    `T10-20261206-195426`), random forest (T12, `T12-20261206-194957`), per-position random
    forest (T13, `T13-20261206-200713`), listed in `configs/experiments/t14_comparison.yaml`.
    Each is rebuilt from its own config and refitted **on the training set only** with its
    frozen hyperparameters, like the final refit of 0005, 0007 and 0009, so the validation
    and test columns describe the same model.
  - Best model (objective 4): the lowest validation MAE, fixed before the test run: Ridge
    (0.00542, `results/baseline_results.csv`; T10 0.00560, T12 0.00576, T13 0.00591,
    `results/experiments.csv`). Reference for objective 3: Ridge.
  - Bootstrap (`src/footrating/evaluation/bootstrap.py`): `n_boot` draws of the test matches
    with replacement (whole matches; a match drawn twice counts as two matches in the
    within-match Spearman), the global seed, the same draws for every model (paired);
    metrics from `footrating.evaluation.metrics.evaluate`; 2.5th and 97.5th percentiles;
    point estimate on the whole test set. Level 0.95 and `n_boot` 500 in the T14 config:
    500 rather than 1,000 for computing time. Timed on synthetic data of the test size
    (272 matches × 25 rows, 5 models), 50 draws took 134 s, so about 22 min for 500 draws
    and 45 min for 1,000 (an estimate; the real run's duration is NOT VERIFIED).
  - One run (`src/footrating/evaluation/comparison.py`, called only by
    `scripts/make_comparison_table.py`, which always writes in `results/`): stops if
    `results/comparison_table.csv` exists (no `--force`, no `--out`), if the git working
    tree is not clean, if a frozen run is missing or belongs to another model, or if a
    model refitted on train does not reproduce its logged validation scores (relative
    tolerance 1e-9); only then predicts the test rows. Writes
    `results/comparison_table.csv` (one row per model, sorted by validation MAE: validation
    metrics, test metrics with their interval, test matches and rows, `n_boot`, level, seed,
    git commit, date), `results/comparison_vs_ridge.csv` (relative MAE reduction against
    Ridge, paired interval, whether it excludes zero), `results/comparison_by_position.csv`
    (test MAE per `role` and model, with row counts) and
    `data/processed/test_predictions.parquet` (not tracked). The main table is written
    last: its presence marks the test set as used.
- **Alternatives rejected:**
  - Refit on train + validation: more recent data, but the model scored on test would be
    one nobody validated.
  - Bootstrap over rows: players of one match are not independent, so the interval would
    be too narrow.
  - Last line per task in `results/experiments.csv`: the pre-T7 T10 line
    (`T10-20261206-160911`) would be easy to pick by mistake.
  - An `--out` option on the script: it would let anyone score the test set in a temporary
    folder without the guard seeing it; the tests call the function directly instead.
  - Intervals for the per-position MAE: the specification asks for intervals over test
    matches for the comparison, not for each subgroup.
  - 1,000 draws: about 45 min estimated; 500 draws keep the percentile interval usable
    for a one-off run at half the time.
- **Consequences:** only this script reads the test rows. Nothing in code stops someone
  from copying it: the guards make an accidental rerun impossible and a deliberate one
  visible; the rest is our discipline. No goalkeeper is rated (decision 0008): the table
  covers DF, MD and FW.
- **Leakage check:** every model is refitted on training rows only, inside its Pipeline,
  with hyperparameters chosen by `GroupKFold` on train; the runs, the best model, the
  reference, `n_boot` and the seed are fixed before the run; the test set chooses nothing.
- **How to verify:** `make check` runs `tests/test_bootstrap.py` (values computed by hand,
  a match drawn twice, percentiles, paired reduction, seed) and
  `tests/test_comparison_table.py` (the whole procedure on the synthetic fixture in a
  temporary folder: tables, refusals, validation check before the test set). The real run,
  once: `uv run python scripts/make_comparison_table.py configs/experiments/t14_comparison.yaml`.
- **Files:** `src/footrating/evaluation/bootstrap.py`, `src/footrating/evaluation/comparison.py`,
  `scripts/make_comparison_table.py`, `configs/experiments/t14_comparison.yaml`,
  `tests/test_bootstrap.py`, `tests/test_comparison_table.py`, `results/comparison_table.csv`,
  `results/comparison_vs_ridge.csv`, `results/comparison_by_position.csv`.
