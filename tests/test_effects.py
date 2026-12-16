"""Cell means, match bootstrap and the responsible player.

Input: a hand-made scores table. Output: pass/fail.
"""

import numpy as np
import pandas as pd

from src.config import load_settings
from src.models.effects import cell_masks, compute_effects, responsible_player

S = {**load_settings(), "goals": {"regain_5s": 1, "shot_15s": -1}}


def _scores(n=400):
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "match_id": rng.integers(10, size=n), "third_dt": "middle_third",
        "received_from": "backward", "channel_dt": "center", "role": "CB", "start_type": "pass_reception",
        "trk_last_line_height": rng.uniform(10, 60, n), "treated": rng.random(n) < 0.7,
        "trk_nearest_def_id": rng.choice([1.0, 2.0], n), "kept": True,
        "regain_5s": rng.random(n) < 0.2, "shot_15s": rng.random(n) < 0.1,
        "psi_regain_5s": rng.normal(0.1, 1, n), "psi_shot_15s": rng.normal(0.05, 1, n),
    })


def test_effects_have_ranges_and_signed_benefit():
    effects, boot = compute_effects(_scores(), S, names={1: "A", 2: "B"})
    row = effects.query("level == 'overall' and goal == 'shot_15s'").iloc[0]
    assert row["lo"] < row["effect"] < row["hi"]
    assert row["benefit"] == -row["effect"] and row["benefit_lo"] == -row["hi"]
    assert set(boot.columns) == {"cell", "b", "regain_5s", "shot_15s"}
    assert boot["b"].nunique() == S["effects"]["bootstrap"]


def test_line_bands_and_responsible_player():
    s = _scores()
    masks = cell_masks(s, S, {1: "A", 2: "B"})
    bands = {m["line_band"]: mask.sum() for m, mask in masks
             if m["level"] == "trigger_x_line" and m["trigger"] == "back_pass"}
    assert set(bands) == {"low", "mid", "high"} and sum(bands.values()) == len(s)
    who = responsible_player(s)
    assert who.equals(s["trk_nearest_def_id"])          # one rule for both arms


def test_missing_outcome_rows_do_not_count_towards_the_minimum():
    s = _scores()
    s.loc[s.index[:100], "psi_shot_15s"] = float("nan")
    effects, _ = compute_effects(s, S, {}, overall_only=True)
    n = effects.set_index("goal")[["n_pressed", "n_held"]].sum(axis=1)
    assert n["regain_5s"] == 400 and n["shot_15s"] == 300
