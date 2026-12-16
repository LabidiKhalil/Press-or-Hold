"""Checks, the turnover test and the figures, on synthetic data. Output: pass/fail."""

import numpy as np

from src.config import load_settings
from src.models.aipw import run_aipw
from src.models.checks import (calibration_rule, leave_one_match_out, placebo, placebo_verdict, robustness,
                               shuffle_within_match)
from src.models.effects import compute_effects
from src.models.turnover import turnover_test
from src.visualization.figures import effects_figure, overlap_figure
from tests.synth import make_settings, make_table

BASE = load_settings()


def _table_and_settings(n=2000):
    t = make_table(n=n)
    status = np.where(t["treated"], "pressed", "held")
    t = t.assign(third_dt="middle_third", received_from="backward", channel_dt="center", role="CB",
                 start_type=np.where(np.arange(n) % 2, "recovery", "pass_interception"), trk_x=t["x"],
                 trk_last_line_height=30.0, trk_nearest_def_id=1.0, trk_def_near_ball_10m=np.arange(n) % 5,
                 **{f"status_{d}": status for d in BASE["treatment"]["definitions"]})
    S = make_settings(BASE)
    S["checks"] = {**S["checks"], "placebo": {**S["checks"]["placebo"], "shuffles": 10}}
    return t, S


def test_placebo_shuffle_keeps_match_totals_and_kills_the_effect():
    t, S = _table_and_settings()
    fake = shuffle_within_match(t, 1)
    assert fake.groupby("match_id")["treated"].sum().equals(t.groupby("match_id")["treated"].sum())
    real = {"regain_5s": {"effect": 0.10, "sd": 0.49}}
    per_goal = placebo(t, S, real)
    assert placebo_verdict(per_goal, S["checks"]["placebo"])["pooled_false_positive_share"] <= 0.20  # 10 shuffles, 1 goal: noisy
    assert not placebo_verdict({"a": {"false_positive_share": 0.3, "mean_ok": True}}, {"max_false_positive": 0.1})["ok"]
    out = per_goal["regain_5s"]
    assert abs(out["mean"]) < 0.05 and out["old_rule_real_outside"] and out["false_positive_share"] <= 0.20


def test_robustness_rule_and_calibration_rule():
    t, S = _table_and_settings()
    main = run_aipw(t, S)
    robust, scores = robustness(t, S, main)
    assert robust["goals"]["regain_5s"]["headline"] and len(robust["goals"]["regain_5s"]["agree"]) == 5
    assert calibration_rule(main, S["checks"]["calibration"])["ok"]
    loo = leave_one_match_out(main, ["regain_5s"])
    assert len(loo) == 20 and (loo["regain_5s"] > 0).all()


def test_turnover_test_reports_every_part():
    t, S = _table_and_settings()
    main = run_aipw(t, S)
    out = turnover_test(main, main, S)
    assert out["a_ok"] and out["d_loo_same_sign"] == 20
    assert {"b_max_smd", "c_splits", "e_held_loose_share", "verdict"} <= set(out)
    assert out["verdict"] == ("KEEP (exploratory)" if out["b_ok"] else "DROP")


def test_figures_are_written(tmp_path):
    t, S = _table_and_settings()
    scores = run_aipw(t, S)
    effects, _ = compute_effects(scores, S, names={})
    overlap_figure(scores, S["models"]["trim"], tmp_path / "a.png")
    effects_figure(effects.assign(goal=np.where(effects["goal"] == "regain_5s", "regain_5s", "ladder_advanced")),
                   tmp_path / "b.png")
    assert (tmp_path / "a.png").stat().st_size > 0 and (tmp_path / "b.png").stat().st_size > 0
