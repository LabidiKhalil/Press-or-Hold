"""Optional replay-only rebuild after the analysis.
Reads the saved scores and a local SkillCorner data folder.
Writes compact match clips under ignored data/aggregates/replays.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.app.replays import build_replays
from src.config import load_settings, resolve


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()
    build_replays(resolve(args.data_dir), resolve("data/aggregates"), load_settings()["frames_per_second"])
