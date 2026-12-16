"""One command from raw data to coach calls. Exits non-zero if a pass rule failed.

Usage:  python scripts/build_all.py --data-dir ../opendata/data
Output: everything in data/aggregates/ and the two figures in assets/.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACKING = HERE.parent / "data" / "aggregates" / "tracking_features.csv"


def main() -> int:
    data = sys.argv[1:]
    steps = [("build_table.py", data), ("run_audit.py", []), ("run_models.py", data),
             ("run_checks.py", []), ("run_calls.py", [])]
    if not TRACKING.exists():
        steps.insert(0, ("build_tracking.py", data))
    failed = []
    for script, args in steps:
        code = subprocess.run([sys.executable, str(HERE / script), *args]).returncode
        if code and script != "run_checks.py":
            return code                  # a crash stops the build
        if code:
            failed.append(script)        # a failed pass rule: finish the build, then report it
    print("BUILD FINISHED" + (f" WITH FAILED RULES in {failed}" if failed else ", all pass rules met"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
