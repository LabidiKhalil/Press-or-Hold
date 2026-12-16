"""Honesty checks: placebo, backup definitions, direction, and the after-turnover puzzle.

Input: the possession table, settings and the headline scores.
Output: plain dicts (saved as checks.json by scripts/run_checks.py).
"""

import numpy as np
import pandas as pd

from src.models.aipw import run_aipw
from src.models.effects import compute_effects


def ate_with_range(scores: pd.DataFrame, settings: dict) -> dict:
    """Average effect per goal over all kept rows, with a match-bootstrap 95% range."""
    effects, _ = compute_effects(scores, settings, names={})
    overall = effects[effects["level"] == "overall"].set_index("goal")
    out = {g: {k: float(overall.loc[g, k]) for k in ["effect", "lo", "hi", "sd"]} for g in overall.index}
    for row in out.values():
        row["effect_in_sd"] = row["effect"] / row["sd"] if row["sd"] > 0 else 0.0
    return out


def shuffle_within_match(table: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Placebo treatment: same share of presses per match, but handed out at random."""
    rng = np.random.default_rng(seed)
    fake = table.groupby("match_id")["pressed"].transform(lambda s: rng.permutation(s.to_numpy()))
    return table.assign(pressed=fake.astype(bool))


def placebo(table: pd.DataFrame, settings: dict) -> dict:
    """Refit everything on the shuffled treatment. Every effect should be about 0."""
    result = ate_with_range(run_aipw(shuffle_within_match(table, settings["seed"]), settings), settings)
    for row in result.values():
        row["ok"] = bool(row["lo"] <= 0 <= row["hi"] or abs(row["effect_in_sd"]) < 0.02)
    return result


def backups(table: pd.DataFrame, settings: dict) -> dict:
    """Same headline effects under other reasonable definitions. Each is a full refit."""
    runs = {"pressed_within_2s": {"treatment": "pressed_within_2s"},
            "pressed_excl_other": {"treatment": "pressed_excl_other"},
            "trim_0.10": {"trim": [0.10, 0.90]},
            # SkillCorner's phase labels cover a time window that can include what happened
            # AFTER the reception (possible leak). Show the effects without them.
            "no_phase_labels": {}}
    out = {}
    for name, kwargs in runs.items():
        used = settings
        if name == "no_phase_labels":
            f = settings["features"]
            drop = {"defending_phase", "organised_defense"}
            used = {**settings, "features": {**f, "categorical": [c for c in f["categorical"] if c not in drop]}}
        scores = run_aipw(table, used, **kwargs)
        if "treatment" in kwargs:  # count pressed / held by the definition actually used
            scores = scores.assign(pressed=scores[kwargs["treatment"]])
        out[name] = {"dropped": int((~scores["kept"]).sum()), "ate": ate_with_range(scores, settings)}
    return out


def turnover_split(scores: pd.DataFrame, settings: dict) -> list[dict]:
    """Regain effect after an interception/recovery, split by how chaotic the moment was."""
    turn = scores["start_type"].isin(["pass_interception", "recovery"])
    rows = []
    for column in ["start_type", "defending_phase"]:
        for value, group in scores[turn].groupby(column):
            kept = group[group["kept"]]
            arms = kept["pressed"].value_counts()
            if min(arms.get(True, 0), arms.get(False, 0)) < settings["calls"]["min_cases"]:
                continue                                   # same 30-per-arm rule as the calls
            ate = ate_with_range(group, settings)["regain_5s"]
            rows.append({"split": column, "value": value, "n": len(kept),
                         "n_held": int((~kept["pressed"]).sum()), **ate})
    return rows


def timing(table: pd.DataFrame, settings: dict) -> dict:
    """WARNING SIGN: a press is logged DURING the possession, so long possessions have more
    time to be pressed. A quick one-touch pass is often 'held' simply because nobody arrived."""
    seconds = (table["frame_end"] - table["frame_start"]) / settings["frames_per_second"]
    out = {}
    for name, mask in [("pressed", table["pressed"]), ("held", ~table["pressed"])]:
        out[name] = {"median_seconds": float(seconds[mask].median()),
                     "share_under_1s": float((seconds[mask] < 1).mean()),
                     "share_over_5s": float((seconds[mask] > 5).mean())}
    return out
