"""AIPW (doubly robust) estimate of the effect of pressing, one value per possession.

Input: analysis rows (design.analysis_rows: has `treated`), settings.
Output: the rows plus `propensity`, `kept` and `psi_<goal>` columns.
The average of psi over any group of rows is that group's press-minus-hold effect.
Estimand: the effect of a press that STARTS after the pass is released (within the
window after reception), compared with no press, among comparable situations.
"""

import numpy as np
import pandas as pd

from src.models.design import GROUPS, make_folds, make_X
from src.models.outcome import outcome_scores, t_learner
from src.models.propensity import propensity_scores, recalibrate


def pseudo_outcome(y, T, e, mu1, mu0, trim) -> np.ndarray:
    """psi = model's guess of the effect + a correction from what really happened.

    The correction weights surprising choices up (1/e), which fixes mistakes of the
    outcome model. Outside `trim` there is (almost) no comparison, so no estimate.
    """
    psi = mu1 - mu0 + T * (y - mu1) / e - (1 - T) * (y - mu0) / (1 - e)
    return np.where((e >= trim[0]) & (e <= trim[1]), psi, np.nan)


def run_aipw(rows: pd.DataFrame, settings: dict, groups=GROUPS, kind: str = "boosting", trim=None,
             goals=None, drop=(), report: dict | None = None) -> pd.DataFrame:
    """Cross-fitted AIPW for each goal. Pass a dict as `report` to collect model quality."""
    trim = trim or settings["models"]["trim"]
    X = make_X(rows, settings, groups, drop)
    T = rows["treated"].to_numpy().astype(int)
    folds = make_folds(rows, settings["models"]["folds"])   # same folds for e, mu1, mu0
    e_raw = propensity_scores(X, T, folds, settings, kind)
    e, method, brier = recalibrate(e_raw, T, folds)
    out = rows.assign(propensity_raw=e_raw, propensity=e, kept=(e >= trim[0]) & (e <= trim[1]))
    if report is not None:
        report.update(calibration_method=method, calibration_brier=brier, outcomes={})
    for goal in goals or settings["goals"]:
        y = rows[goal].to_numpy(dtype=float)
        mu1, mu0 = t_learner(X, y, T, folds, settings, kind)
        out[f"psi_{goal}"] = pseudo_outcome(y, T, e, mu1, mu0, trim)
        if report is not None:
            report["outcomes"][goal] = outcome_scores(y, T, mu1, mu0, folds)
    return out
