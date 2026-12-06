# Test fixtures

`sample_player_match.csv` is a small **synthetic** sample (random values, not real
Wyscout or PlayeRank data) with the shape of the future player-match table. It is used by
the smoke test in `make check`. Regenerate it with `uv run python scripts/make_fixture.py`.

`sample_dataset.csv` is a **hand-written** sample (6 rows, not real data) with the columns
of `data/processed/dataset.parquet` (T5: T4 counts, `minutes`, `goals`, target). Its edge
cases (minutes 0 and missing, no pass, no event, 10 minutes) are used by
`tests/test_features.py` (T7); edit it by hand, keeping "won/accurate <= total".
