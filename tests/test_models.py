"""AIPW must recover a known effect; folds never split a match; recalibration; coverage; determinism.

Input: synthetic data from tests/synth.py. Output: pass/fail.
"""

import numpy as np

from src.config import load_settings
from src.models.aipw import pseudo_outcome, run_aipw
from src.models.design import make_folds
from src.models.effects import compute_effects
from src.models.outcome import outcome_scores, t_learner
from src.models.propensity import calibration_table, propensity_scores, recalibrate
from tests.synth import TRUE_EFFECT, make_settings, make_table

S = make_settings(load_settings())


def test_aipw_recovers_true_effect_where_raw_difference_fails():
    t = make_table()
    raw = t.loc[t["treated"], "regain_5s"].mean() - t.loc[~t["treated"], "regain_5s"].mean()
    scores = run_aipw(t, S)
    assert raw - TRUE_EFFECT > 0.08
    assert abs(scores.loc[scores["kept"], "psi_regain_5s"].mean() - TRUE_EFFECT) < 0.03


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


def test_recalibration_fixes_a_badly_scaled_score():
    rng = np.random.default_rng(1)
    p = rng.uniform(0.05, 0.95, 4000)
    T = (rng.random(4000) < p).astype(int)
    folds = np.arange(4000) % 5
    e, method, brier = recalibrate(p ** 2, T, folds)        # squared = badly calibrated
    assert method in brier and brier[method] == min(brier.values())
    assert calibration_table(T, e)["gap"].abs().max() < calibration_table(T, p ** 2)["gap"].abs().max()


def test_outcome_models_and_constant_arm():
    t = make_table(n=1500)
    X, folds, T = t[["x"]], make_folds(t, 5), t["treated"].to_numpy().astype(int)
    assert ((propensity_scores(X, T, folds, S, "boosting") > 0)).all()
    y = t["regain_5s"].to_numpy(float)
    mu1, mu0 = t_learner(X, y, T, folds, S, "boosting")
    report = outcome_scores(y, T, mu1, mu0, folds)
    assert np.mean(mu1 - mu0) > 0 and report["error"] < report["mean_only_error"]
    only_pressed = np.where(T == 1, y, 0.0)                  # like direct_win: never true when held
    _, mu0 = t_learner(X, only_pressed, T, folds, S, "baseline")
    assert (mu0 == 0).all()


def test_same_input_gives_the_same_numbers():
    t = make_table(n=1500)
    a, b = (compute_effects(run_aipw(t, S), S, {}, overall_only=True)[0] for _ in range(2))
    assert a.equals(b)


def test_bootstrap_range_covers_the_truth_often_enough():
    rules = S["checks"]["coverage"]
    hits = 0
    for seed in range(rules["datasets"]):
        t = make_table(n=1500, seed=seed)
        effects, _ = compute_effects(run_aipw(t, S, kind="baseline"), S, {}, overall_only=True)
        hits += int(effects["lo"].iloc[0] <= TRUE_EFFECT <= effects["hi"].iloc[0])
    assert hits / rules["datasets"] >= rules["min_share"]
