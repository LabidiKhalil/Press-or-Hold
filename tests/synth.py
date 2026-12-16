"""Tiny synthetic possessions with a KNOWN press effect and built-in confounding.

`x` raises both the chance of a press and the outcome, so the raw pressed-minus-held
difference is too high. A correct causal estimator recovers the true effect.
"""

import numpy as np
import pandas as pd

TRUE_EFFECT = 0.10


def make_table(n=6000, matches=20, seed=42, effect=TRUE_EFFECT) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    treated = rng.random(n) < 1 / (1 + np.exp(-1.2 * x))
    y = rng.random(n) < np.clip(0.4 + 0.15 * x + effect * treated, 0, 1)
    return pd.DataFrame({"match_id": rng.integers(matches, size=n), "x": x,
                         "treated": treated, "regain_5s": y})


def make_settings(S: dict) -> dict:
    """Real settings, but one numeric input `x` (measured at release) and one goal."""
    features = {"allowed_measured_at": S["features"]["allowed_measured_at"],
                "inputs": {"events": ["x"], "tracking": [], "shape": []},
                "registry": {"x": {"source": "synthetic", "measured_at": "release", "type": "numeric"}}}
    return {**S, "features": features, "goals": {"regain_5s": 1}}
