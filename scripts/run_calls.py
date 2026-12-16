"""Step 5: coach calls from the SAVED effects (nothing is refitted).

Usage:  python scripts/run_calls.py [--min-edge 0.02]   (after run_models.py)
Output: data/aggregates/decisions.parquet and the top situations per preset.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.calls import load_presets, make_calls  # noqa: E402


def main() -> None:
    S = load_settings()
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-edge", type=float, default=S["calls"]["min_edge"])
    args = ap.parse_args()
    out = resolve("data/aggregates")
    calls = make_calls(pd.read_parquet(out / "effects.parquet"), pd.read_parquet(out / "effects_boot.parquet"),
                       load_presets(), {**S["calls"], "min_edge": args.min_edge})
    calls.to_parquet(out / "decisions.parquet", index=False)

    situations = calls[~calls["level"].isin(["player", "overall"])]
    for preset, d in situations.groupby("preset", sort=False):
        print(f"\n=== {preset}: {d['label'].value_counts().to_dict()}")
        top = d[d["label"].isin(["PRESS", "HOLD"])].sort_values("score", key=abs, ascending=False).head(10)
        print(top[["cell", "label", "score", "lo", "hi", "n_pressed", "n_held"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
