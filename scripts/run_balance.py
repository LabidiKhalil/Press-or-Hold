"""Balance audit for every situation group (same rule that made turnovers "discussion only").

Input: data/aggregates/scores.parquet (saved propensities; no model is refitted), configs.
Output: data/aggregates/balance.csv (cell, n_pressed, n_held, max_smd, worst_feature, passes)
and a printed table. A group passes if every weighted standardised mean difference is below
checks.turnover.max_smd AND both arms have at least checks.balance_min_rows kept rows.
Usage:  python scripts/run_balance.py   (after run_checks.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.models.effects import cell_masks  # noqa: E402
from src.models.turnover import balance  # noqa: E402


def balance_table(scores: pd.DataFrame, settings: dict) -> pd.DataFrame:
    max_smd, min_rows = settings["checks"]["turnover"]["max_smd"], settings["checks"]["balance_min_rows"]
    s = scores[scores["kept"]].reset_index(drop=True)
    rows = []
    for meta, mask in cell_masks(s, settings, names={}):
        if meta["level"] == "player":
            continue
        g = s[mask]
        n_p, n_h = int(g["treated"].sum()), int((~g["treated"]).sum())
        smd = balance(g, settings) if min(n_p, n_h) >= 2 else pd.DataFrame(columns=["feature", "smd"])
        worst = smd.iloc[0] if len(smd) else {"feature": "", "smd": float("nan")}
        rows.append({"cell": "|".join(str(v) for k, v in meta.items()), "n_pressed": n_p, "n_held": n_h,
                     "max_smd": abs(float(worst["smd"])), "worst_feature": worst["feature"],
                     "passes": bool(min(n_p, n_h) >= min_rows and abs(float(worst["smd"])) < max_smd)})
    return pd.DataFrame(rows)


def main() -> None:
    S = load_settings()
    out = resolve("data/aggregates")
    table = balance_table(pd.read_parquet(out / "scores.parquet"), S)
    table.to_csv(out / "balance.csv", index=False)
    print(table.assign(max_smd=table["max_smd"].round(3)).to_string(index=False))
    print(f"\nGroups that pass: {int(table['passes'].sum())} of {len(table)}")


if __name__ == "__main__":
    main()
