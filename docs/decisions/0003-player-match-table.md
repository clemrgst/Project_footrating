# 0003 — Player-match table: rows, key and event counts (T4)

- **Date / author / module:** 2026-12-06 · Paul · M1
- **Status:** accepted (schema reviewed by Clément before coding)
- **Context:** the model needs one row per player per match. T4 aggregates the Wyscout
  events; minutes, goals and the target `playerankScore` are added by T5
  (`docs/repartition.md`). Event and tag meanings come from the official dictionaries
  `eventid2name.csv` and `tags2name.csv` (figshare items 11743836 and 11743818, URLs and
  MD5 in `src/footrating/data/download.py`), licensed CC BY 4.0 (checked by Paul on
  2026-12-06 on <https://figshare.com/articles/dataset/11743818> and
  <https://figshare.com/articles/dataset/11743836>; the figshare API returns no licence
  field for any item of the collection). Position coordinates are defined in the data
  paper (Pappalardo et al., 2019, Scientific Data 6:236, section "Data Records › Events"):
  "The x and y coordinates are always in the range [0, 100] and indicate the percentage of
  the field from the perspective of the attacking team. In particular, the value of the x
  coordinate indicates the event's nearness (in percentage) to the opponent's goal".
- **Choice:**
  - Rows: the union of (`matchId`, `playerId`) pairs with at least one event
    (`playerId ≠ 0`) and of players in the match line-up or substituted in, over the
    1,826 matches of `configs/split_matches.csv` (five leagues). A player with no event
    has all counts at 0. Substitutions with `playerIn = 0` (unknown player) add no row:
    a few substitutions (count printed by `scripts/build_player_match.py`).
  - Key: (`matchId`, `playerId`), unique. Context columns: `teamId`, `competition`,
    `role` (`players.json` → `role.code2`, one of GK, DF, MD, FW).
  - Features: raw event counts only (int32, ≥ 0), each defined by an event or sub-event
    id from `eventid2name.csv` and/or a tag from `tags2name.csv`:

    | Column | Definition |
    |---|---|
    | `events` | all events of the player |
    | `passes` / `passes_accurate` | event 8 Pass / with tag 1801 accurate |
    | `crosses` / `crosses_accurate` | sub-event 80 Cross / with tag 1801 |
    | `smart_passes` | sub-event 86 Smart pass |
    | `key_passes` | tag 302 keyPass |
    | `assists` | tag 301 assist |
    | `shots` / `shots_accurate` | sub-events 100 Shot, 33 Free kick shot, 35 Penalty / with tag 1801 |
    | `duels` / `duels_won` | event 1 Duel / with tag 703 won |
    | `air_duels` / `air_duels_won` | sub-event 10 Air duel / with tag 703 |
    | `defending_duels` / `defending_duels_won` | sub-event 12 Ground defending duel / with tag 703 |
    | `sliding_tackles` | tag 1601 sliding_tackle |
    | `interceptions` | tag 1401 interception, any event |
    | `clearances` | sub-event 71 Clearance |
    | `dribbles` / `dribbles_won` | sub-event 11 Ground attacking duel with tag 503 take_on_l or 504 take_on_r / and tag 703 |
    | `touches` / `accelerations` | sub-event 72 Touch / sub-event 70 Acceleration |
    | `fouls` | event 2 Foul |
    | `yellow_cards` / `red_cards` | tag 1702 / tags 1701 red_card and 1703 second_yellow_card |
    | `offsides` | event 6 Offside |
    | `saves` | event 9 Save attempt (sub-events 90 and 91) |
    | `gk_exits` | event 4 Goalkeeper leaving line |
    | `events_final_third` | events whose first position has x ≥ 66.7 |

- **Alternatives rejected:**
  - Rows = players with at least one event only: drops players who played without
    touching the ball. Rows = `playerank.json` records only: lets the target decide which
    rows exist; T5 handles players without a score.
  - Rates, per-90 values and spatial shares in this table: they are features fitted or
    derived in M2 (T7); T4 stores numerators and denominators only.
  - Expected goals (xG): the Wyscout events have no xG field, and computing one would
    mean training a separate model, outside the scope of T4. Not used.
  - `shots_on_target`: the dictionary labels tag 1801 "Accurate", not "on target"; the
    column is named `shots_accurate` to match the source.
  - `fouls_suffered`: no tag in `tags2name.csv` describes it.
  - Dribbles counted on defending duels: tags 503 and 504 also appear on ground defending
    duels (the player being taken on); counting them would credit the defender.
- **Consequences:** `data/processed/player_match.parquet` holds keys, context and counts,
  without minutes, goals or target; T5 adds them. `roleCluster`, `minutesPlayed` and
  `goalScored` are never in this table.
- **Leakage check:** every column is computed from the events, line-ups and players
  files of the same match; nothing comes from `playerank.json`, from another match or from
  the split. No transformation is fitted here.
- **How to verify:** `uv run python scripts/build_player_match.py` prints the row count;
  `make check` runs `tests/test_player_match.py` on the unique key, column names and types,
  non-negative counts, "won/accurate ≤ total", a non-null `role` in {GK, DF, MD, FW},
  every `matchId` in `split_matches.csv` and two `teamId` per match.
- **Open points:** for defending duels, the
  "attacking team" perspective of x is assumed to be the player's own team: NOT VERIFIED.
  The substitutions with `playerIn = 0` affect the minutes recomputed in T5: the player who
  came on is unknown, so their minutes cannot be attributed from the line-up data.
- **Files:** `src/footrating/data/download.py`, `src/footrating/data/player_match.py`,
  `scripts/build_player_match.py`, `tests/test_player_match.py`, `data/README.md`.
