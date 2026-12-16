"""Step 2 of the pipeline: feature audit before any model (near-duplicates, single-feature leak scan).

Usage:  python scripts/run_audit.py   (after build_table.py)
Output: data/aggregates/feature_audit.csv and a short printout.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.audit import feature_audit  # noqa: E402
from src.models.design import analysis_rows  # noqa: E402


def main() -> None:
    S = load_settings()
    out = resolve("data/aggregates")
    audit = feature_audit(analysis_rows(pd.read_parquet(out / "possessions.parquet"), S), S)
    audit.to_csv(out / "feature_audit.csv", index=False)
    corr = audit[audit["kind"] == "correlation"]
    print(f"Numeric input pairs with |r| > 0.9: {len(corr)}")
    flags = audit[(audit["kind"] == "leak_scan") & audit["flag"].eq(True)]
    print("Single-feature AUC above 0.80 (check these are not leaks):")
    print(flags[["feature", "other", "value"]].round(3).to_string(index=False) if len(flags) else "  none")


if __name__ == "__main__":
    main()
