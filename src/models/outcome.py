"""T-learner: what happens if pressed, and what happens if held (two separate models).

Input: features X, one outcome y, treatment T, fold numbers.
Output: for EVERY row, out-of-fold predictions mu1 (if pressed) and mu0 (if held),
and the error compared with just guessing the average.
"""

import numpy as np

from src.models.design import make_model
from src.models.propensity import fit_predict_proba


def t_learner(X, y, T, folds, settings: dict, kind: str) -> tuple[np.ndarray, np.ndarray]:
    seen = ~np.isnan(y)                      # some outcomes are missing for some rows
    binary = set(np.unique(y[seen])) <= {0.0, 1.0}
    mu = {1: np.empty(len(X)), 0: np.empty(len(X))}
    for k in np.unique(folds):
        te = folds == k
        for arm in (1, 0):
            tr = (folds != k) & seen & (T == arm)
            if not tr.any():                             # no training rows in this arm
                mu[arm][te] = np.nan
            elif binary and len(np.unique(y[tr])) == 1:   # e.g. direct_win is never true when held
                mu[arm][te] = y[tr][0]
            elif binary:
                mu[arm][te] = fit_predict_proba(X[tr], y[tr], X[te], settings, kind)
            else:
                mu[arm][te] = make_model(X, settings, kind, binary=False).fit(X[tr], y[tr]).predict(X[te])
    return mu[1], mu[0]


def outcome_scores(y, T, mu1, mu0, folds) -> dict:
    """Mean squared error on unseen matches (= Brier score for yes/no outcomes).

    Each row is judged on the arm that really happened. The yardstick predicts the
    training-fold average of that arm.
    """
    pred = np.where(T == 1, mu1, mu0)
    base = np.empty(len(y))
    for k in np.unique(folds):
        for arm in (1, 0):
            tr = (folds != k) & (T == arm) & ~np.isnan(y)
            base[(folds == k) & (T == arm)] = y[tr].mean()
    seen = ~np.isnan(y)
    return {"error": float(np.mean((y[seen] - pred[seen]) ** 2)),
            "mean_only_error": float(np.mean((y[seen] - base[seen]) ** 2))}
