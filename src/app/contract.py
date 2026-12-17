"""Shared vocabulary and typed containers for the app.

What it does: holds the words the UI uses (labels, plain-language goal names) and the
`AppData` container that every view receives.
Input: nothing (constants), or the tables an adapter puts into `AppData`.
Output: `AppData`, with an explicit `status` ("connected" = saved outputs, "sample" = fixtures).
"""

from dataclasses import dataclass, field
from typing import Literal

import pandas as pd

Status = Literal["connected", "sample"]

LABELS = ("PRESS", "HOLD", "NO CLEAR EDGE", "NOT ENOUGH EVIDENCE")
CELL_LEVELS = ("third_x_trigger", "trigger_x_line", "trigger", "third", "overall")  # most specific first

# Thirds are stored from the ATTACKER's view; the coach reads them from the defending team's side.
THIRD_TEXT = {
    "attacking_third": "our defensive third",
    "middle_third": "the middle third",
    "defensive_third": "our attacking third",
}
TRIGGER_TEXT = {
    "back_pass": "a back pass",
    "wide_reception": "a wide reception",
    "cb_on_ball": "a centre-back on the ball",
    "after_turnover": "a turnover",
    "throw_in": "a throw-in",
    "goal_kick": "a goal kick",
}
GOAL_TEXT = {
    "regain_5s": "Win the ball back within 5 s",
    "ladder_regain_5_15s": "Win it back between 5 and 15 s",
    "forced_loss_indirect": "Force a lost ball (not a tackle)",
    "forced_back_or_long": "Force a backward or long pass",
    "pushed_wide": "Push the attack wide",
    "ladder_advanced": "Stop the attack advancing 10 m or shooting",
    "epv_delta": "Reduce the attack's expected possession value",
    "shot_15s": "Concede no shot within 15 s",
    "dangerous_pass": "Prevent a dangerous pass",
}


@dataclass
class AppData:
    """Everything the views read. Built once by an adapter; the views never touch files."""

    status: Status
    note: str                                  # one line shown under the data badge
    provenance: list[dict]                     # one row per source: name, rows, saved_at
    matches: pd.DataFrame                      # match_id, date, home_id, away_id
    team_names: dict[int, str]
    player_names: dict[int, str]
    situations: pd.DataFrame                   # one opponent reception per row (event data)
    decisions: pd.DataFrame                    # preset x cell calls (saved)
    effects: pd.DataFrame                      # cell x goal effects with ranges (saved)
    boot: pd.DataFrame | None                  # saved bootstrap draws (only needed for custom weights)
    robust_goals: dict[str, bool]              # goal -> may carry weight in a call
    settings: dict                             # presets, rules, triggers, goal signs
    notes: list[str] = field(default_factory=list)   # schema mismatches and assumptions found by the adapter

    @property
    def is_sample(self) -> bool:
        return self.status == "sample"

    def team(self, team_id: int) -> str:
        return self.team_names.get(int(team_id), f"Team {int(team_id)}")

    def player(self, player_id: float) -> str:
        return self.player_names.get(int(player_id), f"Player {int(player_id)}")
