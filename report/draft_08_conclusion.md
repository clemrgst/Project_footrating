## 8 Conclusion

We asked how much a supervised regression model can reduce the MAE of the per-match
PlayeRank score compared with a position-mean baseline, on the most recent 15 % of matches
of the 2017/18 season of the five major European leagues, and whether it ranks the players
of a match correctly (specification, Section 4).

The model we retain is the Ridge baseline, fixed as the best model on validation before the
test run. On test, its MAE is 5.41 × 10⁻³ [5.24, 5.60], against 12.5 × 10⁻³ for the
position mean, and its within-match Spearman is 0.829 [0.815, 0.842] (Table 4.1).
In answer to the research question, Ridge reduces the test MAE of the position-mean
baseline by about 57 % (5.41 against 12.5 × 10⁻³) and ranks the players of a match well.

Status of the specification objectives:

- Objective 1 (at least 95 % of PlayeRank records joined): met, 100 % (Section 2).
- Objective 2 (Ridge at least 30 % below the position mean on validation): met, 56.8 %
  (Section 4.4).
- Objective 3 (an advanced model at least 10 % below Ridge on test, interval excluding
  zero): not met; the closest, gradient boosting, is at −1.75 % [−3.40 %, +0.0265 %]
  (Table 4.2).
- Objective 4 (within-match Spearman of at least 0.80 for the best model): met
  (Section 4.4).
- Objective 5 (reproducibility): every number comes from a file in `results/`, and rerunning
  the pipeline on the real data, up to the Ridge baseline, gave the same values. `make check` passes, but its tests take
  about one minute, at the limit of the target.
- Objective 6 (top features that make football sense per position): met (Section 5).

Three limits weigh most. The target is computed from the same events as our features, so
the model imitates an algorithm rather than measuring performance (Section 6.3). The tree
models may be under-tuned, with best values on the edge of reduced grids (Section 6.1).
All data come from one season, and no goalkeeper is rated (Sections 6.4 and 6.5).

From the use of the AI assistant, we retain that its errors were plausible and silent, and
that each was caught by a check against the data, the files or the repository, not by the
AI's own report (Section 7.2).

Next steps: wider grids chosen by cross-validation, a Ridge with position × feature
interactions, and an out-of-distribution check on the World Cup 2018 and Euro 2016. Since
the test set has been used, any new model would need a new held-out set (Section 6.8).
