"""Effects per situation: average the AIPW values in each cell, with 95% ranges.

Input: the scores table from aipw.run_aipw (has `treated`, `kept`, psi_<goal>) and the settings.
Output: `effects` (one row per cell x goal) and `boot` (one row per cell x bootstrap draw).
The ranges resample whole MATCHES, because possessions in one match are not independent.
"""

import warnings

import numpy as np
import pandas as pd


def responsible_player(s: pd.DataFrame) -> pd.Series:
    """One rule for both arms: the nearest defender at the decision time.
    (Round 1 used the first presser for pressed cases, which picked the two arms differently.)"""
    return s["trk_nearest_def_id"]


def cell_masks(s: pd.DataFrame, settings: dict, names: dict) -> list[tuple[dict, np.ndarray]]:
    """List of (cell description, row mask)."""
    low, high = settings["effects"]["line_bands"]
    h = s["trk_last_line_height"]                  # at the decision time
    bands = {"low": h < low, "mid": (h >= low) & (h <= high), "high": h > high}
    triggers = {name: s[col].isin(vals) for name, rule in settings["effects"]["triggers"].items()
                for col, vals in rule.items()}
    thirds = {t: s["third_dt"] == t for t in sorted(s["third_dt"].dropna().unique())}
    cells = [({"level": "overall"}, np.ones(len(s), bool))]
    cells += [({"level": "third", "third": t}, m) for t, m in thirds.items()]
    cells += [({"level": "trigger", "trigger": g}, m) for g, m in triggers.items()]
    cells += [({"level": "third_x_trigger", "third": t, "trigger": g}, tm & gm)
              for t, tm in thirds.items() for g, gm in triggers.items()]
    cells += [({"level": "trigger_x_line", "trigger": g, "line_band": b}, gm & bm)
              for g, gm in triggers.items() for b, bm in bands.items()]
    who = responsible_player(s)
    cells += [({"level": "player", "player_id": int(p), "player_name": names.get(int(p), "")}, who == p)
              for p in sorted(who.dropna().unique())]
    return [(meta, np.asarray(m, dtype=bool)) for meta, m in cells]


def compute_effects(s: pd.DataFrame, settings: dict, names: dict,
                    overall_only: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    goals = [g for g in settings["goals"] if f"psi_{g}" in s]   # the goals that were fitted
    psi = s[[f"psi_{g}" for g in goals]].to_numpy(dtype=float)
    seen = ~np.isnan(psi)
    matches, match_no = np.unique(s["match_id"].to_numpy(), return_inverse=True)
    n_boot, M = settings["effects"]["bootstrap"], len(matches)
    # W[b, m] = how many times match m is drawn in bootstrap sample b (same draws for all cells).
    W = np.random.default_rng(settings["seed"]).multinomial(M, np.full(M, 1 / M), size=n_boot)
    sd = s[goals].astype(float).std().to_numpy()
    pressed, kept = s["treated"].to_numpy(bool), s["kept"].to_numpy(bool)
    rows, draws = [], []
    cells = [({"level": "overall"}, np.ones(len(s), bool))] if overall_only else cell_masks(s, settings, names)
    for meta, mask in cells:
        if not (mask & kept).any():
            continue
        total, count = np.zeros((M, len(goals))), np.zeros((M, len(goals)))
        np.add.at(total, match_no[mask], np.where(seen, psi, 0)[mask])
        np.add.at(count, match_no[mask], seen[mask])
        cell = "|".join(str(v) for k, v in meta.items() if k != "player_name")
        with np.errstate(invalid="ignore"):
            effect = total.sum(0) / count.sum(0)
            boot = (W @ total) / (W @ count)          # NaN if a draw has no rows for the cell
        with warnings.catch_warnings():               # a goal can be fully missing in a tiny cell
            warnings.simplefilter("ignore", RuntimeWarning)
            lo, hi = np.nanquantile(boot, [0.025, 0.975], axis=0)
        draws.append(pd.DataFrame(boot, columns=goals).assign(cell=cell, b=np.arange(n_boot)))
        for i, goal in enumerate(goals):
            sign = settings["goals"][goal]
            rows.append({**meta, "cell": cell, "goal": goal, "effect": effect[i], "lo": lo[i], "hi": hi[i],
                         "sign": sign, "sd": sd[i], "benefit": sign * effect[i],
                         "benefit_lo": min(sign * lo[i], sign * hi[i]),
                         "benefit_hi": max(sign * lo[i], sign * hi[i]),
                         # rows with this outcome missing do not count towards the minimum
                         "n_pressed": int((mask & kept & pressed & seen[:, i]).sum()),
                         "n_held": int((mask & kept & ~pressed & seen[:, i]).sum())})
    return pd.DataFrame(rows), pd.concat(draws, ignore_index=True)
