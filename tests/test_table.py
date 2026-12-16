"""Tests for the possession table: outcome logic, leakage guard, schema.

Small hand-made examples check the logic. The last test checks the real
table if it has been built (it is skipped otherwise).
"""

from pathlib import Path

import pandas as pd
import pytest

from src.config import load_settings, resolve
from src.features.outcomes import add_outcomes
from src.features.table import (EVENT_COLUMNS, ID_COLUMNS, OUTCOME_COLUMNS, TREATMENT_COLUMNS,
                               add_status, check_no_banned, press_status)
from src.models.design import analysis_rows, feature_list

SETTINGS = load_settings()


def _poss(rows):
    """rows: (team_id, frame_start, end_type, pass_direction)"""
    return pd.DataFrame([
        {"match_id": 1, "period": 1, "team_id": t, "frame_start": f, "frame_end": f + 5, "end_type": e,
         "pass_direction": d, "possession_epv_delta_for": 0.0, "pass_range": None,
         "channel_end": "center", "passing_option_ease_end": None, "player_targeted_dangerous": None,
         "game_interruption_after": None, "x_start": 0.0, "x_end": 0.0}
        for t, f, e, d in rows
    ])


def test_regain_within_5_seconds():
    # team A receives at frame 0, team B gets the ball at frame 40 (4 s) -> regain
    out = add_outcomes(_poss([("A", 0, "possession_loss", None), ("B", 40, "pass", "forward")]), SETTINGS)
    assert bool(out.loc[0, "regain_5s"]) is True


def test_no_regain_after_5_seconds():
    # team B only gets the ball at frame 80 (8 s) -> no regain
    out = add_outcomes(_poss([("A", 0, "pass", "forward"), ("A", 30, "pass", "forward"),
                              ("B", 80, "pass", "forward")]), SETTINGS)
    assert bool(out.loc[0, "regain_5s"]) is False


def test_shot_counts_only_before_defenders_regain():
    # A shoots at frame 100 (10 s) with no B possession in between -> shot within 15 s
    out = add_outcomes(_poss([("A", 0, "pass", "forward"), ("A", 100, "shot", None)]), SETTINGS)
    assert bool(out.loc[0, "shot_15s"]) is True
    # starts at 14 s but the shot itself (frame_end) comes after 15 s -> does not count
    late = _poss([("A", 0, "pass", "forward"), ("A", 140, "shot", None)])
    late.loc[1, "frame_end"] = 180
    assert bool(add_outcomes(late, SETTINGS).loc[0, "shot_15s"]) is False
    # B wins the ball at frame 50, A shoots again at 100 -> not credited to the first possession
    out = add_outcomes(_poss([("A", 0, "possession_loss", None), ("B", 50, "possession_loss", None),
                              ("A", 100, "shot", None)]), SETTINGS)
    assert bool(out.loc[0, "shot_15s"]) is False


def test_forced_backward():
    out = add_outcomes(_poss([("A", 0, "pass", "backward"), ("A", 10, "pass", "forward")]), SETTINGS)
    assert out["forced_backward"].tolist() == [True, False]


def test_coach_goal_columns():
    df = _poss([("A", 0, "possession_loss", None), ("A", 10, "pass", "forward")])
    df["pass_range"] = [None, "long"]
    df["channel_end"] = ["wide_left", "center"]
    df["passing_option_ease_end"] = ["very_hard", None]
    df["player_targeted_dangerous"] = [None, True]
    out = add_outcomes(df, SETTINGS)
    assert out["loses_ball"].tolist() == [True, False]
    assert out["forced_back_or_long"].tolist() == [False, True]
    assert out["pushed_wide"].tolist() == [True, False]
    assert out["options_tight_end"].iloc[0] == 1.0 and pd.isna(out["options_tight_end"].iloc[1])
    assert out["dangerous_pass"].tolist() == [False, True]


def test_regain_curve_stops_at_the_next_stoppage():
    # A kicks it out at 2 s (throw-in for B); B restarts at 3 s: not a regain
    df = _poss([("A", 0, "pass", "forward"), ("B", 30, "pass", "forward")])
    df.loc[0, "game_interruption_after"] = "throw_in_against"
    out = add_outcomes(df, SETTINGS)
    assert not out.loc[0, ["regain_2s", "regain_5s", "regain_20s"]].any()
    # same timing in open play: B wins it at 3 s -> regain within 5 s but not within 2 s
    out = add_outcomes(_poss([("A", 0, "possession_loss", None), ("B", 30, "pass", "forward")]), SETTINGS)
    assert out.loc[0, ["regain_5s", "regain_10s"]].all() and not out.loc[0, "regain_2s"]


def test_ladder_states_are_exclusive():
    # A keeps the ball and moves it 12 m forward within 15 s -> advanced
    df = _poss([("A", 0, "pass", "forward"), ("A", 50, "pass", "forward"), ("B", 400, "pass", None)])
    df["x_end"] = [3.0, 12.0, 0.0]
    out = add_outcomes(df, SETTINGS)
    assert out.loc[0, "ladder_advanced"] and not out.loc[0, "ladder_contained"]
    # B wins it at 8 s -> regained 5-15 s
    out = add_outcomes(_poss([("A", 0, "pass", "forward"), ("B", 80, "pass", None)]), SETTINGS)
    assert out.loc[0, "ladder_regain_5_15s"]
    states = ["regain_5s", "ladder_regain_5_15s", "ladder_contained", "ladder_advanced"]
    assert (out[states].sum(axis=1) == 1).all()


def test_press_status_uses_only_when_the_press_starts():
    # decision at frame 100, reception at 110, window 1 s = 10 frames
    assert press_status([], 100, 110, 10) == "held"
    assert press_status([95], 100, 110, 10) == "already"
    assert press_status([105, 300], 100, 110, 10) == "pressed"
    assert press_status([125], 100, 110, 10) == "late"


def test_tackle_artefact_is_removed_by_the_window_rule():
    """A defender already tackling at the decision time, and one arriving long after the
    reception, both win the ball. Neither may count as a 'press after the pass'."""
    df = pd.DataFrame({"match_id": 1, "event_id": ["a", "b", "c"], "frame_start": [110, 210, 310],
                       "decision_frame": [100, 200, 300]})
    eng = pd.DataFrame({"match_id": 1, "poss_event_id": ["a", "b", "c"], "frame_start": [90, 260, 305],
                        "event_subtype": "pressure", "end_type": "direct_regain"})
    out = add_status(df, eng, SETTINGS)
    assert out["status_main"].tolist() == ["already", "late", "pressed"]
    table = out.assign(trk_x=0.0)
    kept = analysis_rows(table, SETTINGS, late_as_held=False)
    assert kept["event_id"].tolist() == ["c"]                       # the two artefacts are gone
    assert analysis_rows(table, SETTINGS, late_as_held=True)["treated"].tolist() == [False, True]


def test_reception_time_columns_are_not_inputs():
    reg = SETTINGS["features"]["registry"]
    for col in ["x", "y", "third", "channel", "n_defenders_goal_side", "last_line_height",
                "pass_distance_received", "defending_phase", "organised_defense", "high_pass"]:
        assert col not in feature_list(SETTINGS)
        assert col == "high_pass" or reg[col]["measured_at"] in ("reception", "after")


def test_banned_columns_are_rejected():
    with pytest.raises(ValueError):
        check_no_banned(["x", "overall_pressure_start"], SETTINGS)
    check_no_banned(feature_list(SETTINGS), SETTINGS)  # the configured inputs are clean


TABLE = resolve("data/aggregates") / "possessions.parquet"


@pytest.mark.skipif(not TABLE.exists(), reason="run scripts/build_table.py first")
def test_built_table_matches_schema():
    t = pd.read_parquet(TABLE)
    status = [f"status_{d}" for d in SETTINGS["treatment"]["definitions"]]
    assert list(t.columns)[:len(ID_COLUMNS) + len(EVENT_COLUMNS)] == ID_COLUMNS + EVENT_COLUMNS
    assert set(TREATMENT_COLUMNS + status + OUTCOME_COLUMNS + feature_list(SETTINGS)) <= set(t.columns)
    assert set(t["status_main"]) == {"already", "pressed", "late", "held"}
    assert (t["decision_frame"] < t["frame_start"]).all()
    assert t["match_id"].nunique() == 20
    assert not t["start_type"].isin(SETTINGS["excluded_start_types"]).any()
    assert t["pressed"].dtype == bool
    assert (t["x"].abs() <= 60).all() and (t["y"].abs() <= 40).all()
    ladder = ["regain_5s", "ladder_regain_5_15s", "ladder_contained", "ladder_advanced"]
    assert (t[ladder].sum(axis=1) == 1).all()


def test_decision_frame_recent_and_fallback():
    from src.features.clock import decision_frames
    poss = pd.DataFrame({"frame_start": [0, 50, 200], "frame_end": [40, 100, 230]})
    # second: previous ended 1 s before -> its end; third: gap 10 s -> reception - 0.5 s
    out = decision_frames(poss, SETTINGS)
    assert out["decision_frame"].tolist() == [-5, 40, 195]
    assert out["decision_fallback"].tolist() == [True, False, True]
