## 7 AI governance

This section is based on `ai_governance/PROMPT_LOG.md`, `ai_governance/AI_AUDIT.md`,
`ai_governance/CONTRIBUTIONS.md`, `CONTRIBUTING.md`, the decision records in
`docs/decisions/` and the history of the repository's pull requests.

### 7.1 Safeguards

**Quality gate and CI.** `make check` (lint and tests) is the single judge, run locally
and by CI on each pull request (`CONTRIBUTING.md`). Its reliability was tested: it exits
with an error when a test fails and when lint fails (Entry 3). Every pull request of the
repository has a successful CI check.
A green check is only as good as what it covers: Error 2 below shows a green `make check`
that skipped new code.

**Test set used once.** The test set is read by one script only, which refuses to run if
`results/comparison_table.csv` already exists, if the working tree is not clean, or if a
model refitted on the training set does not reproduce its logged validation scores. `results/comparison_table.csv` was added by the pull request
"Feat/comparison table" (2026-12-06) and has not changed since. The leakage guardrails were also written into
the prompts themselves: split by match, transformations fitted on the training set only,
no column published with the target, no metric on the test set (Entries 1, 2 and 4).

### 7.2 Errors made by the AI assistant

The four errors below are the entries of `ai_governance/AI_AUDIT.md`; none is invented.

**Error 1 — Raw metadata file written to the repository root (T1, 2026-11-26).** The AI
chained a `cd` and a `curl` in one command; the `cd` failed, so `curl` wrote a figshare
metadata file to the repository root instead of `data/raw/`. *Detection:* `git status`
listed the file as untracked; Paul checked its content. *Impact:* the file was outside the
`data/` rule of `.gitignore`, so `git add .` would have committed it. *Correction:* the
file was deleted, and we now stage files one by one. It was never committed.

**Error 2 — Green `make check` that did not cover the new model package (T12,
2026-12-06).** The loop on T12 reported `make check` green, but the `.gitignore` pattern
`models/` also hid `src/footrating/models/` from ruff (and from git), so the new code was
never linted. *Detection:* during T13, ruff still counted the same number of files after
two new files were added; `ruff -v` showed the folder ignored. *Impact:* false confidence;
the package would have been left out of the commit, and CI would have failed at import or
the code would have been merged without lint. *Correction:* the rule was anchored to the
root folder (`/models/`) by the pull request "fix: ignore only the root models/ folder".
Lesson: check that the judge covers the files produced before trusting a green check.

**Error 3 — Recomputed minutes included stoppage time (T5, 2026-12-06).** The AI set full
time to "the later of 90 and the last event of the match", assuming that PlayeRank counts
stoppage time. *Detection:* Clément's agreement check on the real data gave only 0.27 of
rows within one minute of `minutesPlayed`; a diagnostic showed a median of 90 minutes for
`minutesPlayed` against 92.4 for ours. *Impact:* wrong minutes for every player, which
would have biased the 10-minute rule and the per-90 features. *Correction:* full time fixed
at 90, any exit after minute 90 counted as 90; agreement 99.1 %. The fix was
merged with the pull request "Feat/t5" (2026-12-06).

**Error 4 — Stacked pull requests merged into the wrong base branch (project-wide,
2026-12-06).** The AI said that GitHub would move the next pull request onto `main` after
each merge. GitHub does this only when the base branch is deleted, so the pull requests
"Feat/t10", "Feat/t11" and the first "Feat/t6" were merged into `feat/t5`, `feat/t10` and
`feat/t11`, not into `main`. *Detection:* the AI noticed it when it checked `main`, and
Clément confirmed it; the GitHub API
showed the wrong base branch, and `main` had no `src/footrating/models/tuning.py`.
*Impact:* T10, T11 and T6 were missing from `main` while their issues looked done. *Correction:* a second pull request
"Feat/t6", from `feat/t6` to `main`.

**Other corrections.** The prompt log records smaller errors corrected before they reached
`main`: the AI first took the documented 0–1 scale of the target at face value, which the
sample values on figshare contradict (Entry 1); it gave tag meanings from memory and
announced 31 count columns instead of 30 (Entry 4); it offered to create a new GitHub
repository when one already existed (Entry 2); it read prompts too narrowly or too
literally, for example a loop on T20 that would have looped on its own task (Entries 2
and 3); and it gave verification commands that failed on our machines (Entry 2).
