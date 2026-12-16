"""Honesty checks: calibration rule, placebo, robustness over treatment definitions, stability.

Input: the possession table, the settings (pass rules in configs/checks.yaml), main scores.
Output: plain dicts (saved as checks.json by scripts/run_checks.py); `ok` flags = pass rules.
"""

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from src.models.aipw import run_aipw
from src.models.design import analysis_rows
from src.models.effects import compute_effects
from src.models.propensity import calibration_table


def ate_with_range(scores: pd.DataFrame, settings: dict) -> dict:
    """Average effect per goal over kept rows, with a match-bootstrap 95% range."""
    effects, _ = compute_effects(scores, settings, names={}, overall_only=True)
    out = {}
    for r in effects.itertuples():
        out[r.goal] = {"effect": float(r.effect), "lo": float(r.lo), "hi": float(r.hi), "sd": float(r.sd),
                       "effect_in_sd": float(r.effect / r.sd) if r.sd > 0 else 0.0,
                       "n_pressed": r.n_pressed, "n_held": r.n_held}
    return out


def calibration_rule(scores: pd.DataFrame, rules: dict) -> dict:
    """Before and after recalibration; only bins with enough rows are judged."""
    tables = {k: calibration_table(scores["treated"], scores[c], rules["bins"])
              for k, c in [("before", "propensity_raw"), ("after", "propensity")]}
    judged = tables["after"][tables["after"]["n"] >= rules["min_rows"]]
    return {"ok": bool((judged["gap"].abs() <= rules["max_gap"]).all()),
            **{k: t.to_dict("records") for k, t in tables.items()}}


def shuffle_within_match(rows: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Placebo treatment: same share of presses per match, but handed out at random."""
    rng = np.random.default_rng(seed)
    fake = rows.groupby("match_id")["treated"].transform(lambda s: rng.permutation(s.to_numpy()))
    return rows.assign(treated=fake.astype(bool))


def placebo(rows: pd.DataFrame, settings: dict, real: dict) -> dict:
    """Refit everything on many shuffled treatments. Pass: mean fake effect about 0 AND few
    shuffles look 'significant' (pooled share, see placebo_verdict). Old rule (real outside all fakes) is reported only."""
    rules = settings["checks"]["placebo"]
    seeds = [settings["seed"] + i for i in range(rules["shuffles"])]
    fakes = Parallel(n_jobs=4)(delayed(lambda sd: ate_with_range(
        run_aipw(shuffle_within_match(rows, sd), settings), settings))(sd) for sd in seeds)
    out = {}
    for goal in real:
        f = np.array([x[goal]["effect"] for x in fakes])
        fpr = float(np.mean([x[goal]["lo"] > 0 or x[goal]["hi"] < 0 for x in fakes]))
        sd = real[goal]["sd"]
        mean_ok = abs(f.mean()) <= rules["max_mean_sd"] * sd
        outside = not (f.min() <= real[goal]["effect"] <= f.max())
        out[goal] = {"mean": float(f.mean()), "lo": float(np.quantile(f, 0.025)), "hi": float(np.quantile(f, 0.975)),
                     "mean_in_sd": float(f.mean() / sd) if sd > 0 else 0.0, "real": real[goal]["effect"],
                     "false_positive_share": fpr, "old_rule_real_outside": outside,
                     "mean_ok": bool(mean_ok)}
    return out


def placebo_verdict(per_goal: dict, rules: dict) -> dict:
    """Pass rule: false-positive share POOLED over all goals <= max_false_positive, and every
    mean fake effect near 0. Per-goal shares are shown, not enforced: with 16 goals one goal
    reaching 3/20 by chance is expected."""
    pooled = float(np.mean([v["false_positive_share"] for v in per_goal.values()]))
    return {"pooled_false_positive_share": pooled,
            "ok": bool(pooled <= rules["max_false_positive"] and all(v["mean_ok"] for v in per_goal.values()))}


def robustness(table: pd.DataFrame, settings: dict, main_scores: pd.DataFrame) -> tuple[dict, dict]:
    """ATE per goal under each treatment definition; a goal is a headline if it agrees
    (same sign as main, range excludes 0) in at least `min_agree` definitions."""
    scores = {"main": main_scores}
    for name in settings["treatment"]["definitions"]:
        if name != "main":
            scores[name] = run_aipw(analysis_rows(table, settings, name), settings)
    ate = {name: ate_with_range(s, settings) for name, s in scores.items()}
    verdict = {}
    for goal, m in ate["main"].items():
        agree = [n for n, a in ate.items() if np.sign(a[goal]["effect"]) == np.sign(m["effect"])
                 and (a[goal]["lo"] > 0 or a[goal]["hi"] < 0)]
        verdict[goal] = {"agree": agree, "headline": len(agree) >= settings["checks"]["robustness"]["min_agree"]}
    return {"ate": ate, "goals": verdict}, scores


def leave_one_match_out(scores: pd.DataFrame, goals: list) -> pd.DataFrame:
    """Drop-one-match averaging: effect per goal without each match. NOT a refit: the nuisance
    models still saw that match, so this checks that no single match drives the mean."""
    k = scores[scores["kept"]]
    rows = [{"left_out": m, **{g: k.loc[k["match_id"] != m, f"psi_{g}"].mean() for g in goals}}
            for m in sorted(k["match_id"].unique())]
    return pd.DataFrame(rows)


def loss_rates(table: pd.DataFrame, settings: dict) -> dict:
    """Ball-loss rate: pressed with a direct result (tackle-like), pressed without, held (main definition;
    held includes late presses)."""
    rows = analysis_rows(table, settings)
    groups = {"pressed_direct": rows["treated"] & rows["direct_win"],
              "pressed_no_direct": rows["treated"] & ~rows["direct_win"],
              "held": ~rows["treated"]}
    return {k: {"n": int(m.sum()), "loss_rate": float(rows.loc[m, "loses_ball"].mean())} for k, m in groups.items()}
