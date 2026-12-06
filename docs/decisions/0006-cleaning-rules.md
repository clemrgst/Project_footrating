# 0006 — Cleaning rules: duplicates, missing values, low-minute rule (T6)

- **Date / author / module:** 2026-12-06 · Clément · M2
- **Status:** proposed (threshold to confirm with section 3 of `notebooks/eda.ipynb`)
- **Context:** `data/processed/dataset.parquet` (T5) has one row per (`matchId`,
  `playerId`) with a score. `minutes` is missing for a player with events but no line-up
  or substitution entry (decision record 0004). Very short appearances give few events,
  so their score is mostly noise for a model that predicts it from event counts.
- **Choice:** applied in this order by `footrating.cleaning.clean`, rows dropped by each
  rule written to `results/cleaning_report.csv`:
  1. duplicate (`matchId`, `playerId`) key: keep the first row (expected count 0, T4 and
     T5 validate the key);
  2. missing `playerankScore`;
  3. missing `role`;
  4. missing `minutes`;
  5. low-minute rule: `minutes` < `cleaning.min_minutes` = 10 (`configs/default.yaml`).
  Event counts have no missing values (T4 fills them with 0), so nothing is imputed here.
- **Alternatives rejected:**
  - Impute missing `minutes`: the few affected rows have no line-up record, so no
    reliable value exists; imputation would also need a statistic fitted on train.
  - No low-minute rule: keeps rows whose target is dominated by noise; this mainly hurts
    the within-match ranking.
  - Threshold of 20 or 30 minutes: drops more substitutes, whom the model must also rate;
    the final value follows the target-vs-minutes table in the notebook.
- **Consequences:** models read `data/processed/dataset_clean.parquet`
  (`configs/experiments/t10_hgb.yaml`). The same rules apply to train, validation and
  test, so the task is "rate players who played at least 10 minutes".
- **Leakage check:** every rule is a fixed filter on the row itself; no statistic is
  computed from the data. The EDA notebook reads training matches only.
- **How to verify:** `uv run python scripts/clean_dataset.py` prints the missing shares
  and the rows dropped per rule; `make check` runs `tests/test_cleaning.py`; the notebook
  runs top to bottom.
- **Files:** `src/footrating/cleaning.py`, `src/footrating/eda.py`,
  `scripts/clean_dataset.py`, `notebooks/eda.ipynb`, `configs/default.yaml`,
  `results/cleaning_report.csv`.
