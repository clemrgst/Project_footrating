# 0004 — Minutes and goals recomputed from raw files; target join (T5)

- **Date / author / module:** 2026-12-06 · Clément · M1
- **Status:** accepted (checked on the real data, 2026-12-06)
- **Context:** `minutesPlayed` and `goalScored` are published in `playerank.json` with the
  target, so they stay in quarantine (`data/processed/playerank_side_info.parquet`,
  specification Section 6). The model still needs minutes (per-90 features, low-minute
  rule) and goals. T4 gives one row per (`matchId`, `playerId`) with event counts
  (decision record 0003).
- **Choice:**
  - Minutes: a player is on the pitch from kick-off (line-up) or from his substitution
    minute, until his substitution out, his first red-card event (tags 1701 red card or
    1703 second yellow) or full time, fixed at 90: stoppage time is not counted, and any
    exit after minute 90 counts as 90 (red-card minute = `eventSec` / 60, + 45 in 2H). A
    substitution with `playerIn = 0` still ends the `playerOut`'s time.
  - Goals: events with tag 101 goal on a Shot (event 10) or a Free kick (event 3, which
    covers free-kick shots and penalties). Tag 101 on other events (for example the
    goalkeeper's save attempt on a conceded goal) and own goals (tag 102) are not counted.
  - Join: inner join of the T4 table with `playerankScore` on (`matchId`, `playerId`);
    rows without a score are dropped and counted. Output:
    `data/processed/dataset.parquet`.
  - Quarantine: `minutesPlayed`, `goalScored` and `roleCluster` are never joined. The
    quarantined columns are read only to report how often our recomputed values agree
    with them (`results/join_report.csv`), as a data check.
- **Alternatives rejected:**
  - Use `minutesPlayed` and `goalScored` directly: published with the target, so they
    could leak how PlayeRank was computed (specification, Section 6).
  - Full time = the later of 90 and the last event of the match (first version): only
    27.0 % of rows within 1 minute of `minutesPlayed`, because PlayeRank does not count
    stoppage time (median of `minutesPlayed` 90, ours 92.4; diagnostic run by Clément on
    2026-12-06 on the real files). Full time fixed at 90 brings this to 99.1 %
    (`results/join_report.csv`).
  - Count tag 101 on any event: also counts the goalkeeper's event on a conceded goal.
- **Consequences:** `dataset.parquet` = T4 columns + `minutes` (float, may be missing
  for a player with events but no line-up or substitution entry) + `goals` (int) +
  `playerankScore`. T6 applies the low-minute rule on `minutes`; T7 builds per-90
  features from it.
- **Leakage check:** minutes and goals come from the line-ups, substitutions and events of
  the same match; the target is only joined, never used to compute a column. The
  agreement check reads the quarantine table but writes only two shares to `results/`.
- **How to verify:** `uv run python scripts/build_dataset.py` prints the row count and
  the report; `make check` runs `tests/test_dataset.py` (hand-made line-ups, substitutions,
  red card and goal events).
- **Checked on real data (2026-12-06):** goals agree with `goalScored` on 99.99 % of
  rows; every `playerank.json` record of the 1,826 split matches finds its row
  (`results/join_report.csv`). `playerank.json` rates no goalkeeper: the 44,133 rows of
  `dataset.parquet` are 17,811 MD, 15,997 DF, 10,325 FW and 0 GK (`role` value counts,
  run by Clément). The model therefore rates outfield players only, and `saves` and
  `gk_exits` carry almost no signal.
- **Open points:** the remaining minute gaps (a few minutes on some substitutes) are NOT
  VERIFIED one by one.
- **Files:** `src/footrating/data/dataset.py`, `scripts/build_dataset.py`,
  `tests/test_dataset.py`, `results/join_report.csv`.
