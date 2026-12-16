"""Tests for the possession table: outcome logic, leakage guard, schema.

Small hand-made examples check the logic. The last test checks the real
table if it has been built (it is skipped otherwise).
"""

from pathlib import Path

import pandas as pd
import pytest

from src.config import load_settings, resolve
from src.features.outcomes import add_outcomes
from src.features.table import (ID_COLUMNS, OUTCOME_COLUMNS, TREATMENT_COLUMNS,
                               check_no_banned, feature_columns)

SETTINGS = load_settings()


def _poss(rows):
    """rows: (team_id, frame_start, end_type, pass_direction)"""
    return pd.DataFrame([
        {"match_id": 1, "period": 1, "team_id": t, "frame_start": f, "frame_end": f + 5, "end_type": e,
         "pass_direction": d, "possession_epv_delta_for": 0.0, "pass_range": None,
         "channel_end": "center", "passing_option_ease_end": None, "player_targeted_dangerous": None}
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


def test_high_pass_is_not_a_feature():
    assert "high_pass" not in feature_columns(SETTINGS)
    assert "pass_range_received" in feature_columns(SETTINGS)


def test_banned_columns_are_rejected():
    with pytest.raises(ValueError):
        check_no_banned(["x", "overall_pressure_start"], SETTINGS)
    check_no_banned(feature_columns(SETTINGS), SETTINGS)  # the configured features are clean


TABLE = resolve("data/aggregates") / "possessions.parquet"


@pytest.mark.skipif(not TABLE.exists(), reason="run scripts/build_table.py first")
def test_built_table_matches_schema():
    t = pd.read_parquet(TABLE)
    expected = ID_COLUMNS + feature_columns(SETTINGS) + SETTINGS["features"]["phase_labels"] + TREATMENT_COLUMNS + OUTCOME_COLUMNS
    if "trk_nearest_def_id" in t.columns:
        expected += SETTINGS["features"]["tracking"] + ["trk_nearest_def_id"]
    assert list(t.columns) == expected
    assert t["match_id"].nunique() == 20
    assert not t["start_type"].isin(SETTINGS["excluded_start_types"]).any()
    assert t["pressed"].dtype == bool
    assert (t["x"].abs() <= 60).all() and (t["y"].abs() <= 40).all()
