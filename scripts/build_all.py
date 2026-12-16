"""One command from data to coach calls.

Usage:  python scripts/build_all.py [--data-dir ../opendata/data]
Output: everything in data/aggregates/ and the two figures in assets/.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    data = sys.argv[1:]  # only the first two steps read the raw data
    for script, args in [("build_table.py", data), ("run_models.py", data), ("run_checks.py", []), ("run_calls.py", [])]:
        subprocess.run([sys.executable, str(HERE / script), *args], check=True)


if __name__ == "__main__":
    main()
