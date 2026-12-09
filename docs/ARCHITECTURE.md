# Architecture

What the project does, where each piece lives, and how data flows from raw events to a
predicted rating. Read this before changing a part of the code; update it in the same pull
request when the structure changes. Choices are justified in `docs/decisions/`.

Status: planned layout. Parts marked *(planned)* do not exist yet.

## Data flow

```
 Wyscout events (JSON)        matches, players (JSON)        playerank.json
 data/raw/                     data/raw/                       data/raw/
        │                            │                              │
        └──────────────┬─────────────┘                              │
                       ▼                                            │
 M1  aggregate events per (matchId, playerId);                      │
     recompute minutes and goals                                    │
                       │                                            │
                       ▼                                            ▼
     data/processed/player_match.parquet  ◄── join target ── playerankScore
                       │                     (minutesPlayed, goalScored go to
                       │                      data/processed/playerank_side_info.parquet,
                       │                      never joined by default)
                       ▼
 M2  cleaning, low-minute rule (dataset_clean.parquet); rates, final-third share,
     per-90 features (data/processed/features.parquet)
                       │
                       ▼
 M3  chronological split by match 70 / 15 / 15  (test matchIds frozen)
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
        train      validation      test (used once, at the end)
          │            │
          ▼            ▼
 M3/M4  sklearn Pipeline (imputer, scaler, encoder fitted on train only) + model
                       │
                       ▼
     predicted rating  →  metrics (MAE, RMSE, R², within-match Spearman)  →  results/
```

- `player_match.parquet` is built in two steps of M1: T4 writes the keys, context and raw
  event counts (`docs/decisions/0003-player-match-table.md`); T5 adds minutes and goals
  recomputed from the raw files and the target, and writes `data/processed/dataset.parquet`
  (`docs/decisions/0004-minutes-goals-and-target-join.md`).
- M2 features (T7): `features.py` adds 35 columns computed from each row only (success
  rates, final-third share, per-90 values from the recomputed `minutes`); a zero or
  missing denominator gives NaN, imputed inside the models' Pipelines on train
  (`docs/decisions/0010-features.md`).
- M4 position-aware model (T13): one pipeline per position, with a global fallback for a
  small or unseen position; position from the players file, never `roleCluster`
  (`docs/decisions/0008-position-aware-model.md`).

## Folders

| Folder | Role | Tracked by git |
|---|---|---|
| `src/footrating/` | Python package: all reusable code. `config.py` loads `configs/default.yaml` and the global seed. `data/` downloads the raw files and the official event and tag dictionaries (`download.py`), writes the inventory (`inventory.py`), builds the quarantine table (`side_info.py`) and the player-match table of event counts (`player_match.py`, T4), and adds minutes, goals and the target (`dataset.py`, T5). `split.py` assigns each match to train, validation or test (T2). `evaluation/metrics.py` computes MAE, RMSE, R² and within-match Spearman (T8). `evaluation/error_analysis.py` computes MAE per position and per minutes band and lists the largest errors, on validation (T9). `baselines.py` holds the position-mean baseline (T8) and the Ridge baseline tuned by `GroupKFold` on train (T9). `cleaning.py` applies the cleaning rules and `eda.py` builds the EDA tables and figures (T6). `models/tuning.py` tunes a model with `GroupKFold` by match on train and scores validation (T10); `experiments.py` appends one line per run to `results/experiments.csv`. `evaluation/importance.py` measures permutation importance on validation, overall and per role (T11). `models/position_aware.py` holds the per-position random forest (T13). `evaluation/figures.py` draws the slide figures of the T14 comparison from the CSVs in `results/` (test MAE with 95 % CI, MAE reduction against Ridge). `features.py` adds the row-wise rates, final-third share and per-90 values (T7). | yes |
| `scripts/` | Command-line utilities: synthetic fixture (`make_fixture.py`), Moodle archive (`make_zip.py`), raw data download, inventory and quarantine table (`download_raw_data.py`, T1), chronological split (`make_split.py`, T2), player-match table (`build_player_match.py`, T4), dataset with minutes, goals and target (`build_dataset.py`, T5), one experiment run from a config (`run_experiment.py`, T10), feature importance of the best T10 model (`feature_importance.py`, T11), cleaning rules (`clean_dataset.py`, T6), EDA tables and figure on train matches (`eda_tables.py`, T6), baselines and error analysis on validation (`run_baselines.py`, T9), features table and report (`build_features.py`, T7), slide figures from the comparison CSVs (`plot_comparison.py`) | yes |
| `tests/` | pytest suite run by `make check`; `tests/fixtures/` holds a small synthetic sample and a hand-written sample with the columns of the T5 dataset | yes |
| `notebooks/` | Exploration notebooks; they only call functions from `src/` and use relative paths | yes |
| `configs/` | YAML configs; `default.yaml` holds the seed, split fractions and paths; `split_matches.csv` is the frozen split, read by every module; `experiments/` holds one config per experiment (model, features, grid, search budget), e.g. `t9_ridge.yaml` (T9), `t10_hgb.yaml` (T10), `t13_position.yaml` (T13) | yes |
| `data/raw/`, `data/processed/` | Downloaded files and tables built by scripts | no (only `data/README.md`) |
| `results/` | Metrics and tables written by scripts; every number in the report comes from here | yes |
| `report/` | Project specification and final report | yes |
| `ai_governance/` | `CONTRIBUTIONS.md`, `PROMPT_LOG.md`, `AI_AUDIT.md` | yes |
| `docs/` | This file, `decisions/` (one record per choice), `journal.md` (hand-over notes), `PLAN.md` (task state), `boucles.md` (loops) | yes |
| `.github/` | CI (`make check` on each pull request), PR and issue templates | yes |

## Guardrails built into the layout

- The split is by match and chronological; tests check that no `matchId` is in two sets and
  that test dates come after train dates (`tests/test_split.py`).
- Every transformation is fitted inside a scikit-learn `Pipeline` on the training set only.
- Columns published with the target (`minutesPlayed`, `goalScored`) live in a separate
  quarantine table until a written decision allows them.
- Advanced models (M4) and the Ridge baseline (M3, T9) are tuned with `GroupKFold` grouped
  by `matchId` on the training set only, then scored on validation; the test set is used
  once, in the comparison table with bootstrap CIs over test matches (T14). The Random
  Forest of T12 drops test rows before tuning (`tests/test_random_forest.py`;
  `docs/decisions/0007-random-forest-tuning.md`).
