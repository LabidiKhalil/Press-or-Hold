"""Tiny synthetic possessions with a KNOWN press effect and built-in confounding.

`x` raises both the chance of a press and the outcome, so the raw pressed-minus-held
difference is too high. A correct causal estimator recovers TRUE_EFFECT.
"""

import numpy as np
import pandas as pd

TRUE_EFFECT = 0.10


def make_table(n=6000, matches=20, seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    pressed = rng.random(n) < 1 / (1 + np.exp(-1.2 * x))
    y = rng.random(n) < np.clip(0.4 + 0.15 * x + TRUE_EFFECT * pressed, 0, 1)
    return pd.DataFrame({"match_id": rng.integers(matches, size=n), "x": x,
                         "pressed": pressed, "regain_5s": y})


def make_settings(S: dict) -> dict:
    features = {"numeric": ["x"], "categorical": [], "team": [], "tracking": [], "phase_labels": []}
    return {**S, "features": features, "goals": {"regain_5s": 1}}
