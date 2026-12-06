# AI Audit

Real errors made by the AI assistant that we caught. Every entry describes an error we
actually observed; none is invented. Target: at least 4 entries, at least one per team member.

## Entry template

Copy this block for each new entry, numbered in order.

```markdown
## Error N — <short title>

- **Date:** YYYY-MM-DD
- **Caught by:** Clément / Paul
- **Module:** M1 / M2 / M3 / M4 / project-wide
- **AI error:** what the AI said or did wrong (quote it if possible).
- **How we detected it:** the check, command, page or test that showed the error.
- **Impact:** what would have happened if we had kept it (wrong number, leakage, licence issue…).
- **Correction:** what we changed.
- **Commit:** <hash or PR link of the fix>
```

## Entries

## Error 1 — Raw metadata file written to the repository root

- **Date:** 2026-11-26
- **Caught by:** Paul (the AI reported the stray file in `git status`; Paul checked its
  content)
- **Module:** M1 (T1, raw data download)
- **AI error:** while fetching the list of figshare files, the AI chained a `cd` and a
  `curl` in a single command; the `cd` failed, so `curl` wrote `art_9361148.json` to the
  repository root instead of `data/raw/`.
- **How we detected it:** `git status` listed `art_9361148.json` as an untracked file at
  the root; Paul checked its content before it was deleted.
- **Impact:** the file was not covered by the `data/` rule of `.gitignore`, so a
  `git add .` would have committed it.
- **Correction:** the file was deleted; we now stage files one by one.
- **Commit:** none needed (file never committed)

## Error 2 — Green `make check` that did not cover the new model package (T12)

- **Date:** 2026-12-06
- **Caught by:** the T13 loop (ruff file count), confirmed by Paul
- **Module:** M4 (T12, found during T13)
- **AI error:** the T12 loop knew git ignored `src/footrating/models/` (expected until the
  fix) but did not notice that ruff skipped it too, and reported `make check` green
  although the judge never linted the new code.
- **How we detected it:** during T13, `ruff format --check` still counted 23 files after
  two new files were added in `src/footrating/models/`; `ruff -v` showed the folder
  ignored through the `.gitignore` pattern `models/`, and `git status --short` did not
  list it.
- **Impact:** the green check gave false confidence: the package would have been left
  out of the commit, and CI would have failed at import (or the code would have been
  merged without lint).
- **Correction:** the rule was anchored to the root folder (`/models/`) on main. Lesson:
  check that the judge covers the files produced (`git status` and the number of files
  seen by ruff) before trusting a green `make check`.
- **Commit:** b5c0c47 (PR #31)

## Error 3 — Recomputed minutes included stoppage time (T5)

- **Date:** 2026-12-06
- **Caught by:** Clément (agreement check run on the real data)
- **Module:** M1 (T5)
- **AI error:** the AI set full time to "the later of 90 and the last event of the
  match", assuming PlayeRank counts stoppage time.
- **How we detected it:** `results/join_report.csv` gave minutes_within_1_share = 0.27;
  a diagnostic showed a median of 90 for minutesPlayed against 92.4 for ours (for
  example, a substitute on at minute 67 had 23 minutes in PlayeRank, 28 in ours).
- **Impact:** wrong minutes for every player, so the 10-minute rule and the per-90
  features would have been biased.
- **Correction:** full time fixed at 90, and any exit after minute 90 counts as 90;
  agreement 99.1 % (decision record 0004).
- **Commit:** 909b1d1 (merged with PR #34)

## Error 4 — Stacked pull requests merged into the wrong base branch

- **Date:** 2026-12-06
- **Caught by:** the AI, when it checked main before the mirror step; confirmed by
  Clément
- **Module:** project-wide (Git)
- **AI error:** the AI said that "GitHub will move the next PR onto main" after each
  merge. GitHub only does this when the base branch is deleted, so PRs #35–#37 were
  merged into feat/t5, feat/t10 and feat/t11, not into main.
- **How we detected it:** the GitHub API showed base=feat/t5 for #35, and main had no
  `src/footrating/models/tuning.py`.
- **Impact:** T10, T11 and T6 were missing from main while their issues looked done;
  the mirror would have been built from an incomplete main.
- **Correction:** one PR from feat/t6 to main (#38) closed #9, #13 and #14.
- **Commit:** PR #38
