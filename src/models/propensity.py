"""Propensity: how likely was a press in this situation? Out-of-fold, by match, then recalibrated.

Input: features X, treatment T, fold numbers.
Output: one probability per row, plus quality numbers (AUC, Brier, calibration table).
Recalibration: isotonic or Platt, each fitted on the OTHER folds' out-of-fold scores
and applied to this fold; the one with the lower Brier score is kept.
"""

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score

from src.models.design import make_model

EPS = 1e-3  # keep probabilities strictly inside (0, 1)


def fit_predict_proba(X_train, y_train, X_test, settings: dict, kind: str) -> np.ndarray:
    return make_model(X_train, settings, kind, binary=True).fit(X_train, y_train).predict_proba(X_test)[:, 1]


def propensity_scores(X, T, folds, settings: dict, kind: str) -> np.ndarray:
    """Each row's raw probability comes from a model that never saw that row's match."""
    e = np.empty(len(X))
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        e[te] = fit_predict_proba(X[tr], T[tr], X[te], settings, kind)
    return e


def _calibrator(method: str):
    if method == "isotonic":
        return IsotonicRegression(out_of_bounds="clip", y_min=EPS, y_max=1 - EPS)
    return LogisticRegression()  # Platt: a logistic curve on the log-odds of the raw score


def recalibrate(e_raw, T, folds) -> tuple[np.ndarray, str, dict]:
    """Cross-fitted recalibration. Returns calibrated scores, chosen method, Brier per method."""
    logit = np.log(np.clip(e_raw, EPS, 1 - EPS) / (1 - np.clip(e_raw, EPS, 1 - EPS))).reshape(-1, 1)
    out, brier = {}, {}
    for method in ["isotonic", "platt"]:
        e = np.empty(len(e_raw))
        for k in np.unique(folds):
            tr, te = folds != k, folds == k
            cal = _calibrator(method)
            if method == "isotonic":
                e[te] = cal.fit(e_raw[tr], T[tr]).predict(e_raw[te])
            else:
                e[te] = cal.fit(logit[tr], T[tr]).predict_proba(logit[te])[:, 1]
        out[method], brier[method] = np.clip(e, EPS, 1 - EPS), float(brier_score_loss(T, e))
    best = min(brier, key=brier.get)
    return out[best], best, brier


def calibration_table(T, e, bins: int = 10) -> pd.DataFrame:
    """Probability bins: what we predicted vs how often a press really happened."""
    b = np.minimum((np.asarray(e) * bins).astype(int), bins - 1)
    d = pd.DataFrame({"bin": b, "predicted": e, "observed": np.asarray(T, dtype=float)})
    out = d.groupby("bin").agg(n=("observed", "size"), predicted=("predicted", "mean"),
                               observed=("observed", "mean")).reset_index()
    return out.assign(gap=out["predicted"] - out["observed"])


def propensity_quality(T, e) -> dict:
    return {"auc": float(roc_auc_score(T, e)), "brier": float(brier_score_loss(T, e)),
            "accuracy": float(accuracy_score(T, e > 0.5)),
            "accuracy_always_press": float(max(np.mean(T), 1 - np.mean(T))),
            "brier_mean_only": float(np.var(np.asarray(T, dtype=float)))}
