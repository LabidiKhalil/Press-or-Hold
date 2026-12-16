"""Step-7 test of the "pressing after a turnover lowers regains" finding (rules fixed in advance).

Input: main scores, scores under the excl_other definition, settings.
Output: a dict with tests a-e and the verdict KEEP (exploratory) / DROP.
a) same sign and range excluding 0 under main AND excl_other;
b) balance after weighting: every standardised mean difference below max_smd;
c) splits by pre-decision features only (no phase labels);
d) leave one match out: same sign in at least min_loo_same_sign of 20;
e) share of held cases where the ball was loose at reception (start_type = recovery).
"""

import numpy as np
import pandas as pd

from src.models.checks import ate_with_range, leave_one_match_out
from src.models.design import feature_list


def _turnover(scores: pd.DataFrame, settings: dict) -> pd.DataFrame:
    (col, values), = settings["effects"]["triggers"]["after_turnover"].items()
    return scores[scores[col].isin(values)]


def balance(s: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Weighted standardised mean difference (pressed vs held) for every input and category."""
    k = s[s["kept"]]
    X = pd.get_dummies(k[feature_list(settings)], dtype=float).astype(float)
    X = X.fillna(X.median())
    T, e = k["treated"].to_numpy(), k["propensity"].to_numpy()
    w = np.where(T, 1 / e, 1 / (1 - e))  # inverse-probability weights
    rows = []
    for c in X.columns:
        x = X[c].to_numpy()
        pooled = np.sqrt((x[T].var() + x[~T].var()) / 2)
        if pooled > 0:
            diff = np.average(x[T], weights=w[T]) - np.average(x[~T], weights=w[~T])
            rows.append({"feature": c, "smd": diff / pooled})
    return pd.DataFrame(rows).sort_values("smd", key=abs, ascending=False)


def splits(s: pd.DataFrame, settings: dict) -> list[dict]:
    near = pd.cut(s["trk_def_near_ball_10m"], [-1, 1, 3, 99], labels=["0-1", "2-3", "4+"]).astype(str)
    out = []
    for name, by in [("start_type", s["start_type"]), ("defenders_near_ball_at_decision", near),
                     ("third_dt", s["third_dt"])]:
        for value, g in s.groupby(by):
            r = ate_with_range(g, {**settings, "goals": {"regain_5s": 1}})["regain_5s"]
            if min(r["n_pressed"], r["n_held"]) >= settings["calls"]["min_cases"]:
                out.append({"split": name, "value": value, **r})
    return out


def turnover_test(main: pd.DataFrame, excl_other: pd.DataFrame, settings: dict) -> dict:
    rules, one = settings["checks"]["turnover"], {**settings, "goals": {"regain_5s": 1}}
    s = _turnover(main, settings)
    a = {name: ate_with_range(_turnover(x, settings), one)["regain_5s"]
         for name, x in [("main", main), ("excl_other", excl_other)]}
    a_ok = (np.sign(a["main"]["effect"]) == np.sign(a["excl_other"]["effect"])
            and all(r["lo"] > 0 or r["hi"] < 0 for r in a.values()))
    smd = balance(s, settings)
    b_ok = bool((smd["smd"].abs() < rules["max_smd"]).all())
    loo = leave_one_match_out(s, ["regain_5s"])["regain_5s"]
    same = int((np.sign(loo) == np.sign(a["main"]["effect"])).sum())
    held = s[~s["treated"]]
    keep = a_ok and b_ok and same >= rules["min_loo_same_sign"]
    return {"a_definitions": a, "a_ok": bool(a_ok),
            "b_max_smd": float(smd["smd"].abs().max()), "b_worst": smd.head(5).to_dict("records"), "b_ok": b_ok,
            "c_splits": splits(s, settings),
            "c_not_done": "time since turnover: the turnover IS this reception, so it is not defined before the decision",
            "d_loo_same_sign": same, "d_runs": int(len(loo)), "d_ok": bool(same >= rules["min_loo_same_sign"]),
            "e_held_loose_share": float(held["start_type"].eq("recovery").mean()), "e_n_held": int(len(held)),
            "verdict": "KEEP (exploratory)" if keep else "DROP"}
