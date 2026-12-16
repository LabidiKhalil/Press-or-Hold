"""Each of the four labels, and switching coach presets.

Input: hand-made bootstrap draws. Output: pass/fail.
"""

import numpy as np
import pandas as pd

from src.config import load_settings
from src.models.calls import label, load_presets, make_calls, usable_presets

C = load_settings()["calls"]


def test_each_label():
    assert label(0.05, 0.10, 50, 50, C) == "PRESS"
    assert label(-0.10, -0.05, 50, 50, C) == "HOLD"
    assert label(-0.01, 0.05, 50, 50, C) == "NO CLEAR EDGE"
    assert label(-0.20, 0.30, 50, 50, C) == "NOT ENOUGH EVIDENCE"   # too wide
    assert label(0.05, 0.10, 29, 500, C) == "NOT ENOUGH EVIDENCE"   # too few pressed
    assert label(0.05, 0.10, 500, 29, C) == "NOT ENOUGH EVIDENCE"   # too few held
    assert label(0.05, 0.90, 50, 50, C) == "PRESS"                  # wide but decisive
    assert label(np.nan, np.nan, 50, 50, C) == "NOT ENOUGH EVIDENCE"


def test_preset_switching_flips_the_call_and_respects_signs():
    # pressing raises regains (good) AND raises shots conceded (bad)
    effects = pd.DataFrame({"cell": "c", "level": "third", "goal": ["regain_5s", "shot_15s"],
                            "sign": [1, -1], "sd": [0.4, 0.25], "effect": [0.08, 0.05], "n_pressed": 100, "n_held": 100})
    boot = pd.DataFrame({"cell": "c", "b": range(200), "regain_5s": 0.08, "shot_15s": 0.05})
    presets = {"attack_ball": {"regain_5s": 1}, "safety": {"shot_15s": 1}}
    out = make_calls(effects, boot, presets, C).set_index("preset")
    assert out.loc["attack_ball", "label"] == "PRESS"
    assert out.loc["safety", "label"] == "HOLD"
    np.testing.assert_allclose(out.loc["safety", "score"], -0.2)


def test_presets_only_use_known_goals():
    presets = load_presets()
    assert set(presets) == {"Gegenpress", "Balanced", "Compact", "Stop-the-build-up"}
    for weights in presets.values():
        assert set(weights) <= set(load_settings()["goals"])


def test_weakest_goal_sets_the_evidence_and_players_get_no_label():
    effects = pd.DataFrame({"cell": ["c", "c", "p", "p"], "level": ["third", "third", "player", "player"],
                            "goal": ["regain_5s", "shot_15s"] * 2, "sign": [1, -1] * 2, "sd": [0.4, 0.25] * 2,
                            "effect": [0.08, -0.05] * 2, "n_pressed": [100, 20] * 2, "n_held": 100})
    boot = pd.DataFrame({"cell": ["c"] * 200 + ["p"] * 200, "b": list(range(200)) * 2,
                         "regain_5s": 0.08, "shot_15s": -0.05})
    out = make_calls(effects, boot, {"both": {"regain_5s": 1, "shot_15s": 1}}, C)
    assert out["cell"].tolist() == ["c"]
    assert out["n_pressed"].iloc[0] == 20 and out["label"].iloc[0] == "NOT ENOUGH EVIDENCE"


def test_only_robust_goals_keep_weight():
    presets = {"a": {"regain_5s": 2, "direct_win": 5}, "b": {"direct_win": 1}}
    assert usable_presets(presets, ["regain_5s"]) == {"a": {"regain_5s": 2}}
