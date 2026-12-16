"""AIPW must recover a known effect; folds must never split a match; trim must drop rows.

Input: synthetic data from tests/synth.py. Output: pass/fail.
"""

import numpy as np

from src.config import load_settings
from src.models.aipw import pseudo_outcome, run_aipw
from src.models.design import make_folds
from src.models.outcome import outcome_scores, t_learner
from src.models.propensity import calibration_table, propensity_scores
from tests.synth import TRUE_EFFECT, make_settings, make_table

S = make_settings(load_settings())


def test_aipw_recovers_true_effect_where_raw_difference_fails():
    t = make_table()
    raw = t.loc[t["pressed"], "regain_5s"].mean() - t.loc[~t["pressed"], "regain_5s"].mean()
    scores = run_aipw(t, S)
    assert raw - TRUE_EFFECT > 0.08
    assert abs(scores["psi_regain_5s"].mean() - TRUE_EFFECT) < 0.03


def test_pseudo_outcome_formula_and_trim():
    y, T = np.array([1.0, 0.0, 1.0]), np.array([1, 0, 1])
    e = np.array([0.5, 0.5, 0.99])
    mu1, mu0 = np.full(3, 0.6), np.full(3, 0.4)
    psi = pseudo_outcome(y, T, e, mu1, mu0, (0.05, 0.95))
    np.testing.assert_allclose(psi[:2], [0.2 + 0.4 / 0.5, 0.2 + 0.4 / 0.5])
    assert np.isnan(psi[2])


def test_folds_keep_each_match_together():
    t = make_table(n=500)
    folds = make_folds(t, 5)
    assert t.assign(f=folds).groupby("match_id")["f"].nunique().max() == 1
    assert set(folds) == {0, 1, 2, 3, 4}


def test_outcome_and_propensity_reports():
    t = make_table(n=1500)
    X, folds, T = t[["x"]], make_folds(t, 5), t["pressed"].to_numpy()
    e = propensity_scores(X, T, t["match_id"], folds, S, "boosting")
    assert ((e > 0) & (e < 1)).all()
    assert calibration_table(T, e)["n"].sum() == len(t)
    mu1, mu0 = t_learner(X, t["regain_5s"].to_numpy(float), T, t["match_id"], folds, S, "boosting")
    assert np.mean(mu1 - mu0) > 0
    report = outcome_scores(t["regain_5s"].to_numpy(float), T, mu1, mu0, folds)
    assert report["error"] < report["mean_only_error"]
