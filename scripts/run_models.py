"""Step 3 of the pipeline: models -> AIPW scores -> effects -> figures (main treatment definition).

Usage:  python scripts/run_models.py --data-dir ../opendata/data   (after run_audit.py)
Output: data/aggregates/{scores,effects,effects_boot}.parquet, models.json, assets/*.png
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.config import load_settings, resolve  # noqa: E402
from src.data.loader import load_events  # noqa: E402
from src.models.aipw import run_aipw  # noqa: E402
from src.models.design import analysis_rows  # noqa: E402
from src.models.effects import compute_effects  # noqa: E402
from src.models.propensity import calibration_table, propensity_quality  # noqa: E402
from src.visualization.figures import effects_figure, overlap_figure  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", help="same folder as for build_table.py (player names)")
    args = ap.parse_args()
    S = load_settings()
    out = resolve("data/aggregates")
    table = pd.read_parquet(out / "possessions.parquet")
    rows = analysis_rows(table, S)
    audit = pd.read_csv(out / "feature_audit.csv")
    drop = audit.loc[audit["kind"].eq("correlation") & audit["baseline_drop"].eq(True), "other"].tolist() \
        if "baseline_drop" in audit else []

    report = {"rows_compared": len(rows), "status_counts": table["status_main"].value_counts().to_dict(),
              "no_tracking": int(table["trk_x"].isna().sum()), "baseline_drop": drop, "variants": {}}
    runs = {}
    for kind in ["boosting", "baseline"]:
        info: dict = {}
        s = run_aipw(rows, S, kind=kind, drop=drop if kind == "baseline" else (), report=info)
        info.update(propensity=propensity_quality(s["treated"], s["propensity"]),
                    propensity_raw=propensity_quality(s["treated"], s["propensity_raw"]),
                    dropped_by_trim=int((~s["kept"]).sum()),
                    calibration=calibration_table(s["treated"], s["propensity"]).to_dict("records"))
        report["variants"][kind], runs[kind] = info, s
        print(f"{kind:9s} AUC={info['propensity']['auc']:.3f} Brier={info['propensity']['brier']:.3f} "
              f"(raw {info['propensity_raw']['brier']:.3f}, {info['calibration_method']}) "
              f"trimmed={info['dropped_by_trim']}")

    scores = runs["boosting"]
    events = load_events(Path(args.data_dir) if args.data_dir else resolve(S["data"]["dir"]))
    names = dict(events[["player_id", "player_name"]].dropna().drop_duplicates("player_id")
                 .itertuples(index=False, name=None))
    effects, boot = compute_effects(scores, S, {int(k): v for k, v in names.items()})
    scores.to_parquet(out / "scores.parquet", index=False)
    effects.to_parquet(out / "effects.parquet", index=False)
    boot.to_parquet(out / "effects_boot.parquet", index=False)
    (out / "models.json").write_text(json.dumps(report, indent=1, default=float), encoding="utf-8")
    resolve("assets").mkdir(exist_ok=True)
    overlap_figure(scores, S["models"]["trim"], resolve("assets/overlap.png"))
    effects_figure(effects, resolve("assets/effects_by_trigger.png"))
    print(f"Saved scores ({len(scores)} rows), effects ({effects['cell'].nunique()} cells), models.json, figures.")


if __name__ == "__main__":
    main()
