## 2 Data

**Sources.** Wyscout match events (Pappalardo et al., *Scientific Data*, 2019) and
PlayeRank scores (`playerank.json`), both CC BY 4.0 (`data/README.md`). We keep the five
2017/18 leagues, 1,826 matches; national-team tournaments are left out.

**Player-match table.** Events are aggregated into raw counts per (`matchId`, `playerId`):
passes, shots, duels, dribbles, clearances, cards, events in the final third, etc. Minutes (full time fixed at 90) and goals are recomputed from the events. The
columns published with the target (`minutesPlayed`, `goalScored`) are never used as
features, only to check ours: 99.1 % of minutes within one minute and 99.99 % of goals
agree. 100 % of PlayeRank records are joined (objective 1);
PlayeRank rates no goalkeeper.

**Cleaning**: 16 rows without minutes and
682 rows under 10 minutes are dropped, leaving 43,435 rows. On training matches the mean
score is 0.0016 under 10 minutes against 0.0081 for full matches, with no sharp break: the threshold is a convention, not a tuned value.

**Exploratory analysis** (training matches only; Figure 1). The target is small and skewed: mean 0.0068, median 0.0036,
range −0.119 to 0.173, so errors are of the order of 10⁻³. Forwards score higher (mean
0.0114) than defenders (0.0057) and midfielders (0.0050), which motivates the
position-mean baseline. The score also grows with minutes played, hence minutes and per-90 features.

![Figure 1 – Distribution of the PlayeRank score by position, training matches. Source: `results/target_by_role.png`.](../results/target_by_role.png){width=75%}

Sources for this section: `results/join_report.csv`, `results/cleaning_report.csv`,
`results/target_by_minutes.csv`, `results/target_by_role.csv`.
