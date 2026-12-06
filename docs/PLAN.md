# Plan — task state

One row per task. Source of tasks, owners and dependencies: `docs/repartition.md`.
"Owner" is who does the task; "Module" is the module it belongs to (its owner reviews).
Whoever works on a task updates its State and Next step.
Last update: 2026-12-06 (T7).

States: To do · In progress · In review · Done.

| Task | Module | Owner | State | Next step |
|---|---|---|---|---|
| T1 Raw data download, inventory, quarantine table | M1 | Paul | Done (merged, `66d2bbc`) | — |
| T2 Chronological match split, frozen test `matchId`s, leakage tests | M3 | Clément | Done (merged) | — |
| T3 Project specification | — | Both (`report/project_specification.md`, Section 10) | Done (repartition.md: "Already merged") | — |
| T4 Player-match table `player_match.parquet` | M1 | Paul | Done (merged, PR #30) | — |
| T5 Minutes and goals from events, target join, schema tests | M1 | Clément | Done (merged) | — |
| T6 Cleaning and EDA notebook | M2 | Clément | Done (merged) | Confirm the 10-minute threshold (decision 0006) |
| T7 Feature engineering | M2 | Paul | Done (merged) | — |
| T8 Metric functions and position-mean baseline | M3 | Clément | Done (merged) | — |
| T9 Ridge baseline and error analysis | M3 | Paul | Done (merged) | — |
| T10 Gradient boosting with `GroupKFold` | M4 | Clément | Done (merged) | — |
| T11 Feature importance and sanity check | M4 | Clément | Done (merged) | — |
| T12 Random Forest with `GroupKFold` | M4 | Paul | Done (merged) | Real run in `results/experiments.csv`; decision 0007 |
| T13 Position-aware model | M4 | Paul | Done (merged) | Real run in `results/experiments.csv`; decision 0008 |
| T14 Comparison table with bootstrap CIs (test set used once) | M4 | Paul | Done (merged) | Test set used once; `results/comparison_*.csv`; decision 0011 |
| T15 Report: introduction, data, methodology, interpretation | — | Clément | To do | Week 4 |
| T16 Report: results, critical analysis, governance, conclusion | — | Paul | To do | Week 4; T14 results available |
| T17 Slides 1–5, oral on M2 and M4 | — | Clément | To do | Week 4 |
| T18 Slides 6–10, oral on M1 and M3 | — | Paul | To do | Week 4 |
| T19 Final checks and rehearsal | — | Both | To do | Waits for T15–T18 |
| T20 Quality gate: `make check` and `docs/PLAN.md` | all | Paul | In progress | PROMPT_LOG entry → commit → pull request; Clément reviews |
| T21 Organisation: repartition.md and GitHub issues | all | Clément | Done for repartition.md (merged, PR #2); issues NOT VERIFIED | Check that every task has an issue |
| T22 Quality automation (lint/format, review checklist, PR review proposal) | all | Clément | To do | T9 done |
