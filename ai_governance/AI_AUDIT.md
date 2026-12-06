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
