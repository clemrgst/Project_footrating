## 6 Critical analysis

### 6.1 Best hyperparameters at the edge of the grid; reduced grids

Several selected hyperparameters lie on the edge of the search space, so the optimum may lie
outside it:

- Gradient boosting (T10): `max_iter` 800 and `max_leaf_nodes` 63 are the largest values of
  the grid; `min_samples_leaf` 20 is the smallest. The random search tried 20
  candidates out of 324 combinations.
- Random forest (T12) and per-position random forest (T13): `n_estimators` 200 and
  `max_features` 0.33 are the largest values of the grid, and `max_depth` is "no limit".
- The random-forest grid was reduced from 54 to 36 combinations for computing time, by
  dropping `max_features` 1.0 and 0.5; T13 uses the same reduced grid.

The tree models may therefore be under-tuned. This weakens the comparison with Ridge, whose
single hyperparameter (`alpha`) was chosen inside its grid.

### 6.2 Why does a linear model suffice? (objective 3 not met)

No advanced model reduces test MAE relative to Ridge, and the random forests are
significantly worse (Section 4.3). We did not test why.
Three hypotheses, none of them tested:

1. **The target may be close to linear in our features.** The specification states that
   PlayeRank "itself is built from weighted event features" (specification). We did not check the exact form of the
   PlayeRank formula in its source paper: NOT VERIFIED. If it holds, a regularised linear
   model on event counts is close to the true shape of the target.
2. **The tree models are under-tuned** (Section 6.1).
3. **The features are strongly redundant** (counts, per-90 values and rates of the same
   actions). Ridge's penalty shares weight across correlated features;
   whether this helps it more than the trees here is not tested.

### 6.3 Circularity of the target: what the model learns

PlayeRank is computed from the same Wyscout events as our features, with learned weights (specification). The model therefore learns to imitate an
algorithm, not to measure how well a player played: it can only be as good as PlayeRank's
own view of a match, and it sees no off-ball work such as positioning or pressing without
contact (specification). A test R² of 0.769 for Ridge shows that we do not reproduce the formula exactly. Why
part of the variance stays unexplained (features PlayeRank uses that we do not build,
non-linear terms, or noise) is a hypothesis we did not test; the list of PlayeRank's input
features is NOT VERIFIED.

A related design choice: our minutes count full time as 90 and ignore stoppage time. This
rule was chosen because it brings our minutes into agreement with `minutesPlayed`, a column
published in the same file as the target: 99.1 % of rows are within one
minute of it. The target is
never read and `minutesPlayed` is never joined to the features, so this is
not leakage; but our definition of minutes, which feeds the per-90 features and the
low-minute rule, was calibrated on PlayeRank's own convention.

### 6.4 No goalkeeper; the per-position model does worse

`playerank.json` rates no goalkeeper, so the model rates outfield players
only (defenders, midfielders, forwards). It cannot be used to rate
goalkeepers.

Training one random forest per position did not help. On validation, the per-position
forest has a higher MAE than the global forest (5.91 against 5.76 × 10⁻³). One hypothesis, not tested:
the global forest already receives `role` and can split on it while using every training
row, whereas each position forest sees only the rows of its position. On test, the
per-position forest is worse than the global forest for defenders and midfielders and
slightly better for forwards (Table 4.3). These test
differences between the two forests are not tested: `results/comparison_vs_ridge.csv`
compares each model with Ridge only, and there is no interval per position.

### 6.5 Chronological split, one season, generalisation over time

The test set holds the most recent matches of the season, from 2018-04-15 to 2018-05-20,
and the Bundesliga, which ends a week earlier, has the fewest test matches (39). All data come from a single season of five leagues (2017/18), so our results say
little about drift across seasons (specification). The World
Cup 2018 and Euro 2016 were excluded from the split and kept as a possible
out-of-distribution check (specification); this check was not
run. That the end of a season (title races, relegation, squad rotation) behaves differently
from the rest is a hypothesis we did not test. The agreement between validation and test
(Section 4.6) shows stability within the season only.

### 6.6 Cleaning rules and the minutes threshold

The cleaning drops 16 rows with missing minutes and 682 rows under 10 minutes. The task is therefore "rate players who
played at least 10 minutes". The 10-minute threshold is a convention, not a
value tuned on the data. The mean score per minutes bin that supports it is in
`results/target_by_minutes.csv`: 0.0016 under 10 minutes, 0.0024 between 10 and 20.

Two weaknesses remain near the threshold. Per-90 values are noisy for substitutes who
played little. The remaining gaps of a
few minutes between our minutes and `minutesPlayed` for some substitutes are NOT VERIFIED
one by one.

Sources for Sections 6.1 to 6.6: `results/experiments.csv`, `results/comparison_vs_ridge.csv`,
`results/comparison_by_position.csv`, `results/comparison_table.csv`, `results/join_report.csv`,
`results/cleaning_report.csv`, `results/target_by_minutes.csv`, `results/features_report.csv`.

### 6.7 Limits of the bootstrap

- **Number of draws:** 500 draws rather than 1,000, to save computing time.
  The duration of the real run is NOT VERIFIED.
- **Interval type:** percentile intervals.
- **Source of variability:** each model is fitted once on the training set, and the bootstrap redraws test
  matches over those fixed predictions. The intervals
  therefore reflect which matches are in the test set, not the variability of training
  (seed, random search).
- **Missing intervals:** no interval per position, and no paired interval
  between two advanced models, since reductions are computed against Ridge only.

### 6.8 With more time

- Widen the grids where the best values lie on the edge, chosen by cross-validation, never
  on test.
- Test `SimpleImputer(add_indicator=True)`, so that "no attempt" is not imputed as a
  typical success rate.
- Try LightGBM or XGBoost.
- Fit a Ridge regression with position × feature interactions, to separate "per position"
  from "linear versus trees".
- Run the out-of-distribution check on the World Cup 2018 and Euro 2016 (specification), and add another season.
- Add intervals per position and use 1,000 draws.

The test set has now been used. Any model built after this point would need
a new held-out set; scoring it on the same test set would make the test set a selection
tool.
