"""Shared model ingredients: which rows and columns go in, match folds, the two model types.

Input: the possession table and the settings (feature registry in configs/features.yaml).
Output: the analysis rows for a treatment definition, the feature matrix X,
a fold number per row, and unfitted models.
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.features.table import check_no_banned

GROUPS = ("events", "tracking", "shape")


def analysis_rows(table: pd.DataFrame, settings: dict, definition: str = "main",
                  late_as_held: bool | None = None) -> pd.DataFrame:
    """Rows compared under one treatment definition, with a yes/no column `treated`.

    'already' (press began before the decision) and 'late' (after the window) are left out,
    unless late_as_held (default from settings: true, so held = no press by reception + window). Rows without a decision-time tracking frame are left out too.
    """
    if late_as_held is None:
        late_as_held = settings["treatment"]["late_as_held"]
    status = table[f"status_{definition}"].replace({"late": "held"} if late_as_held else {})
    rows = table[status.isin(["pressed", "held"])].assign(treated=status.eq("pressed"))
    if settings["treatment"]["definitions"][definition].get("earlier"):
        early = [c for c in rows.columns if c.endswith("_early")]
        rows = rows.assign(**{c[: -len("_early")]: rows[c] for c in early})  # features 1 s earlier
    return rows[rows["trk_x"].notna()].reset_index(drop=True)


def feature_list(settings: dict, groups=GROUPS, drop=()) -> list[str]:
    return [c for g in groups for c in settings["features"]["inputs"][g] if c not in drop]


def check_timing(columns, settings: dict) -> None:
    """Raise if a model input is not in the registry or is measured after the decision time."""
    reg, allowed = settings["features"]["registry"], settings["features"]["allowed_measured_at"]
    late = [c for c in columns if reg.get(c, {}).get("measured_at") not in allowed]
    if late:
        raise ValueError(f"Inputs measured after the decision time (or not registered): {late}")


def make_X(table: pd.DataFrame, settings: dict, groups=GROUPS, drop=()) -> pd.DataFrame:
    cols = feature_list(settings, groups, drop)
    check_no_banned(cols, settings)  # last gates before a model sees the data
    check_timing(cols, settings)
    return table[cols]


def make_folds(table: pd.DataFrame, k: int) -> np.ndarray:
    """Fold number per row. A match is never split, so a model is never tested on a match it saw."""
    folds = np.empty(len(table), dtype=int)
    for i, (_, test) in enumerate(GroupKFold(k).split(table, groups=table["match_id"])):
        folds[test] = i
    return folds


def make_model(X: pd.DataFrame, settings: dict, kind: str, binary: bool):
    """kind = 'baseline' (logistic / ridge) or 'boosting' (histogram gradient boosting)."""
    reg = settings["features"]["registry"]
    cat = [c for c in X.columns if reg[c]["type"] == "categorical"]
    num = [c for c in X.columns if c not in cat]
    prep = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
    ])
    if kind == "baseline":
        model = LogisticRegression(max_iter=3000) if binary else Ridge()
    else:
        # Shallow, slow-learning trees: 17k rows from only 20 matches overfit easily.
        cls = HistGradientBoostingClassifier if binary else HistGradientBoostingRegressor
        model = cls(**settings["models"]["boosting"], early_stopping=False, random_state=settings["seed"])
    return make_pipeline(prep, model)
