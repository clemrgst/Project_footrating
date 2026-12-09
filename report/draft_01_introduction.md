## 1 Introduction

Most published player ratings are proprietary and opaque. PlayeRank (Pappalardo et al.,
ACM TIST, 2019) is an open rating computed from Wyscout match events, with per-match scores
published under CC BY 4.0. We ask how much of it can be reproduced from simple, transparent
match statistics, and which statistics drive it.

**Task.** Predict a player's PlayeRank score (`playerankScore`) in one match from his
statistics in that match: a regression where one row is one player in one match.

**Research question** (specification, Section 4). On the most recent
15 % of matches of the 2017/18 season of the five major European leagues, how much can a
regression model reduce the MAE of a position-mean baseline, and does it rank the players
of a match correctly (within-match Spearman)?

The six objectives fixed in week 1 (data join, baseline, advanced models, ranking,
reproducibility, interpretation) are listed in the specification
(Section 5) and assessed in Sections 4 and 5. Each table and figure names its source file in `results/`, and the README gives the
command that produces each file.
