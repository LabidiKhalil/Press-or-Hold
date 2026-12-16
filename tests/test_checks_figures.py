"""Checks and figures on synthetic data. Output: pass/fail."""

import numpy as np

from src.config import load_settings
from src.models.aipw import run_aipw
from src.models.checks import backups, placebo, shuffle_within_match, timing, turnover_split
from src.models.effects import compute_effects
from src.visualization.figures import effects_figure, overlap_figure
from tests.synth import make_settings, make_table

BASE = load_settings()


def _table_and_settings():
    t = make_table(n=2000)
    t = t.assign(third="middle_third", received_from="backward", channel="center", role="CB",
                 start_type="recovery", defending_phase="chaotic", last_line_height=30.0,
                 first_presser_id=1.0, frame_start=0, frame_end=20)
    return t, make_settings(BASE)


def test_placebo_kills_a_real_effect():
    t, S = _table_and_settings()
    fake = shuffle_within_match(t, 1)
    assert fake.groupby("match_id")["pressed"].sum().equals(t.groupby("match_id")["pressed"].sum())
    assert abs(placebo(t, S)["regain_5s"]["effect"]) < 0.05
    assert timing(t, S)["held"]["median_seconds"] == 2.0


def test_backups_use_their_own_treatment_and_small_groups_are_skipped():
    t, S = _table_and_settings()
    t = t.assign(pressed_within_2s=t["pressed"], pressed_excl_other=~t["pressed"])
    out = backups(t, S)
    assert set(out) == {"pressed_within_2s", "pressed_excl_other", "trim_0.10", "with_phase_labels"}
    flipped = out["pressed_excl_other"]["ate"]["regain_5s"]["effect"]
    assert flipped < 0 < out["pressed_within_2s"]["ate"]["regain_5s"]["effect"]
    scores = run_aipw(t, S)
    scores.loc[scores.index[20:], "pressed"] = True                # almost nobody held
    assert turnover_split(scores, S) == []


def test_figures_are_written(tmp_path):
    t, S = _table_and_settings()
    scores = run_aipw(t, S)
    effects, _ = compute_effects(scores, {**S, "goals": {"regain_5s": 1}}, names={})
    overlap_figure(scores, S["models"]["trim"], tmp_path / "a.png")
    effects_figure(effects.assign(goal=np.where(effects["goal"] == "regain_5s", "regain_5s", "shot_15s")),
                   tmp_path / "b.png")
    assert (tmp_path / "a.png").stat().st_size > 0 and (tmp_path / "b.png").stat().st_size > 0
