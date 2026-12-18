"""Balance audit: every situation group gets a row; a group with too few rows never passes."""

import importlib.util

import pandas as pd
import pytest

from src.config import load_settings, resolve
from src.models.aipw import run_aipw
from tests.test_checks_figures import _table_and_settings

spec = importlib.util.spec_from_file_location("run_balance", resolve("scripts/run_balance.py"))
run_balance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_balance)
AGG = resolve("data/aggregates")


def test_small_group_never_passes():
    t, S = _table_and_settings(n=1500)
    t.loc[t.index[:10], "start_type"] = "goal_kick_reception"   # a 10-row group
    S = {**S, "checks": load_settings()["checks"]}
    out = run_balance.balance_table(run_aipw(t, S), S).set_index("cell")
    assert out.loc["overall", "passes"]                          # balanced synthetic data
    small = out.loc["trigger|goal_kick"]
    assert min(small["n_pressed"], small["n_held"]) < S["checks"]["balance_min_rows"] and not small["passes"]


@pytest.mark.skipif(not (AGG / "balance.csv").exists(), reason="run scripts/run_balance.py first")
def test_balance_covers_every_call_cell():
    cells = set(pd.read_parquet(AGG / "decisions.parquet")["cell"])
    assert cells <= set(pd.read_csv(AGG / "balance.csv")["cell"])
