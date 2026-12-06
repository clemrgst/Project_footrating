"""Player-match table built from SYNTHETIC raw files written to tmp_path (no real data)."""

import json

import pandas as pd
import pytest

from footrating.data.player_match import (
    COLUMNS,
    COUNTS,
    KEYS,
    build_player_match,
    unknown_substitutions,
    validate,
)

MATCH, OTHER_MATCH = 10, 99  # OTHER_MATCH is not in the split


def event(player, team, event_id, sub_id, tags=(), x=50, match=MATCH):
    return {
        "matchId": match, "playerId": player, "teamId": team, "eventId": event_id,
        "subEventId": sub_id, "tags": [{"id": t} for t in tags],
        "positions": [{"x": x, "y": 50}, {"x": x, "y": 50}],
    }  # fmt: skip


EVENTS = [
    event(1, 100, 8, 85, [1801], x=70),  # accurate simple pass, final third
    event(1, 100, 8, 80, [1802, 302]),  # inaccurate cross, key pass
    event(1, 100, 10, 100, [101, 1801], x=90),  # accurate shot, final third
    event(1, 100, 1, 11, [503, 703]),  # won take-on on an attacking duel: a dribble
    event(4, 200, 1, 12, [504, 701]),  # take-on tag on a defending duel: not a dribble
    event(4, 200, 9, 91, [1801], x=5),  # save
    event(2, 100, 2, 20, [1702]),  # foul with yellow card
    event(2, 100, 6, "", []),  # offside (empty sub-event id, as in the real files)
    event(0, 100, 5, 50, []),  # interruption, playerId 0: dropped
    event(1, 100, 8, 85, [1801], match=OTHER_MATCH),  # match outside the split: dropped
]


def team(team_id, lineup, subs):
    return {
        "teamId": team_id,
        "formation": {"lineup": [{"playerId": p} for p in lineup], "substitutions": subs},
    }


MATCHES = [
    {
        "wyId": MATCH,
        "teamsData": {
            "100": team(
                100,
                [1, 2],
                [
                    {"playerIn": 3, "playerOut": 2, "minute": 60},
                    {"playerIn": 0, "playerOut": 1, "minute": 80},  # unknown player: dropped
                ],
            ),
            "200": team(200, [4, 5], "null"),  # a string, as for a few real teams
        },
    },
    {"wyId": OTHER_MATCH, "teamsData": {"100": team(100, [1], [])}},
]
ROLES = {1: "FW", 2: "MD", 3: "DF", 4: "GK", 5: "DF"}


@pytest.fixture
def table(tmp_path):
    files = {
        "events_Testland.json": EVENTS,
        "matches_Testland.json": MATCHES,
        "players.json": [{"wyId": p, "role": {"code2": r}} for p, r in ROLES.items()],
    }
    for name, data in files.items():
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
    return build_player_match(tmp_path, [MATCH])


def row(df, player):
    return df[df["playerId"] == player].iloc[0]


def test_columns_types_and_unique_key(table):
    assert list(table.columns) == COLUMNS
    assert all(table[c].dtype == "int64" for c in ["matchId", "playerId", "teamId"])
    assert all(table[c].dtype == "int32" for c in COUNTS)
    assert isinstance(table["role"].dtype, pd.CategoricalDtype)
    assert not table.duplicated(subset=KEYS).any()
    validate(table, [MATCH])


def test_rows_are_union_of_events_and_lineups(table):
    # 3 comes on as a substitute and 5 starts: no events, but they played.
    assert table["matchId"].eq(MATCH).all()
    assert sorted(table["playerId"]) == [1, 2, 3, 4, 5]
    assert row(table, 4)["teamId"] == 200
    assert row(table, 1)["role"] == "FW"
    assert set(table["competition"]) == {"Testland"}


def test_unknown_substitutions_are_counted_and_printed(capsys, table):
    assert unknown_substitutions(MATCHES) == 1
    assert "playerIn 0 (unknown player) ignored: 1" in capsys.readouterr().out


def test_lineup_player_without_events_has_zero_counts(table):
    for player in [3, 5]:
        assert (row(table, player)[COUNTS] == 0).all()


def test_counts_by_hand(table):
    p1 = row(table, 1)[COUNTS].to_dict()
    expected = {"events": 4, "passes": 2, "passes_accurate": 1, "crosses": 1,
                "crosses_accurate": 0, "key_passes": 1, "shots": 1, "shots_accurate": 1,
                "duels": 1, "duels_won": 1, "dribbles": 1, "dribbles_won": 1,
                "events_final_third": 2}  # fmt: skip
    assert p1 == {c: expected.get(c, 0) for c in COUNTS}
    p2 = row(table, 2)
    assert (p2["events"], p2["fouls"], p2["yellow_cards"], p2["offsides"]) == (2, 1, 1, 1)


def test_take_on_on_defending_duel_is_not_a_dribble(table):
    p4 = row(table, 4)
    assert (p4["defending_duels"], p4["dribbles"], p4["saves"]) == (1, 0, 1)


def test_validate_rejects_duplicate_key(table):
    with pytest.raises(ValueError, match="duplicate"):
        validate(pd.concat([table, table.iloc[[0]]], ignore_index=True), [MATCH])


def test_validate_rejects_success_above_total(table):
    bad = table.copy()
    bad.loc[0, "passes_accurate"] = bad.loc[0, "passes"] + 1
    with pytest.raises(ValueError, match="passes_accurate > passes"):
        validate(bad, [MATCH])
