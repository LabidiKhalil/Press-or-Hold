"""Step 5: coach calls from the SAVED effects (nothing is refitted).

Only robust goals (checks.json) keep their preset weight; never_weighted goals are 0.
Usage:  python scripts/run_calls.py [--min-edge 0.02]   (after run_checks.py)
Output: data/aggregates/decisions.parquet and the top situations per preset.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.calls import load_presets, make_calls, usable_presets  # noqa: E402


def main() -> None:
    S = load_settings()
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-edge", type=float, default=S["calls"]["min_edge"])
    args = ap.parse_args()
    out = resolve("data/aggregates")
    robust = json.loads((out / "checks.json").read_text(encoding="utf-8"))["robustness"]["goals"]
    weighted = [g for g, v in robust.items() if v["headline"] and g not in S["never_weighted"]]
    presets = usable_presets(load_presets(), weighted)
    print(f"Goals that may carry weight: {weighted}. Presets left: {list(presets) or 'none'}")
    if not presets:
        pd.DataFrame().to_parquet(out / "decisions.parquet")
        return
    calls = make_calls(pd.read_parquet(out / "effects.parquet"), pd.read_parquet(out / "effects_boot.parquet"),
                       presets, {**S["calls"], "min_edge": args.min_edge})
    calls.to_parquet(out / "decisions.parquet", index=False)
    wide = calls[calls["level"] != "overall"].pivot(index="cell", columns="preset", values="label")
    print(f"Situations whose call differs between presets: {int((wide.nunique(axis=1) > 1).sum())} of {len(wide)}")
    for preset, d in calls[calls["level"] != "overall"].groupby("preset", sort=False):
        print(f"\n=== {preset}: {d['label'].value_counts().to_dict()}")
        top = d[d["label"].isin(["PRESS", "HOLD"])].sort_values("score", key=abs, ascending=False).head(10)
        print(top[["cell", "label", "score", "lo", "hi", "n_pressed", "n_held"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
