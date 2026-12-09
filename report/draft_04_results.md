## 4 Results

### 4.1 Protocol

The test set (272 matches, 6,503 player-match rows; `results/comparison_table.csv`, columns
`n_test_matches`, `n_test_rows`) was used once, by a single run of
`uv run python scripts/make_comparison_table.py configs/experiments/t14_comparison.yaml`
(decision 0011). Each model was refitted on the training set only, with the hyperparameters
frozen by `GroupKFold` cross-validation by match on the training set (decisions 0007, 0008,
0009). The best model for objective 4 and the reference for objective 3 were fixed before
the test run, on validation MAE: Ridge (decision 0011). Confidence intervals are bootstrap
percentile intervals over test matches: 500 paired draws of whole matches, level 0.95,
seed 42 (`results/comparison_table.csv`, columns `n_boot`, `level`, `seed`). No goalkeeper
is rated (decision 0008): results cover defenders (DF), midfielders (MD) and forwards (FW).

### 4.2 Test scores

**Table 4.1 – Test scores with bootstrap 95 % confidence intervals over test matches.**
MAE and RMSE in units of 10⁻³ on the raw PlayeRank scale; R² and within-match Spearman
without unit. Models sorted by validation MAE. Source: `results/comparison_table.csv`.

| Model | MAE (×10⁻³) | RMSE (×10⁻³) | R² | Within-match Spearman |
|---|---|---|---|---|
| Ridge | 5.41 [5.24, 5.60] | 9.02 [8.60, 9.47] | 0.769 [0.741, 0.792] | 0.829 [0.815, 0.842] |
| Gradient boosting (HGB) | 5.50 [5.32, 5.68] | 9.35 [8.90, 9.78] | 0.752 [0.727, 0.778] | 0.827 [0.815, 0.839] |
| Random forest | 5.79 [5.62, 5.98] | 9.71 [9.27, 10.1] | 0.732 [0.709, 0.755] | 0.816 [0.802, 0.828] |
| Per-position random forest | 5.93 [5.74, 6.11] | 9.92 [9.45, 10.3] | 0.720 [0.699, 0.742] | 0.810 [0.797, 0.823] |
| Position mean | 12.5 [12.2, 12.9] | 18.6 [18.0, 19.3] | 0.0128 [0.00567, 0.0205] | 0.102 [0.0791, 0.125] |

Ridge has the lowest point estimate on all four metrics. The position-mean baseline
explains almost none of the variance (R² 0.0128) and barely ranks the players of a match
(Spearman 0.102): the role alone says little about a player's rating in a given match.

### 4.3 Comparison with Ridge (objective 3)

Objective 3 of the specification asks that at least one advanced model reduce test MAE by
at least 10 % relative to Ridge, with a 95 % confidence interval that excludes zero.
The reduction is `1 − MAE_model / MAE_Ridge` (`src/footrating/evaluation/bootstrap.py`),
computed on the same bootstrap draws for every model (paired); a negative value means a
higher MAE than Ridge.

**Table 4.2 – Relative test MAE reduction against Ridge, with paired bootstrap 95 %
confidence intervals.** In percent. Source: `results/comparison_vs_ridge.csv`.

| Model | MAE reduction vs Ridge | 95 % CI | CI excludes zero |
|---|---|---|---|
| Gradient boosting (HGB) | −1.75 % | [−3.40 %, +0.0265 %] | no |
| Random forest | −7.01 % | [−8.97 %, −5.13 %] | yes |
| Per-position random forest | −9.59 % | [−11.7 %, −7.49 %] | yes |
| Position mean | −132 % | [−140 %, −124 %] | yes |

**Objective 3 is not met.** No advanced model improves on Ridge. Gradient boosting is not
distinguishable from Ridge: its interval contains zero. The random forest and the
per-position random forest are significantly worse than Ridge: their whole interval is
below zero.

### 4.4 Specification objectives on the baselines and ranking

**Objective 2 (validation MAE of Ridge at least 30 % below the position-mean baseline).**
The specification states this objective on the validation set. Ridge reduces validation
MAE by 56.8 % relative to the position-mean baseline (`results/baseline_results.csv`,
column `val_mae_reduction_vs_position_mean`). **Objective 2 is met.** The test MAE of both
models is given in Table 4.1.

**Objective 4 (mean within-match Spearman of at least 0.80 on test for the best model).**
For Ridge, the best model fixed before the test run, the within-match Spearman is 0.829
with a 95 % interval of [0.815, 0.842] (`results/comparison_table.csv`). **Objective 4 is
met**, and the whole interval lies above 0.80.

### 4.5 Analysis by position

**Table 4.3 – Test MAE by position.** In units of 10⁻³ on the raw PlayeRank scale. No
confidence interval per position (decision 0011). Source:
`results/comparison_by_position.csv`.

| Model | DF (n = 2,377) | MD (n = 2,580) | FW (n = 1,546) |
|---|---|---|---|
| Ridge | 4.98 | 6.00 | 5.08 |
| Gradient boosting (HGB) | 4.75 | 6.38 | 5.20 |
| Random forest | 4.98 | 6.67 | 5.57 |
| Per-position random forest | 5.15 | 6.89 | 5.53 |
| Position mean | 10.4 | 12.9 | 15.2 |

For the four learned models, midfielders have the highest test MAE. For the position-mean
baseline, forwards do. Ridge has the lowest MAE for midfielders and forwards; gradient
boosting has the lowest for defenders (4.75 against 4.98 for Ridge). Ridge and the random
forest are tied for defenders at three significant figures. Training one forest per
position does not help for defenders or midfielders, where it is worse than the global
forest; for forwards it is slightly lower (5.53 against 5.57). Without intervals per
position, these differences between learned models are not tested.

The error analysis of the Ridge baseline was done on the validation set (decision 0009).

**Table 4.4 – Validation MAE of Ridge and of the position-mean baseline, by position and
by minutes played.** MAE and bias in units of 10⁻³ on the raw PlayeRank scale; bias =
mean of (prediction − true value) for Ridge; reduction in percent. Minutes are recomputed
from line-ups, substitutions and red-card events, not taken from `minutesPlayed`
(decision 0004; minutes bands: decision 0009). Sources: `results/error_by_position.csv`,
`results/error_by_minutes.csv`.

| Group | n | MAE position mean | MAE Ridge | MAE reduction | Bias Ridge |
|---|---|---|---|---|---|
| DF | 2,397 | 10.7 | 5.14 | 52.2 % | −0.171 |
| MD | 2,590 | 12.2 | 5.82 | 52.2 % | −0.362 |
| FW | 1,541 | 16.0 | 5.20 | 67.5 % | +0.281 |
| < 30 min | 733 | 10.2 | 3.13 | 69.3 % | +0.0733 |
| 30–60 min | 618 | 10.5 | 3.78 | 64.1 % | +0.324 |
| > 60 min | 5,177 | 13.1 | 5.94 | 54.7 % | −0.225 |

On validation, Ridge reduces MAE by more than half for every position and every minutes
band. The gain is largest for forwards, the position the baseline predicts worst. Ridge
slightly underestimates defenders and midfielders and slightly overestimates forwards; the
bias stays small compared with the MAE (less than a tenth of it in every group).
The MAE of Ridge grows with minutes played.

### 4.6 Validation against test

**Table 4.5 – MAE in cross-validation, on validation and on test.** In units of 10⁻³ on the
raw PlayeRank scale. CV = mean MAE of 5-fold `GroupKFold` by match on the training set, for
the selected hyperparameters. Sources: CV from `results/baseline_results.csv` (Ridge) and
`results/experiments.csv` (runs `T10-20261206-195426`, `T12-20261206-194957`,
`T13-20261206-200713`); validation and test from `results/comparison_table.csv`.

| Model | CV MAE | Validation MAE | Test MAE [95 % CI] |
|---|---|---|---|
| Ridge | 5.43 | 5.42 | 5.41 [5.24, 5.60] |
| Gradient boosting (HGB) | 5.56 | 5.60 | 5.50 [5.32, 5.68] |
| Random forest | 5.77 | 5.76 | 5.79 [5.62, 5.98] |
| Per-position random forest | 5.88 | 5.91 | 5.93 [5.74, 6.11] |
| Position mean | — (not tuned) | 12.5 | 12.5 [12.2, 12.9] |

The models come in the same order in cross-validation, on validation and on test, and each
validation MAE lies inside the test confidence interval of the same model. The validation
set, which fixed the best model before the test run, therefore gave the same picture as the
test set. The within-match Spearman of Ridge is 0.834 on validation and 0.829 on test
(`results/comparison_table.csv`).
