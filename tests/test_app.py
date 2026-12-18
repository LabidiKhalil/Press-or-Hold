"""Tests for the read-only app layer: fixtures follow the schema, calls look up cells, views run."""

from pathlib import Path

import pytest

from src.app.adapter import NEEDED, load_app_data
from src.app.contract import GOAL_TEXT, LABELS
from src.app.situations import pick_call
from src.app.weights import effective

APP = Path(__file__).resolve().parents[1] / "src" / "app"


@pytest.fixture(scope="module")
def sample():
    return load_app_data("sample")


def test_sample_matches_schema(sample):
    assert sample.is_sample
    assert set(NEEDED["decisions.parquet"]) <= set(sample.decisions.columns)
    assert set(NEEDED["effects.parquet"]) <= set(sample.effects.columns)
    assert set(sample.decisions["label"]) <= set(LABELS)


def test_pick_call_prefers_specific_cell_with_evidence(sample):
    dec = sample.decisions[sample.decisions.preset == "Balanced"].set_index("cell")
    row = sample.situations.iloc[0]
    call = pick_call(row, dec)
    assert call is not None and call.label in LABELS and call.label != "NOT ENOUGH EVIDENCE"


def test_effective_weights_drop_unstable_goals(sample):
    w = {g: 1.0 for g in GOAL_TEXT}
    sample.robust_goals = {g: g != "regain_5s" for g in GOAL_TEXT}
    eff = effective(sample, w)
    assert eff["regain_5s"] == 0 and abs(sum(eff.values()) - 1) < 1e-9


def test_missing_tables_fall_back_to_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("XPRESS_OPENDATA", str(tmp_path))
    assert load_app_data("sample").is_sample


@pytest.mark.slow  # starts a Streamlit app; run with `pytest -m slow`
def test_streamlit_hosts_sample_workspace():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP / "main.py"), default_timeout=120)
    at.query_params["sample"] = "1"
    at.run()
    assert not at.exception
    assert at.get("iframe")


def test_module_sizes():
    long = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in APP.glob("*.py")
            if len(p.read_text(encoding="utf-8").splitlines()) > 150}
    assert not long, long


def test_playbook_never_reaches_the_build():
    """Coaching notes are football text: only the app may read configs/playbook.yaml."""
    from src.config import load_settings
    root = APP.parents[1]
    readers = [p for p in [*root.glob("scripts/*.py"), *root.glob("src/**/*.py")]
               if "playbook" in p.read_text(encoding="utf-8") and p.parent != APP]
    assert not readers, readers
    assert "playbook" not in load_settings()
