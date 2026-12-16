"""Step 4: pass rules (configs/checks.yaml) and robustness. Exits non-zero if a rule fails.

Checks: calibration after recalibration, 20 placebo shuffles, the 5 treatment definitions
(robustness rule -> which goals are headlines), extra sensitivities (late presses as held,
trim 0.10), feature-group ablation, leave-one-match-out, the after-turnover test, loss rates.
Usage:  python scripts/run_checks.py   (after run_models.py)
Output: data/aggregates/checks.json, loo.csv and a plain-words printout.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.aipw import run_aipw  # noqa: E402
from src.models.checks import (ate_with_range, calibration_rule, leave_one_match_out, loss_rates,  # noqa: E402
                               placebo, robustness)
from src.models.design import GROUPS, analysis_rows  # noqa: E402
from src.models.turnover import turnover_test  # noqa: E402


def show(title: str, ate: dict) -> None:
    print(f"\n{title}")
    for goal, r in ate.items():
        print(f"  {goal:22s} {r['effect']:+.4f}  95% [{r['lo']:+.4f}, {r['hi']:+.4f}]  ({r['effect_in_sd']:+.3f} SD)")


def main() -> int:
    S = load_settings()
    out = resolve("data/aggregates")
    table = pd.read_parquet(out / "possessions.parquet")
    scores = pd.read_parquet(out / "scores.parquet")
    rows = analysis_rows(table, S)
    main_ate = ate_with_range(scores, S)
    robust, by_def = robustness(table, S, scores)
    extra = {"late_as_held": run_aipw(analysis_rows(table, S, late_as_held=True), S),
             "trim_0.10": run_aipw(rows, S, trim=[0.10, 0.90])}
    ablation = {f"without_{g}": ate_with_range(run_aipw(rows, S, groups=[x for x in GROUPS if x != g]), S)
                for g in GROUPS}
    checks = {
        "rows_compared": len(scores), "trimmed": int((~scores["kept"]).sum()),
        "status_counts": table["status_main"].value_counts().to_dict(),
        "calibration": calibration_rule(scores, S["checks"]["calibration"]),
        "overall": main_ate, "robustness": robust,
        "sensitivity": {k: ate_with_range(v, S) for k, v in extra.items()}, "ablation": ablation,
        "placebo": placebo(rows, S, main_ate), "loss_rates": loss_rates(table),
        "turnover": turnover_test(scores, by_def["excl_other"], S),
    }
    leave_one_match_out(scores, list(main_ate)).to_csv(out / "loo.csv", index=False)
    (out / "checks.json").write_text(json.dumps(checks, indent=1, default=str), encoding="utf-8")

    print(f"Compared {checks['rows_compared']} possessions; trimmed {checks['trimmed']}. Status: {checks['status_counts']}")
    show("Overall effect of a press that starts after the pass (main definition):", main_ate)
    print("\nHeadline goals (agree in 4 of 5 definitions):",
          [g for g, v in robust["goals"].items() if v["headline"]])
    print("Loss rates:", checks["loss_rates"])
    print(f"After-turnover verdict: {checks['turnover']['verdict']}")
    failed = [name for name, ok in [("calibration", checks["calibration"]["ok"])]
              + [(f"placebo:{g}", v["ok"]) for g, v in checks["placebo"].items()] if not ok]
    print("\nPASS RULES:", "all passed" if not failed else f"FAILED {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
