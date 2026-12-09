## 5 Interpretation

**What drives the rating?** Permutation importance on validation for gradient boosting (Figure 4). The top four
are `assists`, `shots_accurate`, `shots_accurate_rate` and `passes_accurate_rate`;
shuffling `assists` alone raises the MAE by 3.67 × 10⁻³. Decisive actions and passing
quality matter far more than volume of play; cards lower the rating. Goals do not appear in
the top ten because accurate shots already carry their information.

![Figure 4 – Permutation importance on validation of the gradient-boosting model, overall and by position. Source: `results/feature_importance.png`.](../results/feature_importance.png){width=100%}

**Per position (objective 6).** Shooting comes first for forwards, the largest importance
of all (5.84 × 10⁻³); clearances enter the top five for defenders; midfielders sit in
between, with assists and passing.
This makes football sense, although the same attacking actions rank high for every
position, which reflects PlayeRank rather than football itself (Section 6.3).

**Where are the errors?** Table 4.4 shows that the error grows with minutes played: a
substitute has few events and a score close to zero, which is easy to predict, while a full
match leaves more room for actions our features miss. Eight of the ten largest validation
errors are players with a negative score rated as positive: our features capture good
actions better than costly mistakes.

**Meaning.** Gradient boosting does not beat Ridge on test: the difference in MAE has a
confidence interval that includes zero. A transparent
linear model is enough to reproduce most of PlayeRank and to rank the players of a match.

Sources for this section: `results/feature_importance.csv`, `results/largest_errors.csv`,
`results/comparison_vs_ridge.csv`.
