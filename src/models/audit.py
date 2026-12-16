"""Feature audit before modelling: near-duplicate features and single-feature leak scan.

Input: analysis rows (main definition) and settings.
Output: one table (saved as data/aggregates/feature_audit.csv) with
- kind = correlation: pairs of numeric inputs with |r| above the limit, and which one the
  logistic baseline drops (one kept per cluster);
- kind = leak_scan: AUC of each input ALONE, out-of-fold by match, for the treatment and
  every yes/no goal. Above 0.80 is flagged: one column alone should not predict that well.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.models.design import feature_list, make_folds

CORR_LIMIT, AUC_FLAG = 0.9, 0.80


def correlation_pairs(rows: pd.DataFrame, settings: dict) -> pd.DataFrame:
    reg = settings["features"]["registry"]
    num = [c for c in feature_list(settings) if reg[c]["type"] == "numeric"]
    r = rows[num].corr()
    out, dropped = [], set()
    for i, a in enumerate(num):
        for b in num[i + 1:]:
            if abs(r.loc[a, b]) > CORR_LIMIT:
                if a not in dropped:
                    dropped.add(b)  # keep the first of each cluster (input order)
                out.append({"kind": "correlation", "feature": a, "other": b, "value": r.loc[a, b],
                            "baseline_drop": b in dropped})
    return pd.DataFrame(out)


def single_auc(x: pd.Series, y: np.ndarray, folds: np.ndarray, categorical: bool) -> float:
    """AUC of one column alone. Categories are replaced by their outcome rate in the OTHER folds."""
    if categorical:
        score = np.empty(len(x))
        for k in np.unique(folds):
            rate = pd.Series(y[folds != k]).groupby(x[folds != k].to_numpy()).mean()
            score[folds == k] = x[folds == k].map(rate).fillna(y[folds != k].mean())
    else:
        score = x.fillna(x.median()).to_numpy(float)
    auc = roc_auc_score(y, score)
    return float(max(auc, 1 - auc))  # direction does not matter


def leak_scan(rows: pd.DataFrame, settings: dict) -> pd.DataFrame:
    reg, folds = settings["features"]["registry"], make_folds(rows, settings["models"]["folds"])
    targets = {"treated": rows["treated"]}
    targets.update({g: rows[g] for g in settings["goals"] if set(rows[g].dropna().unique()) <= {0, 1}})
    out = []
    for name, y in targets.items():
        seen = y.notna().to_numpy()
        for f in feature_list(settings):
            auc = single_auc(rows.loc[seen, f].reset_index(drop=True), y[seen].to_numpy(int), folds[seen],
                             reg[f]["type"] == "categorical")
            out.append({"kind": "leak_scan", "feature": f, "other": name, "value": auc, "flag": auc > AUC_FLAG})
    return pd.DataFrame(out)


def feature_audit(rows: pd.DataFrame, settings: dict) -> pd.DataFrame:
    return pd.concat([correlation_pairs(rows, settings), leak_scan(rows, settings)], ignore_index=True)
