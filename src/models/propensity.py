"""Propensity: how likely was a press in this situation? Out-of-fold, by match.

Input: features X, treatment T, match ids, fold numbers.
Output: one probability per row, plus quality numbers (AUC, Brier, calibration table).
"""

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

from src.models.design import make_model


def fit_predict_proba(X_train, y_train, groups, X_test, settings: dict, kind: str) -> np.ndarray:
    """Fit a classifier and return P(1). Boosting gets calibrated on held-out MATCHES."""
    model = make_model(X_train, settings, kind, binary=True)
    if kind == "boosting":
        inner = GroupKFold(settings["models"]["inner_folds"]).split(X_train, y_train, groups)
        # Platt ("sigmoid") scaling: stable even for rare outcomes such as shots.
        model = CalibratedClassifierCV(model, method="sigmoid", cv=list(inner))
    return model.fit(X_train, y_train).predict_proba(X_test)[:, 1]


def propensity_scores(X, T, match_id, folds, settings: dict, kind: str) -> np.ndarray:
    """Each row's probability comes from a model that never saw that row's match."""
    e = np.empty(len(X))
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        e[te] = fit_predict_proba(X[tr], T[tr], match_id[tr], X[te], settings, kind)
    return e


def calibration_table(T, e) -> pd.DataFrame:
    """10 probability bins: what we predicted vs how often a press really happened."""
    bins = np.minimum((np.asarray(e) * 10).astype(int), 9)
    d = pd.DataFrame({"bin": bins, "predicted": e, "observed": np.asarray(T, dtype=float)})
    out = d.groupby("bin").agg(n=("observed", "size"), predicted=("predicted", "mean"),
                               observed=("observed", "mean"))
    return out.reset_index()


def propensity_quality(T, e) -> dict:
    return {"auc": float(roc_auc_score(T, e)), "brier": float(brier_score_loss(T, e)),
            "accuracy": float(accuracy_score(T, e > 0.5)),
            "accuracy_always_press": float(np.mean(T)),
            "brier_mean_only": float(np.var(np.asarray(T, dtype=float)))}
