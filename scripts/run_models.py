"""Step 2-3 of the pipeline: models -> AIPW scores -> effects -> figures.

Usage:  python scripts/run_models.py --data-dir ../opendata/data   (after build_table.py)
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
from src.models.checks import ate_with_range  # noqa: E402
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
    has_tracking = "trk_nearest_def_dist" in table.columns

    report = {"rows": len(table), "tracking_available": has_tracking, "variants": {}}
    runs = {}
    for tracking in ([True, False] if has_tracking else [False]):
        for kind in ["boosting", "baseline"]:
            name = f"{kind}{'_tracking' if tracking else '_events_only'}"
            errors: dict = {}
            s = run_aipw(table, S, tracking=tracking, kind=kind, report=errors)
            quality = propensity_quality(s["pressed"], s["propensity"])
            report["variants"][name] = {
                "propensity": quality, "outcomes": errors, "dropped_by_trim": int((~s["kept"]).sum()),
                "calibration": calibration_table(s["pressed"], s["propensity"]).to_dict("records"),
                "ate": ate_with_range(s, S)}
            runs[name] = s
            print(f"{name:24s} AUC={quality['auc']:.3f} Brier={quality['brier']:.3f} "
                  f"dropped={report['variants'][name]['dropped_by_trim']}")

    headline = "boosting_tracking" if has_tracking else "boosting_events_only"
    report["headline"] = headline
    scores = runs[headline]
    events = load_events(Path(args.data_dir) if args.data_dir else resolve(S["data"]["dir"]))
    names = dict(events[["player_id", "player_name"]].dropna().drop_duplicates("player_id")
                 .itertuples(index=False, name=None))
    effects, boot = compute_effects(scores, S, {int(k): v for k, v in names.items()})

    scores.to_parquet(out / "scores.parquet", index=False)
    effects.to_parquet(out / "effects.parquet", index=False)
    boot.to_parquet(out / "effects_boot.parquet", index=False)
    (out / "models.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    resolve("assets").mkdir(exist_ok=True)
    overlap_figure(scores, S["models"]["trim"], resolve("assets/overlap.png"))
    effects_figure(effects, resolve("assets/effects_by_trigger.png"))
    print(f"Headline: {headline}. Saved scores, effects ({effects['cell'].nunique()} cells), models.json, figures.")


if __name__ == "__main__":
    main()
