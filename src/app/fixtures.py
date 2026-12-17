"""Dummy tables that match the saved-output schema (docs/data_schema.md).

What it does: builds invented situations, effects and bootstrap draws, then runs the project's own
`make_calls` on them, so `decisions` has exactly the saved layout. NOTHING here is a finding.
Input: the project settings, presets, the list of goals allowed to carry weight, the call rules.
Output: the tables an `AppData` needs, with `status="sample"`.
"""

import numpy as np
import pandas as pd

from src.app.contract import AppData
from src.app.situations import add_tags
from src.models.calls import make_calls, usable_presets

TEAMS = {1: "Sample FC", 2: "Example United", 3: "Demo City"}
MATCHES = [(9000001, 1, 2, "2025-01-10"), (9000002, 3, 1, "2025-01-17")]
THIRDS = ["attacking_third", "middle_third", "defensive_third"]
BASE = {"forced_loss_indirect": 0.03, "forced_back_or_long": 0.05, "ladder_advanced": -0.02, "pushed_wide": 0.01}


def _cells(triggers: list[str]) -> list[dict]:
    cells = [{"level": "overall", "cell": "overall"}]
    cells += [{"level": "third", "cell": f"third|{t}", "third": t} for t in THIRDS]
    cells += [{"level": "trigger", "cell": f"trigger|{g}", "trigger": g} for g in triggers]
    cells += [{"level": "third_x_trigger", "cell": f"third_x_trigger|{t}|{g}", "third": t, "trigger": g}
              for t in THIRDS for g in triggers]
    cells += [{"level": "trigger_x_line", "cell": f"trigger_x_line|{g}|{b}", "trigger": g, "line_band": b}
              for g in triggers for b in ["low", "mid", "high"]]
    return cells


def _effects(S: dict, rng: np.random.Generator) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, draws = [], []
    for c in _cells(list(S["effects"]["triggers"])):
        n_held = int(rng.integers(8, 3000) if c["level"] != "overall" else 5000)
        n_pressed = int(n_held * rng.uniform(1.2, 3.5))
        se = 0.4 / np.sqrt(n_held)
        boot = {"cell": c["cell"], "b": np.arange(200)}
        for g, sign in S["goals"].items():
            sd = 0.02 if g == "epv_delta" else 0.35
            eff = BASE.get(g, 0.0) + rng.normal(0, 0.06)
            ben = sign * eff
            rows.append({**c, "goal": g, "effect": eff, "lo": eff - 1.96 * se, "hi": eff + 1.96 * se, "sign": sign, "sd": sd,
                         "benefit": ben, "benefit_lo": min(ben - 1.96 * se, ben + 1.96 * se),
                         "benefit_hi": max(ben - 1.96 * se, ben + 1.96 * se), "n_pressed": n_pressed, "n_held": n_held})
            boot[g] = eff + rng.normal(0, se, 200)
        draws.append(pd.DataFrame(boot))
    return pd.DataFrame(rows), pd.concat(draws, ignore_index=True)


def _situations(S: dict, rng: np.random.Generator) -> pd.DataFrame:
    trig = S["effects"]["triggers"]
    rows = []
    for match_id, home, away, _ in MATCHES:
        for i in range(260):
            att, dfn = (home, away) if rng.random() < 0.5 else (away, home)
            x, y, minute = rng.uniform(-45, 45), rng.uniform(-30, 30), int(rng.integers(1, 90))
            pressed = rng.random() < 0.7
            nearest = dfn * 100 + int(rng.integers(1, 12))
            rows.append({
                "match_id": match_id, "event_id": f"{1 if minute <= 45 else 2}_{i}", "minute": minute,
                "attacking_team_id": att, "defending_team_id": dfn, "player_name": f"Opponent {int(rng.integers(1, 12))}",
                "trk_x": x, "trk_y": y, "third_dt": "defensive_third" if x < -17.5 else "attacking_third" if x > 17.5 else "middle_third",
                "channel_dt": "wide_left" if y > 20 else "wide_right" if y < -20 else "center",
                "role": str(rng.choice(["CB", "FB", "DM", "MF", "W", "FW"])),
                "start_type": str(rng.choice(["pass_reception", "recovery", "pass_interception", "throw_in_reception"])),
                "received_from": str(rng.choice(["backward", "forward", "sideway_left", "not_a_pass"])),
                "trk_last_line_height": float(rng.uniform(15, 55)), "status_main": "pressed" if pressed else "held",
                "regain_5s": bool(rng.random() < 0.2 + 0.03 * pressed), "ladder_advanced": bool(rng.random() < 0.25),
                "trk_nearest_def_id": float(nearest),
                "first_presser_id": float(nearest if rng.random() < 0.7 else dfn * 100 + int(rng.integers(1, 12))) if pressed else np.nan,
                "kept": bool(rng.random() < 0.98)})
    sit = pd.DataFrame(rows)
    return sit.sort_values(["match_id", "minute"]).reset_index(drop=True)


def build_sample(S: dict, presets: dict, weighted: list[str]) -> AppData:
    rng = np.random.default_rng(S["seed"])
    effects, boot = _effects(S, rng)
    decisions = make_calls(effects, boot, usable_presets(presets, weighted), S["calls"])
    sit = add_tags(_situations(S, rng), S["effects"]["triggers"], S["effects"]["line_bands"])
    ids = sorted(set(sit["trk_nearest_def_id"].astype(int)))
    names = {i: f"Sample player {i}" for i in ids}
    who = sit.groupby(sit["trk_nearest_def_id"].astype(int)).size()
    players = pd.DataFrame([{"level": "player", "cell": f"player|{i}", "goal": "regain_5s", "player_id": float(i),
                             "player_name": names[i], "effect": rng.normal(0, 0.05), "n_pressed": int(who[i] * 0.7),
                             "n_held": int(who[i] * 0.3), "sign": 1, "sd": 0.35} for i in ids])
    players["lo"], players["hi"] = players["effect"] - 0.3, players["effect"] + 0.3
    matches = pd.DataFrame([{"match_id": m, "home_id": h, "away_id": a, "date": d} for m, h, a, d in MATCHES])
    return AppData(
        status="sample", note="Invented tables with the saved layout. No row is a finding.",
        provenance=[{"source": "fixtures (src/app/fixtures.py)", "rows": len(sit), "saved_at": "generated on start"}],
        matches=matches, team_names=TEAMS, player_names=names, situations=sit, decisions=decisions,
        effects=pd.concat([effects, players], ignore_index=True), boot=boot,
        robust_goals={g: g in weighted for g in S["goals"]}, settings=S,
        notes=["Sample mode: every number on screen is generated, including names and calls."])
