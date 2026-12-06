"""Minutes, goals and target join (T5) on SYNTHETIC raw data (no real files)."""

import pandas as pd
import pytest

from footrating.data.dataset import agreement, goals, join_target, minutes, validate

M = 10


def ev(player, event_id, tags=(), period="2H", sec=600.0, match=M):
    return {
        "matchId": match, "playerId": player, "eventId": event_id,
        "tags": [{"id": t} for t in tags], "matchPeriod": period, "eventSec": sec,
    }  # fmt: skip


EVENTS = pd.DataFrame(
    [
        ev(1, 10, [101, 1801], "1H", 1200),  # goal (shot) by 1 at minute 20
        ev(1, 3, [101], "2H", 300),  # free-kick goal by 1
        ev(4, 9, [101]),  # goalkeeper save event tagged 101: not a goal
        ev(2, 8, [102]),  # own goal tag: not counted
        ev(5, 2, [1701], "2H", 1800),  # red card for 5 at minute 45 + 30 = 75
        ev(6, 8, [], "2H", 2880),  # event in stoppage time (minute 93): full time stays 90
    ]
)

MATCHES = [
    {
        "wyId": M,
        "teamsData": {
            "100": {
                "formation": {
                    "lineup": [{"playerId": 1}, {"playerId": 2}],
                    "substitutions": [
                        {"playerIn": 3, "playerOut": 2, "minute": 60},
                        {"playerIn": 0, "playerOut": 1, "minute": 80},
                    ],
                }
            },
            "200": {
                "formation": {
                    "lineup": [{"playerId": 4}, {"playerId": 5}, {"playerId": 6}],
                    "substitutions": "null",
                }
            },
        },
    }
]


def test_minutes_from_lineups_substitutions_and_red_cards():
    got = minutes(MATCHES, EVENTS).set_index("playerId")["minutes"].to_dict()
    # 1 off at 80; 2 off at 60; 3 on at 60 until 90; 4 and 6 full 90; 5 sent off at 75
    assert got == pytest.approx({1: 80, 2: 60, 3: 30, 4: 90, 5: 75, 6: 90})


def test_stoppage_time_is_not_counted():
    team = {
        "formation": {
            "lineup": [{"playerId": 1}],
            "substitutions": [{"playerIn": 3, "playerOut": 1, "minute": 92}],
        }
    }
    got = minutes([{"wyId": M, "teamsData": {"100": team}}], EVENTS)
    # off at 92 counts as 90; on at 92 plays 0
    assert got.set_index("playerId")["minutes"].to_dict() == pytest.approx({1: 90, 3: 0})


def test_goals_count_shots_and_free_kicks_only():
    assert goals(EVENTS).set_index("playerId")["goals"].to_dict() == {1: 2}


def test_join_keeps_rows_with_target_and_reports_rates():
    pm = pd.DataFrame({"matchId": [M] * 3, "playerId": [1, 2, 3]})
    mg = minutes(MATCHES, EVENTS).merge(goals(EVENTS), on=["matchId", "playerId"], how="outer")
    target = pd.DataFrame(
        {"matchId": [M, M, M, 99], "playerId": [1, 2, 7, 1], "playerankScore": [0.1, 0.0, 0.2, 0.3]}
    )
    data, report = join_target(pm, mg, target)
    assert data["playerId"].tolist() == [1, 2]
    assert data["goals"].tolist() == [2, 0]
    assert report["rows_with_target_share"] == pytest.approx(2 / 3)
    # player 7 of match 10 has a score but no row; match 99 is not in the table
    assert report["playerank_rows_found_share"] == pytest.approx(2 / 3)
    validate(data)


def test_validate_rejects_quarantined_columns():
    data = pd.DataFrame(
        {"matchId": [M], "playerId": [1], "minutes": [90.0], "goals": [0],
         "playerankScore": [0.1], "minutesPlayed": [90]}
    )  # fmt: skip
    with pytest.raises(ValueError, match="quarantined"):
        validate(data)


def test_agreement_with_quarantine_table():
    data = pd.DataFrame(
        {"matchId": [M, M], "playerId": [1, 2], "minutes": [80.4, 60.0], "goals": [2, 0]}
    )
    side = pd.DataFrame(
        {"matchId": [M, M], "playerId": [1, 2], "minutesPlayed": [80, 63], "goalScored": [2, 0]}
    )
    assert agreement(data, side) == {"minutes_within_1_share": 0.5, "goals_equal_share": 1.0}
