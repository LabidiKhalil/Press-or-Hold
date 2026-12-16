"""Optional step: tracking features (needs the SkillCorner tracking files via Git LFS).

Usage:  python scripts/build_tracking.py --data-dir ../opendata/data
Output: data/aggregates/tracking_features.csv (the table build adds these columns if present).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_settings  # noqa: E402
from src.data.loader import load_events  # noqa: E402
from src.features.tracking import build_tracking_features  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, help="opendata/data folder with downloaded tracking")
    args = ap.parse_args()
    data_dir = Path(args.data_dir)
    feats = build_tracking_features(data_dir, load_events(data_dir), load_settings())
    out = Path(__file__).resolve().parents[1] / "data" / "aggregates" / "tracking_features.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    feats.to_csv(out, index=False)
    print(f"Saved {out}: {len(feats):,} possessions, "
          f"{feats['trk_nearest_def_dist'].notna().mean():.0%} with tracking features")


if __name__ == "__main__":
    main()
