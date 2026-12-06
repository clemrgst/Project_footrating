"""One line per run in results/experiments.csv (T10 fixes the format; T12, T13 reuse it)."""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd

from footrating.config import PROJECT_ROOT

EXPERIMENTS = PROJECT_ROOT / "results" / "experiments.csv"
COLUMNS = [
    "run_id", "task", "model", "config", "seed", "search_budget", "cv_folds", "cv_mae",
    "val_mae", "val_rmse", "val_r2", "val_spearman_within_match", "best_params",
    "git_commit", "date",
]  # fmt: skip


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def append_run(row: dict, path: Path = EXPERIMENTS) -> pd.DataFrame:
    """Append one run; raise ValueError if a column is missing or unexpected."""
    row = {"git_commit": git_commit(), "date": datetime.now().isoformat(timespec="seconds")} | row
    if set(row) != set(COLUMNS):
        raise ValueError(f"run columns differ from COLUMNS: {sorted(set(row) ^ set(COLUMNS))}")
    line = pd.DataFrame([row])[COLUMNS]
    path.parent.mkdir(parents=True, exist_ok=True)
    line.to_csv(path, mode="a", header=not path.exists(), index=False)
    return line
