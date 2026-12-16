"""Shared model ingredients: which columns go in, match folds, the two model types.

Input: the possession table and the settings.
Output: the feature matrix X, a fold number per row, and unfitted models.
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


def feature_list(table: pd.DataFrame, settings: dict, tracking: bool) -> list[str]:
    """Model inputs. Tracking columns only when asked for AND present in the table."""
    f = settings["features"]
    cols = f["numeric"] + f["categorical"] + f["team"]
    if tracking:
        cols += [c for c in f["tracking"] if c in table.columns]
    return cols


def make_X(table: pd.DataFrame, settings: dict, tracking: bool) -> pd.DataFrame:
    cols = feature_list(table, settings, tracking)
    check_no_banned(cols, settings)  # last gate before a model sees the data
    return table[cols]


def make_folds(table: pd.DataFrame, k: int) -> np.ndarray:
    """Fold number per row. A match is never split, so a model is never tested on a match it saw."""
    folds = np.empty(len(table), dtype=int)
    for i, (_, test) in enumerate(GroupKFold(k).split(table, groups=table["match_id"])):
        folds[test] = i
    return folds


def make_model(X: pd.DataFrame, settings: dict, kind: str, binary: bool):
    """kind = 'baseline' (logistic / ridge) or 'boosting' (histogram gradient boosting)."""
    cat = [c for c in X.columns if c in settings["features"]["categorical"] + settings["features"]["team"]]
    num = [c for c in X.columns if c not in cat]
    prep = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
    ])
    if kind == "baseline":
        model = LogisticRegression(max_iter=3000) if binary else Ridge()
    else:
        # Shallow, slow-learning trees: 18k rows from only 20 matches overfit easily.
        cls = HistGradientBoostingClassifier if binary else HistGradientBoostingRegressor
        model = cls(**settings["models"]["boosting"], early_stopping=False, random_state=settings["seed"])
    return make_pipeline(prep, model)
