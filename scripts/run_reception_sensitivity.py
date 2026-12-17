"""Check the advance-or-shot result without presses starting before reception.
Read the main possession table and refit on the restricted sample.
Print the press-minus-hold estimate and match-bootstrap range without saving over main results.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_settings, resolve  # noqa: E402
from src.models.aipw import run_aipw  # noqa: E402
from src.models.checks import ate_with_range  # noqa: E402
from src.models.design import analysis_rows  # noqa: E402


def from_reception(rows: pd.DataFrame) -> pd.DataFrame:
    """Keep simultaneous starts, later starts and possessions with no engagement."""
    before = rows["first_engagement_frame"].lt(rows["frame_start"]).fillna(False)
    return rows.loc[~before].reset_index(drop=True)


def main() -> None:
    """Refit both treatment and outcome models after excluding early starts."""
    settings = load_settings()
    rows = analysis_rows(pd.read_parquet(resolve("data/aggregates/possessions.parquet")), settings)
    subset = from_reception(rows)
    goal = "ladder_advanced"
    scores = run_aipw(subset, settings, goals=[goal])
    result = ate_with_range(scores, settings)[goal]
    print(f"Sensitivity only, {len(rows) - len(subset)} excluded before refitting. "
          f"After trimming: {result['n_pressed']} pressed, {result['n_held']} held. "
          f"{goal}: {100 * result['effect']:.2f} percentage points "
          f"(95% range {100 * result['lo']:.2f} to {100 * result['hi']:.2f}).")


if __name__ == "__main__":
    main()
