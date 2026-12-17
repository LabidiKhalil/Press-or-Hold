"""Coach weights: what counts in a call, and a recompute for custom weights.

What it does: shows which goals really carry weight (a goal that failed the robustness check is
shown but counts 0) and, for custom weights, re-runs the project's own `make_calls` on the SAVED
effects and bootstrap draws. No model is fitted; the weights are the coach's values.
Input: a weights dict {goal: weight}, `AppData`. Output: effective weights, a decisions table.
"""

import pandas as pd

from src.app.adapter import load_boot
from src.app.contract import AppData
from src.models.calls import make_calls, usable_presets


def profile_weights(data: AppData, profile: str) -> dict[str, float]:
    return dict(data.settings["presets"].get(profile, {}))


def effective(data: AppData, weights: dict[str, float]) -> dict[str, float]:
    """Relative weight each goal really gets in a call (0 for goals that failed the robustness check)."""
    kept = {g: w for g, w in weights.items() if data.robust_goals.get(g, False) and w > 0}
    total = sum(kept.values())
    return {g: (kept.get(g, 0.0) / total if total else 0.0) for g in weights}


def custom_decisions(data: AppData, weights: dict[str, float], min_edge: float) -> pd.DataFrame | None:
    """Calls for custom weights, from the saved effects. None if the bootstrap draws are not available."""
    boot = load_boot(data)
    presets = usable_presets({"Custom": weights}, [g for g, ok in data.robust_goals.items() if ok])
    if boot is None or not presets:
        return None
    rules = {**data.settings["calls"], "min_edge": min_edge}
    return make_calls(data.effects, boot, presets, rules)


def decisions_for(data: AppData, profile: str, weights: dict[str, float], min_edge: float) -> pd.DataFrame | None:
    """Saved calls for a preset, or a recompute for the 'Custom' profile."""
    if profile == "Custom":
        return custom_decisions(data, weights, min_edge)
    return data.decisions[data.decisions["preset"] == profile]
