## 7 AI governance

This section is based on `ai_governance/PROMPT_LOG.md`, `ai_governance/AI_AUDIT.md`,
`ai_governance/CONTRIBUTIONS.md`, `CONTRIBUTING.md`, the decision records in
`docs/decisions/` and the history of the repository's pull requests.

### 7.1 How the AI assistant was used

**Tasks.** The prompt log records five high-stakes uses of the AI assistant
(`ai_governance/PROMPT_LOG.md`, Entries 1–5):

- project definition and dataset selection, then the first draft of the specification
  (Entry 1, 2026-11-21);
- set-up of the Git repository: environment, Makefile, CI, contribution rules (Entry 2,
  2026-11-25);
- a reliable quality gate (`make check`) and a goal-driven loop that works on one task until
  `make check` passes, with a cap on the number of rounds (Entry 3, 2026-11-26);
- the player-match table built from Wyscout events (T4; Entry 4, 2026-12-06);
- the position-aware model (T13; Entry 5, 2026-12-06).

The AI audit adds the raw-data download (T1), the recomputed minutes (T5), the random forest
(T12) and Git operations on stacked pull requests (`ai_governance/AI_AUDIT.md`,
Errors 1–4). The prompt log is limited to high-stakes prompts (its header gives a target of
4 to 6 entries); it is not a list of every task in which the AI was used.

**Kind of help.** Searching for and comparing data sources, with unverifiable facts marked
NOT VERIFIED (Entry 1); writing code and tests in a loop until `make check` passed
(Entries 3, 4, 5); drafting decision records, documentation and prompt-log entries, shown
to us before they were saved (Entries 3, 4, 5).

**What stayed human.**

- The choice of dataset among the candidates the AI found (Entry 1, "Kept: candidate A").
- Modelling and data decisions: the schema of the player-match table was validated by
  Clément before any code (Entry 4); the per-position design of T13 was decided before the
  session (Entry 5, "option A already decided"); the AI's two proposed fixes for the
  ignored model package were rejected and Clément fixed `.gitignore` himself (Entry 5).
- Licence checks: the AI left the licences of `playerank.json` and of the Wyscout
  dictionaries NOT VERIFIED; we checked them on figshare (CC BY 4.0; Entries 1 and 4).
- Commits and pull requests. Every pull request on GitHub was opened by one of us
  (`gh pr list --state all --json author`); the commit authors on `main` are the two team
  members only (`git log main --format='%an'`), and no commit message on `main` contains a
  co-author line (`git log main --format='%B' | grep -i -c "co-authored-by"` returns 0).
  One exception is recorded: during the repository set-up, the AI made the first commits
  and pushed a feature branch after our approval; its push to `main` was blocked by its
  permission settings, and we pushed `main` ourselves (Entry 2).

### 7.2 Safeguards

**Cross-review.** `CONTRIBUTING.md` requires every change to go through a pull request
reviewed by the other teammate. GitHub records this only in part. Seven pull requests
carry a recorded approval, all opened by Clément and approved by Paul: "feat: T8",
"fix: ignore only the root models/ folder", "Feat/t11", the two "Feat/t6", "exp: T10 and
T11 with T7 features; decisions 0004-0006 accepted" and "docs: AI_AUDIT errors 3 and 4".
No pull request opened by Paul carries a recorded review, including "Feat/real runs" and
"Feat/comparison table" (2026-12-06), which produced the validation and test results of
Section 4; other pull requests by Clément, such as the chronological split, "Feat/t5" and
"Feat/t10", carry none either (`gh pr list --state all --json title,author,reviewDecision`).

**Quality gate and CI.** `make check` (lint and tests) is the single judge, run locally
and by CI on each pull request (`CONTRIBUTING.md`). Its reliability was tested: it exits
with an error when a test fails and when lint fails (Entry 3). Every pull request of the
repository has a successful CI check (`gh pr list --state all --json title,statusCheckRollup`).
A green check is only as good as what it covers: Error 2 below shows a green `make check`
that skipped new code.

**Evidence rules.** Three rules were applied to the AI's output:

- *No claim without evidence:* facts the AI could not check were marked NOT VERIFIED and
  then checked by us or left marked (licences, Entries 1 and 4); tag meanings given from
  memory were replaced by the official Wyscout dictionaries (Entry 4).
- *Every number from a file of the repository:* the AI wanted to cite a count from an ad
  hoc command; we had the build script print it, and the decision record refers to the
  script (Entry 4).
- *Legal data only:* sources derived from WhoScored were rejected at the dataset step, and
  both datasets are CC BY 4.0 (Entry 1).

**Test set used once.** The test set is read by one script only, which refuses to run if
`results/comparison_table.csv` already exists, if the working tree is not clean, or if a
model refitted on the training set does not reproduce its logged validation scores
(decision 0011). `results/comparison_table.csv` was added by the pull request
"Feat/comparison table" (2026-12-06) and has not changed since
(`git log -- results/comparison_table.csv`). The leakage guardrails were also written into
the prompts themselves: split by match, transformations fitted on the training set only,
no column published with the target, no metric on the test set (Entries 1, 2, 4, 5).

### 7.3 Errors made by the AI assistant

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
at 90, any exit after minute 90 counted as 90; agreement 99.1 % (decision 0004). The fix was
merged with the pull request "Feat/t5" (2026-12-06).

**Error 4 — Stacked pull requests merged into the wrong base branch (project-wide,
2026-12-06).** The AI said that GitHub would move the next pull request onto `main` after
each merge. GitHub does this only when the base branch is deleted, so the pull requests
"Feat/t10", "Feat/t11" and the first "Feat/t6" were merged into `feat/t5`, `feat/t10` and
`feat/t11`, not into `main`. *Detection:* the AI noticed it when it checked `main` before
copying the changes to the mirror repository, and Clément confirmed it; the GitHub API
showed the wrong base branch, and `main` had no `src/footrating/models/tuning.py`.
*Impact:* T10, T11 and T6 were missing from `main` while their issues looked done, and the
mirror would have been built from an incomplete `main`. *Correction:* a second pull request
"Feat/t6", from `feat/t6` to `main`.

**Other corrections.** The prompt log records smaller errors corrected before they reached
`main`: the AI first took the documented 0–1 scale of the target at face value, which the
sample values on figshare contradict (Entry 1); it gave tag meanings from memory and
announced 31 count columns instead of 30 (Entry 4); it offered to create a new GitHub
repository when one already existed (Entry 2); it read prompts too narrowly or too
literally, for example a loop on T20 that would have looped on its own task (Entries 2
and 3); and it gave verification commands that failed on our machines (Entries 2, 3, 5).

### 7.4 Assessment

**Time saved.** We did not measure it: NOT VERIFIED.

**Risks observed.** The AI's errors were plausible and silent. None raised an error at the
time: a file in the wrong folder (Error 1), a green check that did not cover the code
(Error 2), a wrong assumption about a data convention (Error 3) and a wrong belief about
how GitHub handles stacked pull requests (Error 4). Each was caught by a check against the
data, the files or the repository state, not by reading the AI's own report. The AI also
caught some of them itself (Errors 2 and 4, and the corrections it reports in Entry 3).

**What we would do differently.**

- Check what the judge covers (`git status`, number of files seen by ruff) before trusting
  a green `make check` (Error 2).
- Stage files one by one (Error 1).
- Check the base branch of each stacked pull request before merging (Error 4).
- Check every data convention the AI assumes against the data before building on it
  (Error 3).
- Record every cross-review on GitHub, so that the review rule of `CONTRIBUTING.md` can be
  checked from the repository (Section 7.2).

**Governance files.** TODO (T19, before submission): Entries 1, 2 and 5 of
`ai_governance/PROMPT_LOG.md` still contain placeholders ("[Paste prompt 0 exactly as
sent…]", "[Paste prompt 2 exactly as sent.]", "[To complete by us…]", "[To check by us
before the submission.]"). Until we complete them together, the prompt log is incomplete.
