"""Tests for the possession table: outcome logic, leakage guard, schema.

Small hand-made examples check the logic. The last test checks the real
table if it has been built (it is skipped otherwise).
"""

from pathlib import Path

import pandas as pd
import pytest

from pressorhold.config import load_settings, resolve
from pressorhold.outcomes import add_outcomes
from pressorhold.table import (ID_COLUMNS, OUTCOME_COLUMNS, TREATMENT_COLUMNS,
                               check_no_banned, feature_columns)

SETTINGS = load_settings()


def _poss(rows):
    """rows: (team_id, frame_start, end_type, pass_direction)"""
    return pd.DataFrame([
        {"match_id": 1, "period": 1, "team_id": t, "frame_start": f, "end_type": e,
         "pass_direction": d, "possession_epv_delta_for": 0.0}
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
    # B wins the ball at frame 50, A shoots again at 100 -> not credited to the first possession
    out = add_outcomes(_poss([("A", 0, "possession_loss", None), ("B", 50, "possession_loss", None),
                              ("A", 100, "shot", None)]), SETTINGS)
    assert bool(out.loc[0, "shot_15s"]) is False


def test_forced_backward():
    out = add_outcomes(_poss([("A", 0, "pass", "backward"), ("A", 10, "pass", "forward")]), SETTINGS)
    assert out["forced_backward"].tolist() == [True, False]


def test_banned_columns_are_rejected():
    with pytest.raises(ValueError):
        check_no_banned(["x", "overall_pressure_start"], SETTINGS)
    check_no_banned(feature_columns(SETTINGS), SETTINGS)  # the configured features are clean


TABLE = resolve("artifacts") / "possessions.parquet"


@pytest.mark.skipif(not TABLE.exists(), reason="run scripts/build_table.py first")
def test_built_table_matches_schema():
    t = pd.read_parquet(TABLE)
    expected = ID_COLUMNS + feature_columns(SETTINGS) + TREATMENT_COLUMNS + OUTCOME_COLUMNS
    assert list(t.columns) == expected
    assert t["match_id"].nunique() == 20
    assert not t["start_type"].isin(SETTINGS["excluded_start_types"]).any()
    assert t["pressed"].dtype == bool
    assert (t["x"].abs() <= 60).all() and (t["y"].abs() <= 40).all()
