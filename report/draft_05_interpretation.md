## 5 Interpretation

**What drives the rating?** Permutation importance on validation for gradient boosting
(`results/feature_importance.csv`, figure `results/feature_importance.png`). The top four
are `assists`, `shots_accurate`, `shots_accurate_rate` and `passes_accurate_rate`;
shuffling `assists` alone raises the MAE by 3.67 × 10⁻³. Decisive actions and passing
quality matter far more than volume of play; cards lower the rating. Goals do not appear in
the top ten because accurate shots already carry their information.

**Per position (objective 6).** Shooting comes first for forwards, the largest importance
of all (5.84 × 10⁻³); clearances enter the top five for defenders; midfielders sit in
between, with assists and passing (`results/feature_importance.csv`, scopes DF, MD, FW).
This makes football sense, although the same attacking actions rank high for every
position, which reflects PlayeRank rather than football itself (Section 6.3).

**Where are the errors?** On validation, Ridge halves the position-mean MAE for defenders
and midfielders and cuts it by two thirds for forwards (`results/error_by_position.csv`).
The error grows with minutes played, from 3.13 × 10⁻³ under 30 minutes to 5.94 × 10⁻³ above
60 (`results/error_by_minutes.csv`). Eight of the ten largest errors are players with a
negative score rated as positive (`results/largest_errors.csv`): our features capture good
actions better than costly mistakes.

**Meaning.** Gradient boosting does not beat Ridge on test: the difference in MAE has a
confidence interval that includes zero (`results/comparison_vs_ridge.csv`). A transparent
linear model is enough to reproduce most of PlayeRank and to rank the players of a match.
