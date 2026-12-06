"""T5 (M1): minutes and goals recomputed from the raw files, then the target join.

minutesPlayed and goalScored from playerank.json stay in quarantine (decision record 0004):
minutes come from line-ups, substitutions and red-card events; goals from goal events.
The quarantine columns are only read by `agreement`, a data check never fed to a model.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

KEYS = ["matchId", "playerId"]
GOAL, RED_CARD, SECOND_YELLOW = 101, 1701, 1703  # tags2name.csv
SHOT, FREE_KICK = 10, 3  # eventid2name.csv; tag 101 on other events (e.g. a save) is not a goal
PERIOD_START = {"1H": 0.0, "2H": 45.0}
FULL_TIME = 90.0


def _minute(events: pd.DataFrame) -> pd.Series:
    """Match minute of each event: eventSec of its period + 45 in the second half."""
    return events["matchPeriod"].map(PERIOD_START) + events["eventSec"] / 60


def _tagged(events: pd.DataFrame, tags: set[int]) -> pd.Series:
    return pd.Series(
        [bool(tags & {t["id"] for t in tg}) for tg in events["tags"]], index=events.index
    )


def goals(events: pd.DataFrame) -> pd.DataFrame:
    """Goals per (matchId, playerId): shot or free-kick events with tag 101. Own goals excluded."""
    is_goal = _tagged(events, {GOAL}) & events["eventId"].isin([SHOT, FREE_KICK])
    g = events[is_goal & (events["playerId"] != 0)]
    return g.groupby(KEYS).size().rename("goals").reset_index()


def minutes(matches: list[dict], events: pd.DataFrame) -> pd.DataFrame:
    """Minutes per (matchId, playerId) for starters and substitutes who came on.

    A player is on the pitch from kick-off (starter) or his substitution minute, until his
    substitution out, his red card, or full time, fixed at 90 (stoppage time is not
    counted, as in PlayeRank's minutesPlayed: decision record 0004). Substitutions with
    playerIn 0 give the playerOut his exit minute only.
    """
    events = events[events["matchPeriod"].isin(PERIOD_START)]
    minute = _minute(events)
    sent_off = _tagged(events, {RED_CARD, SECOND_YELLOW})
    red = (
        minute[sent_off]
        .groupby([events.loc[sent_off, "matchId"], events.loc[sent_off, "playerId"]])
        .min()
    )

    rows = []
    for m in matches:
        mid = m["wyId"]
        for team in m["teamsData"].values():
            subs = team["formation"].get("substitutions")
            subs = subs if isinstance(subs, list) else []
            on = {p["playerId"]: 0.0 for p in team["formation"]["lineup"]}
            on |= {s["playerIn"]: float(s["minute"]) for s in subs if s["playerIn"] != 0}
            off = {s["playerOut"]: float(s["minute"]) for s in subs}
            for p, start in on.items():
                stop = min(off.get(p, FULL_TIME), red.get((mid, p), FULL_TIME), FULL_TIME)
                rows.append((mid, p, max(0.0, stop - start)))
    return pd.DataFrame(rows, columns=[*KEYS, "minutes"])


def minutes_goals(raw_dir: Path, match_ids: set[int]) -> pd.DataFrame:
    """Minutes and goals for every player who played in match_ids, league by league."""
    parts = []
    for path in sorted(raw_dir.glob("matches_*.json")):
        name = path.stem.removeprefix("matches_")
        matches = [
            m for m in json.loads(path.read_text(encoding="utf-8")) if m["wyId"] in match_ids
        ]
        if not matches:
            continue
        events = pd.DataFrame(
            json.loads((raw_dir / f"events_{name}.json").read_text(encoding="utf-8"))
        )
        events = events[events["matchId"].isin(match_ids)]
        part = minutes(matches, events).merge(goals(events), on=KEYS, how="outer")
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def join_target(player_match: pd.DataFrame, mg: pd.DataFrame, playerank: pd.DataFrame):
    """Add minutes, goals and playerankScore; keep rows with a target.

    Returns (dataset, report): report holds the join counts written to results/.
    """
    df = player_match.merge(mg, on=KEYS, how="left")
    df["goals"] = df["goals"].fillna(0).astype("int32")
    target = playerank[[*KEYS, "playerankScore"]]
    in_split = target[target["matchId"].isin(set(player_match["matchId"]))]
    merged = df.merge(target, on=KEYS, how="left", indicator=True)
    found = in_split.merge(player_match[KEYS], on=KEYS, how="inner")
    report = {
        "player_match_rows": len(df),
        "rows_with_target": int((merged["_merge"] == "both").sum()),
        "rows_with_target_share": float((merged["_merge"] == "both").mean()),
        "playerank_rows_in_split_matches": len(in_split),
        "playerank_rows_found": len(found),
        "playerank_rows_found_share": len(found) / len(in_split) if len(in_split) else float("nan"),
        "rows_with_target_and_no_minutes": int(
            merged.loc[merged["_merge"] == "both", "minutes"].isna().sum()
        ),
    }
    dataset = merged[merged["_merge"] == "both"].drop(columns="_merge").reset_index(drop=True)
    return dataset, report


def agreement(dataset: pd.DataFrame, side_info: pd.DataFrame) -> dict[str, float]:
    """Data check only: share of rows where recomputed minutes (within 1) and goals match
    the quarantined minutesPlayed and goalScored. Never used as a feature."""
    s = dataset[[*KEYS, "minutes", "goals"]].merge(side_info, on=KEYS, how="inner")
    return {
        "minutes_within_1_share": float(((s["minutes"] - s["minutesPlayed"]).abs() <= 1).mean()),
        "goals_equal_share": float((s["goals"] == s["goalScored"]).mean()),
    }


def validate(dataset: pd.DataFrame) -> None:
    """Raise ValueError if the joined table breaks the schema of decision record 0004."""
    errors = []
    if dataset.duplicated(subset=KEYS).any():
        errors.append("duplicate (matchId, playerId) keys")
    if dataset["playerankScore"].isna().any():
        errors.append("missing playerankScore")
    if (dataset["minutes"].dropna() < 0).any() or (dataset["minutes"].dropna() > 130).any():
        errors.append("minutes outside [0, 130]")
    if (dataset["goals"] < 0).any():
        errors.append("negative goals")
    leaked = {"minutesPlayed", "goalScored", "roleCluster"} & set(dataset.columns)
    if leaked:
        errors.append(f"quarantined columns present: {sorted(leaked)}")
    if errors:
        raise ValueError("; ".join(errors))
