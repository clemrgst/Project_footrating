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
