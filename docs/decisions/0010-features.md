# 0010 — Row-wise features: success rates, final-third share, per-90 values (T7)

- **Date / author / module:** 2026-12-06 · Paul · M2
- **Status:** proposed (review by Clément, owner of M2)
- **Context:** the specification (Section 6 "Dataset Description", paragraph "Features";
  T7 row of Section 10) asks for success rates, per-90-minute values and simple spatial
  shares, on top of the raw event counts of T4
  (`docs/decisions/0003-player-match-table.md`) and the minutes and goals recomputed in T5
  (`docs/decisions/0004-minutes-goals-and-target-join.md`). The T4 table stores numerators
  and denominators only, and one spatial count: `events_final_third`. Features must not use
  another row, the target or the quarantined columns, and every fitted transformation must
  stay inside the models' Pipelines (fitted on the training rows only).
- **Choice:**
  - `footrating.features.add_features` adds 35 columns, each computed from its own row:
    - 7 success rates `<part>_rate = <part> / <total>`, one per (successful, total) pair
      of `footrating.data.player_match.PAIRS` (passes, crosses, shots, duels, air duels,
      defending duels, dribbles);
    - 1 spatial share `final_third_share = events_final_third / events`;
    - 27 per-90 values `<count>_p90 = <count> × 90 / minutes`, for every T4 count and
      `goals`, except `saves` and `gk_exits` (no goalkeeper is rated, decision 0004) and
      `yellow_cards`, `red_cards` (at most one or two per match; a red card also cuts the
      minutes).
  - `minutes` is the value recomputed in T5, never `minutesPlayed`.
  - A zero or missing denominator gives NaN, never inf and never a division error. The
    models' Pipelines handle NaN: median `SimpleImputer` fitted on the training rows (T9,
    T12, T13), native handling in `HistGradientBoostingRegressor` (T10).
  - The raw counts, `minutes` and `goals` stay in the features; `role` (MD, DF, FW) stays
    the only categorical column.
  - `scripts/build_features.py` reads `data/processed/dataset_clean.parquet` (T6) and
    writes `data/processed/features.parquet` and `results/features_report.csv` (missing
    share, median and max per feature). `configs/experiments/t10_hgb.yaml` reads
    `features.parquet` and lists the 35 features.
- **Alternatives rejected:**
  - A `FunctionTransformer` at the head of each Pipeline: the features estimate nothing
    from the data, so it brings no protection against leakage, and it would mean changing
    the four pipeline builders (`baselines.py`, `models/tuning.py`,
    `models/random_forest.py`, `models/position_aware.py`) and keeping the position column
    for the routing of T13.
  - 0 instead of NaN for an undefined rate: a player with no shot would look like a player
    who missed every shot. NaN keeps "undefined" distinct; the raw count (`shots = 0`)
    still tells the model there was no attempt.
- **Consequences:**
  - From `results/features_report.csv`: `dribbles_won_rate`, `shots_accurate_rate` and
    `crosses_accurate_rate` are NaN on 47.7 %, 47.5 % and 47.3 % of the clean rows,
    `air_duels_won_rate` on 16.7 % and `defending_duels_won_rate` on 5.2 %; no per-90
    value and no `final_third_share` is missing.
  - The T10 line of `results/experiments.csv` (run `T10-20261206-160911`, commit
    `d6671c0`) was obtained before T7, without these features: T10 must be run again.
  - `configs/experiments/t9_ridge.yaml`, `t12_rf.yaml` and `t13_position.yaml` still use
    the fixture columns; they are not changed here because their tests run them on the
    synthetic fixture.
- **Reproducibility:** on 2026-12-06, Paul rebuilt the tables from the raw files on a
  second machine (`scripts/build_player_match.py`, `scripts/build_dataset.py`,
  `scripts/clean_dataset.py`); `results/join_report.csv` and `results/cleaning_report.csv`
  came out identical to the committed versions (`git diff --stat results/` empty).
- **Leakage check:** every feature uses columns of its own row only (one player in one
  match); no statistic is computed from other rows, other matches or the split. Neither
  the target nor `roleCluster`, `minutesPlayed` or `goalScored` is read
  (`tests/test_features.py` runs `add_features` without the target column). The only
  fitted step tied to these features, the imputer, is fitted inside the Pipeline on each
  fold's training matches.
- **How to verify:** `make check` runs `tests/test_features.py` on the hand-written
  fixture `tests/fixtures/sample_dataset.csv` (values computed by hand, NaN for a zero or
  missing denominator and for 0 or missing minutes, no inf, rates in [0, 1], each row
  independent of the others, input unchanged, no forbidden column, `t10_hgb.yaml`
  consistent); `uv run python scripts/build_features.py` rewrites
  `results/features_report.csv`.
- **Open points:**
  - Rates NaN on about 47 % of the rows for crosses, shots and dribbles: the median
    imputer of T9, T12 and T13 makes "no attempt" look like a typical rate.
    `SimpleImputer(add_indicator=True)` to be tested in the real runs, on validation.
  - Per-90 values are noisy for substitutes near the 10-minute threshold
    (`configs/default.yaml`): in `results/features_report.csv`, the max of `passes_p90` is
    328.2 for a median of 38, of `events_p90` 354.7 for 73, of `shots_p90` 36 for 1.
  - T10 to run again with the new features (`scripts/run_experiment.py
    configs/experiments/t10_hgb.yaml`).
  - T9, T12 and T13 configs to update at their real runs: position column `role` instead
    of `position`, real feature names (`passes_accurate`, not `accurate_passes`, and the 35
    features), `features.parquet` as data, and `cv` (T9, T12, T13) versus `cv_folds`
    (T10, read by `scripts/run_experiment.py`).
- **Files:** `src/footrating/features.py`, `scripts/build_features.py`,
  `configs/experiments/t10_hgb.yaml`, `tests/test_features.py`,
  `tests/fixtures/sample_dataset.csv`, `tests/fixtures/README.md`,
  `results/features_report.csv`.
