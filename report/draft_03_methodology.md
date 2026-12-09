## 3 Methodology

**Split.** Matches are sorted by kick-off and cut at 70 / 15 / 15 %: 1,279
train, 275 validation and 272 test matches (30,404 / 6,528 / 6,503 rows). Whole matches go
to one set, so teammates and opponents never leak across sets, and the test set holds the
most recent matches, as in real use. The split is frozen in `configs/split_matches.csv`.

**Features.** 32 counts (including minutes and goals), 35 row-wise
features (7 success rates, the final-third share, 27 per-90 values) and the position.
A rate is missing when the player made no attempt, so "no shot" is not read as "missed
every shot". Imputation, scaling and encoding are steps of a scikit-learn `Pipeline`,
fitted on training rows only.

**Models.** Two baselines: the position mean and Ridge.
Three advanced models, each testing one hypothesis: gradient boosting (non-linear effects), random forest (same, another ensemble) and one forest per
position (actions weigh differently by position).

**Protocol.** Hyperparameters are searched on the training set with `GroupKFold(5)` by
match and MAE scoring; the best model is refitted and scored once on validation, and each
run is logged in `results/experiments.csv`. The test set is used once, at the end, with
bootstrap 95 % confidence intervals over matches.

**Metrics.** MAE (main), RMSE, R², and within-match Spearman, which checks
that the model finds the best players of each match.
