"""Player-match table: one row per (matchId, playerId), with raw event counts (T4).

Rows, columns and definitions: docs/decisions/0003-player-match-table.md. Event and tag ids
come from the official dictionaries eventid2name.csv and tags2name.csv. Minutes, goals and
the target are added by T5, not here.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

KEYS = ["matchId", "playerId"]
CONTEXT = ["teamId", "competition", "role"]
ROLES = ["GK", "DF", "MD", "FW"]

# Tags used below (tags2name.csv).
ACCURATE, KEY_PASS, ASSIST, WON = 1801, 302, 301, 703
SLIDING_TACKLE, INTERCEPTION = 1601, 1401
TAKE_ON_LEFT, TAKE_ON_RIGHT = 503, 504
RED_CARD, YELLOW_CARD, SECOND_YELLOW = 1701, 1702, 1703
TAGS = [ACCURATE, KEY_PASS, ASSIST, WON, SLIDING_TACKLE, INTERCEPTION, TAKE_ON_LEFT,
        TAKE_ON_RIGHT, RED_CARD, YELLOW_CARD, SECOND_YELLOW]  # fmt: skip

FINAL_THIRD_X = 66.7  # x = % of the pitch towards the opponent's goal (data paper)

COUNTS = [
    "events", "passes", "passes_accurate", "crosses", "crosses_accurate", "smart_passes",
    "key_passes", "assists", "shots", "shots_accurate", "duels", "duels_won", "air_duels",
    "air_duels_won", "defending_duels", "defending_duels_won", "sliding_tackles",
    "interceptions", "clearances", "dribbles", "dribbles_won", "touches", "accelerations",
    "fouls", "yellow_cards", "red_cards", "offsides", "saves", "gk_exits",
    "events_final_third",
]  # fmt: skip
COLUMNS = [*KEYS, *CONTEXT, *COUNTS]

# (successful count, total count) pairs: successful <= total on every row.
PAIRS = [
    ("passes_accurate", "passes"), ("crosses_accurate", "crosses"),
    ("shots_accurate", "shots"), ("duels_won", "duels"), ("air_duels_won", "air_duels"),
    ("defending_duels_won", "defending_duels"), ("dribbles_won", "dribbles"),
]  # fmt: skip


def _indicators(events: pd.DataFrame) -> pd.DataFrame:
    """One boolean column per count, one row per event (fiche 0003, Choice)."""
    tag_sets = [{t["id"] for t in tags} for tags in events["tags"]]
    tag = {t: pd.Series([t in s for s in tag_sets], index=events.index) for t in TAGS}
    ev = events["eventId"]
    sub = pd.to_numeric(events["subEventId"], errors="coerce")
    first_x = pd.Series([p[0]["x"] if p else -1 for p in events["positions"]], index=events.index)

    passes = ev == 8
    crosses = sub == 80
    shots = sub.isin([100, 33, 35])
    duels = ev == 1
    air, defending = sub == 10, sub == 12
    dribbles = (sub == 11) & (tag[TAKE_ON_LEFT] | tag[TAKE_ON_RIGHT])
    acc, won = tag[ACCURATE], tag[WON]
    return pd.DataFrame(
        {
            "events": True,
            "passes": passes,
            "passes_accurate": passes & acc,
            "crosses": crosses,
            "crosses_accurate": crosses & acc,
            "smart_passes": sub == 86,
            "key_passes": tag[KEY_PASS],
            "assists": tag[ASSIST],
            "shots": shots,
            "shots_accurate": shots & acc,
            "duels": duels,
            "duels_won": duels & won,
            "air_duels": air,
            "air_duels_won": air & won,
            "defending_duels": defending,
            "defending_duels_won": defending & won,
            "sliding_tackles": tag[SLIDING_TACKLE],
            "interceptions": tag[INTERCEPTION],
            "clearances": sub == 71,
            "dribbles": dribbles,
            "dribbles_won": dribbles & won,
            "touches": sub == 72,
            "accelerations": sub == 70,
            "fouls": ev == 2,
            "yellow_cards": tag[YELLOW_CARD],
            "red_cards": tag[RED_CARD] | tag[SECOND_YELLOW],
            "offsides": ev == 6,
            "saves": ev == 9,
            "gk_exits": ev == 4,
            "events_final_third": first_x >= FINAL_THIRD_X,
        },
        index=events.index,
    )


def count_events(events: pd.DataFrame) -> pd.DataFrame:
    """Sum the indicators per (matchId, playerId, teamId); events with playerId 0 are dropped."""
    events = events[events["playerId"] != 0]
    ind = _indicators(events)
    ind[[*KEYS, "teamId"]] = events[[*KEYS, "teamId"]]
    return ind.groupby([*KEYS, "teamId"], as_index=False)[COUNTS].sum()


def _substitutions(team: dict) -> list[dict]:
    """A few teams have a string instead of a list: no substitution recorded."""
    subs = team["formation"].get("substitutions")
    return subs if isinstance(subs, list) else []


def unknown_substitutions(matches: list[dict]) -> int:
    """Number of substitutions whose playerIn is 0 (unknown player)."""
    return sum(
        s["playerIn"] == 0
        for m in matches
        for team in m["teamsData"].values()
        for s in _substitutions(team)
    )


def lineup_keys(matches: list[dict]) -> pd.DataFrame:
    """(matchId, playerId, teamId) of starters and substitutes who came on.

    Substitutions with playerIn 0 (unknown player) add no row.
    """
    rows = []
    for m in matches:
        for team in m["teamsData"].values():
            players = [p["playerId"] for p in team["formation"]["lineup"]]
            players += [s["playerIn"] for s in _substitutions(team) if s["playerIn"] != 0]
            rows += [(m["wyId"], p, team["teamId"]) for p in players]
    return pd.DataFrame(rows, columns=[*KEYS, "teamId"])


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_player_match(raw_dir: Path, match_ids: Iterable[int]) -> pd.DataFrame:
    """Union of event players and line-up players over match_ids, with counts and context."""
    match_ids = set(match_ids)
    parts, competition, n_unknown = [], {}, 0
    for path in sorted(raw_dir.glob("matches_*.json")):
        name = path.stem.removeprefix("matches_")
        matches = [m for m in _read(path) if m["wyId"] in match_ids]
        if not matches:
            continue
        competition.update({m["wyId"]: name for m in matches})
        n_unknown += unknown_substitutions(matches)
        events = pd.DataFrame(_read(raw_dir / f"events_{name}.json"))
        counts = count_events(events[events["matchId"].isin(match_ids)])
        keys = pd.concat([counts[[*KEYS, "teamId"]], lineup_keys(matches)]).drop_duplicates()
        parts.append(keys.merge(counts, on=[*KEYS, "teamId"], how="left"))

    print(f"substitutions with playerIn 0 (unknown player) ignored: {n_unknown}")
    df = pd.concat(parts, ignore_index=True)
    df[COUNTS] = df[COUNTS].fillna(0).astype("int32")
    df[["matchId", "playerId", "teamId"]] = df[["matchId", "playerId", "teamId"]].astype("int64")
    role = {p["wyId"]: p["role"]["code2"] for p in _read(raw_dir / "players.json")}
    df["competition"] = df["matchId"].map(competition).astype("category")
    df["role"] = pd.Categorical(df["playerId"].map(role), categories=ROLES)
    return df[COLUMNS].sort_values(KEYS, ignore_index=True)


def validate(df: pd.DataFrame, match_ids: Iterable[int]) -> None:
    """Raise ValueError if the table breaks the schema of decision record 0003."""
    errors = []
    if list(df.columns) != COLUMNS:
        errors.append(f"columns differ from COLUMNS: {list(df.columns)}")
    else:
        for col in ["matchId", "playerId", "teamId"]:
            if df[col].dtype != "int64":
                errors.append(f"{col} is {df[col].dtype}, expected int64")
        for col in ["competition", "role"]:
            if not isinstance(df[col].dtype, pd.CategoricalDtype):
                errors.append(f"{col} is {df[col].dtype}, expected category")
        bad_types = [c for c in COUNTS if df[c].dtype != "int32"]
        if bad_types:
            errors.append(f"counts not int32: {bad_types}")
        n_dup = int(df.duplicated(subset=KEYS).sum())
        if n_dup:
            errors.append(f"{n_dup} duplicate (matchId, playerId) keys")
        if (df["playerId"] <= 0).any():
            errors.append("playerId <= 0")
        negative = [c for c in COUNTS if (df[c] < 0).any()]
        if negative:
            errors.append(f"negative counts: {negative}")
        for part, total in PAIRS:
            n = int((df[part] > df[total]).sum())
            if n:
                errors.append(f"{part} > {total} on {n} rows")
        n_role = int((~df["role"].isin(ROLES)).sum())
        if n_role:
            errors.append(f"role missing or outside {ROLES} on {n_role} rows")
        outside = set(df["matchId"]) - set(match_ids)
        if outside:
            errors.append(f"{len(outside)} matchId not in the split")
        n_teams = df.groupby("matchId")["teamId"].nunique()
        if (n_teams != 2).any():
            errors.append(f"{int((n_teams != 2).sum())} matches without exactly 2 teamId")
    if errors:
        raise ValueError("; ".join(errors))
