"""AIPW (doubly robust) estimate of the effect of pressing, one value per possession.

Input: the possession table, settings, treatment column.
Output: the table's rows plus `propensity`, `kept` and `psi_<goal>` columns.
The average of psi over any group of rows is that group's press-minus-hold effect.
"""

import numpy as np
import pandas as pd

from src.models.design import make_folds, make_X
from src.models.outcome import outcome_scores, t_learner
from src.models.propensity import propensity_scores


def pseudo_outcome(y, T, e, mu1, mu0, trim) -> np.ndarray:
    """psi = model's guess of the effect + a correction from what really happened.

    The correction weights surprising choices up (1/e), which fixes mistakes of the
    outcome model. Outside `trim` there is (almost) no comparison, so no estimate.
    """
    psi = mu1 - mu0 + T * (y - mu1) / e - (1 - T) * (y - mu0) / (1 - e)
    return np.where((e >= trim[0]) & (e <= trim[1]), psi, np.nan)


def run_aipw(table: pd.DataFrame, settings: dict, treatment: str = "pressed", tracking: bool = True,
             kind: str = "boosting", trim=None, report: dict | None = None) -> pd.DataFrame:
    """Cross-fitted AIPW for every goal. Pass a dict as `report` to collect model errors."""
    trim = trim or settings["models"]["trim"]
    X = make_X(table, settings, tracking)
    T = table[treatment].to_numpy().astype(int)
    groups = table["match_id"].to_numpy()
    folds = make_folds(table, settings["models"]["folds"])   # same folds for e, mu1, mu0
    e = propensity_scores(X, T, groups, folds, settings, kind)
    out = table.assign(propensity=e, kept=(e >= trim[0]) & (e <= trim[1]))
    for goal in settings["goals"]:
        y = table[goal].to_numpy(dtype=float)
        mu1, mu0 = t_learner(X, y, T, groups, folds, settings, kind)
        out[f"psi_{goal}"] = pseudo_outcome(y, T, e, mu1, mu0, trim)
        if report is not None:
            report[goal] = outcome_scores(y, T, mu1, mu0, folds)
    return out
