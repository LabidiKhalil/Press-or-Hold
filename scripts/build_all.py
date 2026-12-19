"""One command from raw data to coach calls. Exits non-zero if a pass rule failed.

Usage:  python scripts/build_all.py --data-dir ../opendata/data
Output: everything in data/aggregates/ and the overlap figure in assets/.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    """Validate the entire local LFS checkout before replacing any outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=HERE.parents[1] / "opendata" / "data")
    root = parser.parse_args().data_dir.resolve()
    if not (root / "matches.json").is_file():
        parser.error("Missing matches.json. Follow README.md to clone SkillCorner with Git LFS, "
                     "then pass --data-dir PATH/TO/opendata/data.")
    for match in json.loads((root / "matches.json").read_text(encoding="utf-8")):
        mid = str(match["id"])
        track = root / "matches" / mid / f"{mid}_tracking_extrapolated.jsonl"
        if not track.is_file() or track.stat().st_size < 1_000_000:
            parser.error(f"Missing tracking for {mid}. Run git lfs pull in the opendata checkout.")
    os.environ["PYTHONUTF8"] = "1"
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(variable, "2")
    data = ["--data-dir", str(root)]
    steps = [("build_tracking.py", data), ("build_table.py", data), ("run_audit.py", []),
             ("run_models.py", data), ("run_checks.py", []), ("run_balance.py", []), ("run_calls.py", []),
             ("build_replays.py", data)]
    for script, args in steps:
        code = subprocess.run([sys.executable, str(HERE / script), *args]).returncode
        if code:
            return code                  # a crash stops the build
    print("BUILD FINISHED. Check calibration, placebo and the separate turnover verdict above.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
