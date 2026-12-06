# 0009 — Ridge baseline: alpha tuned by GroupKFold on the training set (T9)

- **Date / author / module:** 2026-12-06 · Paul · M3
- **Status:** proposed (review by Clément)
- **Context:** the specification (Section 8) asks for a Ridge baseline on standardised
  features and one-hot position, with "the regularisation strength `alpha` chosen on the
  validation set only", and for an error analysis (`docs/repartition.md`, T9). T10, T12
  and T13 tune their hyperparameters by `GroupKFold` grouped by match on the training set,
  then score once on validation (`docs/decisions/0007-random-forest-tuning.md`,
  `docs/decisions/0008-position-aware-model.md`). The real features (T7) are not merged
  yet, so T9 is built and tested on the synthetic fixture
  `tests/fixtures/sample_player_match.csv`.
- **Choice:**
  - Pipeline: a `ColumnTransformer` with a median `SimpleImputer` then a `StandardScaler`
    on the numeric features, `OneHotEncoder(handle_unknown="ignore")` on the position,
    then `Ridge(random_state=seed)`. Every step is fitted inside the Pipeline.
  - Tuning: `GridSearchCV` over `alpha` in `numpy.logspace(-3, 3, 13)` (1e-3 to 1e3),
    `GroupKFold(5)` grouped by `matchId`, on the training set only, scored by MAE. The
    best alpha is refitted on the whole training set, then scored once on validation with
    `footrating.evaluation.metrics.evaluate`. T9, T10, T12 and T13 are therefore tuned the
    same way, and the validation set stays a clean check that no choice was made on.
  - Seed: the global seed (`footrating.config.get_seed()`); Ridge with the default solver
    is deterministic, so the seed only matters if the solver changes. No seed in
    `configs/experiments/t9_ridge.yaml`.
  - Error analysis, on validation only, comparing Ridge with the position-mean baseline
    (`docs/decisions/0002-metrics-and-position-baseline.md`): MAE per position with the
    mean signed error of Ridge (prediction minus true value), MAE per minutes band
    (< 30, 30–60 with both ends included, > 60, and "missing" when the recomputed minutes
    are unknown), and the 10 largest absolute errors of Ridge.
  - Outputs of `scripts/run_baselines.py`: `results/baseline_results.csv` (one row per
    baseline: `cv_mae` for Ridge, chosen alpha, the four `val_*` metrics, relative MAE
    reduction against the position-mean baseline, seed), `results/error_by_position.csv`,
    `results/error_by_minutes.csv`, `results/largest_errors.csv`. No line in
    `results/experiments.csv`: that shared writer belongs to T10.
- **Alternatives rejected:**
  - Alpha chosen on the validation set (initial text of the specification, Section 8):
    the validation MAE of Ridge would be optimistic, since the same rows would choose
    alpha and score the model, while T10, T12 and T13 are only scored on validation; the
    baselines and the advanced models would not be compared on the same footing.
- **Consequences:** `src/footrating/baselines.py` gains `build_ridge_pipeline`,
  `alpha_grid`, `tune_ridge` and `run_baselines`;
  `src/footrating/evaluation/error_analysis.py` holds the error analysis;
  `scripts/run_baselines.py` writes the four CSV files. The specification (Section 8 and
  the T9 row of Section 10) and the T9 row of `docs/repartition.md` are updated. No number
  is written to `results/` until the real run.
- **Leakage check:** test rows are dropped before anything is fitted and never reach
  `fit`, `predict` or `evaluate`; the imputer, scaler and encoder are fitted inside the
  Pipeline, so within each fold they only see that fold's training matches; folds hold
  whole matches; the validation set is not used to choose alpha. The features exclude
  `roleCluster`, `minutesPlayed`, `goalScored` and the target. The minutes bands use the
  minutes recomputed in T5, not `minutesPlayed`.
- **How to verify:** `make check` runs `tests/test_ridge_baseline.py` (config validity, no
  `matchId` in both parts of a fold, chosen alpha in the grid, identical predictions for
  two fits, a NaN target on test rows changes nothing, the script writes the four tables
  in `--out` and leaves `results/` unchanged) and `tests/test_error_analysis.py` (values
  computed by hand, band edges at 29, 30, 60 and 61 minutes, missing minutes).
- **Results (validation, from `results/baseline_results.csv`):** config
  `configs/experiments/t9_ridge_real.yaml` (the 67 numeric columns of `t10_hgb.yaml`,
  `role`, 5 folds, 13 alphas). Chosen alpha 31.6 (10^1.5, inside the grid). Ridge: CV MAE
  0.00543; validation MAE 0.00542, RMSE 0.00911, R² 0.756, within-match Spearman 0.834.
  Position mean: validation MAE 0.01255. MAE reduction 56.8 %: the Section 5 criterion
  (≥ 30 %) is met. Reproduce: `uv run python scripts/run_baselines.py --data
  data/processed/features.parquet --config configs/experiments/t9_ridge_real.yaml`.
- **Provenance:** the four files were written at 19:39 on 2026-12-06, before commit
  `033fba2` (19:46). That commit changes no file read by T9 (`git diff ab24068 033fba2`
  on `baselines.py`, `evaluation/`, `run_baselines.py`, `split.py`, `config.py`,
  `default.yaml`, `split_matches.csv` is empty; `t9_ridge_real.yaml` was unchanged), and a
  rerun at `033fba2` into a temporary folder gave byte-identical files (`cmp`).
- On validation, Ridge has a lower MAE than the Random Forest (T12, 0.00576) and the
  per-position model (T13, 0.00591). The T10 line of `results/experiments.csv` was run
  before T7 and is not comparable (decision 0010).
- **Open points:**
  - Real-run config fixed in `t9_ridge_real.yaml` (`role`, 67 numeric columns,
    `features.parquet`, recomputed `minutes`); `t9_ridge.yaml` stays the fixture config.
- **Files:** `src/footrating/baselines.py`, `src/footrating/evaluation/error_analysis.py`,
  `configs/experiments/t9_ridge.yaml`, `scripts/run_baselines.py`,
  `tests/test_ridge_baseline.py`, `tests/test_error_analysis.py`.
