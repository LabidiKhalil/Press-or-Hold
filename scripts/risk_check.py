"""Quick go/no-go check before building the real models (not part of the final pipeline).

Questions:
1. Can we predict who gets pressed? (propensity AUC; very high = little overlap)
2. Overlap: how many possessions have a press probability between 0.05 and 0.95?
3. Does the pressed-vs-held difference survive a first, simple adjustment?
Method: logistic regressions, out-of-fold by match (GroupKFold), then an
inverse-probability-weighted (IPW) comparison, overall and per trigger.
Input: data/aggregates/possessions.parquet. Output: a printed report.
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repo root, so "src" imports work

from src.config import load_settings, resolve

S = load_settings()
NUM, CAT = S["features"]["numeric"], S["features"]["categorical"]
TRIGGERS = {
    "back pass received": lambda t: t["received_from"].eq("backward"),
    "wide reception": lambda t: t["channel"].isin(["wide_left", "wide_right"]),
    "centre-back on the ball": lambda t: t["role"].eq("CB"),
    "after interception/recovery": lambda t: t["start_type"].isin(["pass_interception", "recovery"]),
}


def propensity(t: pd.DataFrame) -> np.ndarray:
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUM),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
    ])
    model = make_pipeline(pre, LogisticRegression(max_iter=2000))
    p = np.zeros(len(t))
    for tr, te in GroupKFold(n_splits=5).split(t, groups=t["match_id"]):
        model.fit(t.iloc[tr][NUM + CAT], t.iloc[tr]["pressed"])
        p[te] = model.predict_proba(t.iloc[te][NUM + CAT])[:, 1]
    return p


def ipw_diff(y: pd.Series, z: pd.Series, p: np.ndarray) -> float:
    """Weighted mean(outcome | pressed) - weighted mean(outcome | held)."""
    ok = y.notna().to_numpy()
    y, z, p = y.to_numpy(dtype=float)[ok], z.to_numpy()[ok], p[ok]
    w1, w0 = z / p, (1 - z) / (1 - p)
    return np.sum(w1 * y) / np.sum(w1) - np.sum(w0 * y) / np.sum(w0)


def report(t: pd.DataFrame, p: np.ndarray, name: str) -> dict:
    keep = (p > 0.05) & (p < 0.95)
    tt, pp = t[keep], p[keep]
    row = {"subgroup": name, "n": len(t), "in_overlap": f"{keep.mean():.0%}"}
    for y in ["regain_5s", "epv_delta"]:
        raw = tt.loc[tt["pressed"], y].mean() - tt.loc[~tt["pressed"], y].mean()
        row[f"{y} raw"] = round(raw, 4)
        row[f"{y} adjusted"] = round(ipw_diff(tt[y], tt["pressed"], pp), 4)
    return row


def main() -> None:
    t = pd.read_parquet(resolve("data/aggregates") / "possessions.parquet")
    p = propensity(t)
    print(f"Propensity AUC (out-of-fold by match): {roc_auc_score(t['pressed'], p):.3f}")
    print(f"Press probability quantiles: {np.round(np.quantile(p, [0.01, 0.1, 0.5, 0.9, 0.99]), 3)}\n")
    rows = [report(t, p, "all open play")]
    for name, mask in TRIGGERS.items():
        m = mask(t).to_numpy()
        rows.append(report(t[m], p[m], name))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).to_string(index=False))
    print("\nPositive regain = pressing wins the ball back more often. Negative EPV = pressing lowers the attack's value (good).")


if __name__ == "__main__":
    main()
