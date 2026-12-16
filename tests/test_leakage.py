"""Leakage guard: nothing measured after the decision time, or describing the press, reaches a model.

Input: the settings and tiny fake tables. Output: pass/fail.
"""

import pandas as pd
import pytest

from src.config import load_settings
from src.features.table import ID_COLUMNS, OUTCOME_COLUMNS, TREATMENT_COLUMNS
from src.models.audit import leak_scan
from src.models.design import feature_list, make_X
from tests.synth import make_settings, make_table

S = load_settings()


def test_every_input_is_registered_and_measured_in_time():
    reg = S["features"]["registry"]
    for f in feature_list(S):
        assert reg[f]["measured_at"] in S["features"]["allowed_measured_at"], f


def test_inputs_never_overlap_treatment_outcomes_or_event_ids():
    features = set(feature_list(S))
    not_allowed = set(TREATMENT_COLUMNS) | set(OUTCOME_COLUMNS) | set(ID_COLUMNS) - {"attacking_team_id",
                                                                                       "defending_team_id"}
    assert not features & (not_allowed | {"trk_nearest_def_id", "treated", "status_main"})
    assert not [f for f in features if f.startswith(tuple(S["banned_feature_prefixes"]))]


def test_injected_post_treatment_feature_is_caught():
    t = make_table(n=50).assign(regain_after=1.0, mystery=1.0)
    s = make_settings(S)
    late = {**s["features"], "inputs": {"events": ["x", "regain_after"], "tracking": [], "shape": []},
            "registry": {**s["features"]["registry"],
                         "regain_after": {"source": "events", "measured_at": "reception", "type": "numeric"}}}
    with pytest.raises(ValueError, match="after the decision"):
        make_X(t, {**s, "features": late})
    unregistered = {**s["features"], "inputs": {"events": ["x", "mystery"], "tracking": [], "shape": []}}
    with pytest.raises(ValueError, match="not registered"):
        make_X(t, {**s, "features": unregistered})


def test_banned_column_reaching_a_model_fails():
    s = make_settings(S)
    bad = {**s["features"], "inputs": {"events": ["overall_pressure_end"], "tracking": [], "shape": []}}
    with pytest.raises(ValueError, match="Banned"):
        make_X(pd.DataFrame({"overall_pressure_end": [1.0]}), {**s, "features": bad})


def test_leak_scan_flags_a_copy_of_the_outcome():
    t = make_table(n=1000)
    s = make_settings(S)
    t["copy"] = t["regain_5s"].astype(float)
    reg = {**s["features"]["registry"], "copy": {"source": "x", "measured_at": "release", "type": "numeric"}}
    s = {**s, "features": {**s["features"], "inputs": {"events": ["x", "copy"], "tracking": [], "shape": []},
                           "registry": reg}}
    scan = leak_scan(t, s).set_index(["feature", "other"])
    assert scan.loc[("copy", "regain_5s"), "flag"] and not scan.loc[("x", "regain_5s"), "flag"]
