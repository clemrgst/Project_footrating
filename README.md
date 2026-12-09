# footrating — Football Player Match Rating (ML)

ESILV A4 Machine Learning project (LAB 5 – Full Project), by Clément and Paul.

**Goal:** predict the per-match rating (PlayeRank score) of each football player from the
statistics of that player in that match. See `report/project_specification.md`.

## Install

Requirements: [uv](https://docs.astral.sh/uv/) and GNU make (on Windows, `mingw32-make`
works; replace `make` by `mingw32-make` below).

```bash
make install        # uv sync --frozen + pre-commit hooks
```

Without uv: `python -m venv .venv`, activate it, then `pip install -r requirements.txt`
(Python 3.12).

## Download the data

Sources (both CC BY 4.0): the Wyscout soccer match event dataset (Pappalardo et al., 2019,
<https://figshare.com/collections/_/4415000>) and PlayeRank scores
(<https://figshare.com/articles/PlayeRanks/9361148>). Files go in `data/raw/`, which git
ignores. Download them with `uv run python scripts/download_raw_data.py`; details and file
inventory in `data/README.md`.

## Reproduce the results

Run from the repository root, in this order. Every script uses the global seed of
`configs/default.yaml`. Steps 1–7 never read the test rows.

| # | Command | Writes |
|---|---|---|
| 1 | `uv run python scripts/download_raw_data.py` | `data/raw/`, inventory in `data/README.md` |
| 2 | `uv run python scripts/make_split.py` | checks the frozen split `configs/split_matches.csv` |
| 3 | `uv run python scripts/build_player_match.py` | `data/processed/player_match.parquet` |
| 4 | `uv run python scripts/build_dataset.py` | `data/processed/dataset.parquet`, `results/join_report.csv` |
| 5 | `uv run python scripts/clean_dataset.py` | `data/processed/dataset_clean.parquet`, `results/cleaning_report.csv` |
| 6 | `uv run python scripts/build_features.py` then `uv run python scripts/eda_tables.py` | `data/processed/features.parquet`, `results/features_report.csv`, `results/target_by_*.csv/png` |
| 7 | `uv run python scripts/run_baselines.py --data data/processed/features.parquet --config configs/experiments/t9_ridge_real.yaml` | `results/baseline_results.csv`, `results/error_by_*.csv`, `results/largest_errors.csv` |
| 8 | `uv run python scripts/run_experiment.py configs/experiments/<t10_hgb, t12_rf_real, t13_position_real>.yaml` | one line per run in `results/experiments.csv` |
| 9 | `uv run python scripts/feature_importance.py configs/experiments/t10_hgb.yaml` | `results/feature_importance.csv/png` |
| 10 | `uv run python scripts/make_comparison_table.py configs/experiments/t14_comparison.yaml` | `results/comparison_*.csv` (the only step that reads the test set) |
| 11 | `uv run python scripts/plot_comparison.py` | `results/comparison_mae.png`, `results/comparison_vs_ridge.png` |

Step 8 appends new lines to `results/experiments.csv` instead of replacing them. Each
decision record in `docs/decisions/` explains the choices behind its step.

## Commands

| Command | What it does |
|---|---|
| `make install` | Create `.venv` from `uv.lock`, install pre-commit hooks |
| `make format` | Format code and fix imports (ruff) |
| `make lint` | Lint and check formatting, without changes |
| `make test` | Run pytest |
| `make check` | Lint + tests; exits 0 only if everything passes (under one minute) |
| `make requirements` | Regenerate `requirements.txt` from `uv.lock` |
| `make zip` | Build `Group_footrating_DS_Project.zip` for Moodle, without data or models |

## Layout

```
pyproject.toml, uv.lock   environment (uv); requirements.txt is exported from uv.lock
src/footrating/           data, features, models, evaluation code
scripts/                  pipeline steps (see above), fixture generation, Moodle zip
tests/                    automated tests; tests/fixtures/ holds a small synthetic sample
notebooks/                exploration notebooks (relative paths only)
configs/                  configs, including the global random seed (default.yaml)
results/                  metrics and tables produced by scripts (tracked)
report/                   specification and final report
ai_governance/            CONTRIBUTIONS.md, PROMPT_LOG.md, AI_AUDIT.md
docs/                     architecture, decisions (docs/decisions/)
data/                     raw/ and processed/ data (not tracked, see data/README.md)
```

Contribution rules: `CONTRIBUTING.md`.
