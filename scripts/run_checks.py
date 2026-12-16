"""Step 4: placebo, backup definitions, direction check, after-turnover split, timing.

Usage:  python scripts/run_checks.py   (after run_models.py)
Output: data/aggregates/checks.json and a plain-words printout.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.checks import ate_with_range, backups, placebo, timing, turnover_split  # noqa: E402


def show(title: str, ate: dict) -> None:
    print(f"\n{title}")
    for goal, r in ate.items():
        print(f"  {goal:20s} {r['effect']:+.4f}  95% [{r['lo']:+.4f}, {r['hi']:+.4f}]  ({r['effect_in_sd']:+.3f} SD)")


def main() -> None:
    S = load_settings()
    out = resolve("data/aggregates")
    table = pd.read_parquet(out / "possessions.parquet")
    scores = pd.read_parquet(out / "scores.parquet")
    checks = {"dropped_by_trim": int((~scores["kept"]).sum()), "rows": len(scores),
              "overall": ate_with_range(scores, S), "placebo": placebo(table, S),
              "backups": backups(table, S), "turnover": turnover_split(scores, S),
              "timing": timing(table, S)}
    (out / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")

    print(f"Overlap: {checks['dropped_by_trim']} of {checks['rows']} possessions trimmed "
          f"({checks['dropped_by_trim'] / checks['rows']:.1%}).")
    show("Overall effect of pressing (pressed minus held, raw units):", checks["overall"])
    show("Placebo (treatment shuffled within match; should be about 0):", checks["placebo"])
    print("  PLACEBO OK" if all(r["ok"] for r in checks["placebo"].values()) else "  PLACEBO FAILED")
    for name, run in checks["backups"].items():
        show(f"Backup: {name} ({run['dropped']} trimmed)", run["ate"])
    print("\nRegain effect after interception/recovery, by group:")
    print(pd.DataFrame(checks["turnover"]).to_string(index=False))
    print("\nTiming warning (length of possession):", checks["timing"])


if __name__ == "__main__":
    main()
