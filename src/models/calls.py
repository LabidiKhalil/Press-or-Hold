"""Turns effects into coach calls: PRESS / HOLD / NO CLEAR EDGE / NOT ENOUGH EVIDENCE.

Input: the saved `effects` and `effects_boot` tables, coach presets, call thresholds.
Output: one row per preset x cell with a weighted score, its 95% range and a label.
No model is refitted here. The weights are the coach's values, not learned from data.
"""

import numpy as np
import pandas as pd
import yaml

from src.config import resolve


def load_presets(path: str = "configs/presets.yaml") -> dict:
    return yaml.safe_load(resolve(path).read_text(encoding="utf-8"))


def label(lo: float, hi: float, n_pressed: int, n_held: int, rules: dict) -> str:
    if min(n_pressed, n_held) < rules["min_cases"] or np.isnan(lo) or np.isnan(hi):
        return "NOT ENOUGH EVIDENCE"
    if lo > rules["min_edge"]:
        return "PRESS"
    if hi < -rules["min_edge"]:
        return "HOLD"
    return "NOT ENOUGH EVIDENCE" if hi - lo > rules["max_width"] else "NO CLEAR EDGE"


def make_calls(effects: pd.DataFrame, boot: pd.DataFrame, presets: dict, rules: dict) -> pd.DataFrame:
    """Score = weighted sum of signed effects, each in standard deviations of its outcome.

    It is computed inside every bootstrap draw, so the range keeps the fact that goals
    move together (adding up the separate ranges would be wrong).
    """
    goals = effects.drop_duplicates("goal").set_index("goal")
    scale = goals["sign"] / goals["sd"]              # sign: + is good for the defence
    meta_cols = [c for c in ["cell", "level", "third", "trigger", "line_band", "player_id",
                             "player_name", "n_pressed", "n_held"] if c in effects]
    meta = effects[meta_cols].drop_duplicates("cell").set_index("cell")
    rows = []
    for preset, weights in presets.items():
        w = pd.Series(weights, dtype=float)
        w = w / w.sum()
        parts = boot[w.index] * (w * scale[w.index])
        score = parts.sum(axis=1, min_count=len(w))  # a missing goal makes the draw missing
        q = score.groupby(boot["cell"]).quantile([0.025, 0.975]).unstack()
        point = effects[effects["goal"].isin(w.index)].copy()
        point["part"] = point["effect"] * point["goal"].map(w * scale[w.index])
        point = point.groupby("cell")["part"].sum(min_count=len(w))
        for cell, m in meta.iterrows():
            lo, hi = q.loc[cell, 0.025], q.loc[cell, 0.975]
            rows.append({"preset": preset, "cell": cell, **m.to_dict(), "score": point[cell],
                         "lo": lo, "hi": hi, "label": label(lo, hi, m["n_pressed"], m["n_held"], rules)})
    return pd.DataFrame(rows)
