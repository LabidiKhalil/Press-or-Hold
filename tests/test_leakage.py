"""Leakage guard: nothing post-decision or press-describing may reach a model.

Input: the settings and a tiny fake table. Output: pass/fail.
"""

import pandas as pd
import pytest

from src.config import load_settings
from src.features.table import ID_COLUMNS, OUTCOME_COLUMNS, TREATMENT_COLUMNS
from src.models.design import feature_list, make_X

S = load_settings()


def _table(extra=()):
    cols = S["features"]["numeric"] + S["features"]["categorical"] + S["features"]["team"]
    cols += S["features"]["tracking"] + S["features"]["phase_labels"] + list(extra)
    return pd.DataFrame({c: [1] for c in cols})


def test_features_never_overlap_treatment_outcomes_or_event_ids():
    features = set(feature_list(_table(), S, tracking=True))
    not_allowed = set(TREATMENT_COLUMNS) | set(OUTCOME_COLUMNS) | (set(ID_COLUMNS) - set(S["features"]["team"]))
    not_allowed |= {"high_pass", "trk_nearest_def_id", "defending_phase", "organised_defense"}
    assert not features & not_allowed
    assert not [f for f in features if f.startswith(tuple(S["banned_feature_prefixes"]))]


def test_banned_column_reaching_a_model_fails():
    bad = {**S, "features": {**S["features"], "numeric": ["x", "overall_pressure_end"]}}
    with pytest.raises(ValueError):
        make_X(_table(["overall_pressure_end"]), bad, tracking=False)


def test_tracking_features_are_optional():
    t = _table().drop(columns=S["features"]["tracking"])
    assert not [f for f in feature_list(t, S, tracking=True) if f.startswith("trk_")]
