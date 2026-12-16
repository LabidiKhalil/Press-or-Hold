"""Builds the analysis table: one row = one opponent open-play possession at reception.

What it does: keeps open-play player possessions, marks each as pressed or held
(treatment), adds the decision-time features and the outcomes.
Input: events (from data.load_events) and match info (from data.load_match_info).
Output: the `possessions` table described in docs/data_schema.md.
Banned "pressure" columns are never copied into the table.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.features.outcomes import add_outcomes

ID_COLUMNS = ["match_id", "event_id", "period", "frame_start", "frame_end",
              "attacking_team_id", "defending_team_id", "player_id", "player_name"]
TREATMENT_COLUMNS = ["pressed", "pressed_within_2s", "pressed_excl_other",
                     "n_engagements", "first_engagement_subtype", "first_presser_id"]
OUTCOME_COLUMNS = ["regain_5s", "shot_15s", "forced_backward", "epv_delta", "loses_ball",
                   "forced_back_or_long", "pushed_wide", "options_tight_end", "dangerous_pass"]


def _treatment(poss: pd.DataFrame, events: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Link on-ball engagements to the possession they pressed."""
    eng = events[events["event_type"].eq("on_ball_engagement")].copy()
    eng = eng.dropna(subset=["associated_player_possession_event_id"])
    eng["poss_event_id"] = eng["associated_player_possession_event_id"].astype(str)
    eng = eng.sort_values("frame_start")
    keys = ["match_id", "poss_event_id"]
    agg = eng.groupby(keys).agg(
        n_engagements=("event_id", "size"),
        first_engagement_frame=("frame_start", "min"),
        first_engagement_subtype=("event_subtype", "first"),
        first_presser_id=("player_id", "first"),
        n_not_excluded=("event_subtype", lambda s: (s != settings["treatment"]["excluded_subtype"]).sum()),
    ).reset_index()
    out = poss.merge(agg, left_on=["match_id", "event_id"], right_on=keys, how="left").drop(columns="poss_event_id")
    within = settings["treatment"]["within_seconds"] * settings["frames_per_second"]
    out["n_engagements"] = out["n_engagements"].fillna(0).astype(int)
    out["pressed"] = out["n_engagements"] > 0
    out["pressed_within_2s"] = (out["first_engagement_frame"] - out["frame_start"]) <= within
    out["pressed_excl_other"] = out["n_not_excluded"].fillna(0) > 0
    return out.drop(columns=["first_engagement_frame", "n_not_excluded"])


def _features(poss: pd.DataFrame, matches: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Decision-time features. Event x/y already point in the attacking direction;
    we only rescale them to a standard 105 x 68 pitch."""
    df = poss.merge(matches[["match_id", "pitch_length", "pitch_width", "home_team_id", "away_team_id"]],
                    on="match_id", how="left")
    df["x"] = df["x_start"] * settings["pitch"]["length"] / df["pitch_length"]
    df["y"] = df["y_start"] * settings["pitch"]["width"] / df["pitch_width"]
    df["attacking_team_id"] = df["team_id"]
    df["defending_team_id"] = np.where(df["team_id"].eq(df["home_team_id"]), df["away_team_id"], df["home_team_id"])
    role_of = {pos: role for role, positions in settings["roles"].items() for pos in positions}
    df["role"] = df["player_position"].map(role_of).fillna("other")
    df["third"] = df["third_start"]
    df["channel"] = df["channel_start"]
    df["received_from"] = df["pass_direction_received"].fillna("not_a_pass")
    # Length of the pass he RECEIVED (known at reception). Empty if no pass.
    df["pass_range_received"] = df["pass_range_received"].fillna("not_a_pass")
    df["n_defenders_goal_side"] = df["n_opponents_ahead_start"]
    df["last_line_height"] = df["last_defensive_line_height_start"]
    df["defending_phase"] = df["team_out_of_possession_phase_type"]
    df["organised_defense"] = df["organised_defense"].map({True: "yes", False: "no"}).fillna("unknown")
    df["minute"] = df["minute_start"]
    return df


def feature_columns(settings: dict) -> list[str]:
    return settings["features"]["numeric"] + settings["features"]["categorical"]


def check_no_banned(columns, settings: dict) -> None:
    """Raise if any column name starts with a banned (pressure) prefix."""
    bad = [c for c in columns if any(str(c).startswith(p) for p in settings["banned_feature_prefixes"])]
    if bad:
        raise ValueError(f"Banned pressure columns found (they would leak the treatment): {bad}")


def build_possession_table(events: pd.DataFrame, matches: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Return the analysis table (see docs/data_schema.md)."""
    poss = events[events["event_type"].eq("player_possession")]
    poss = add_outcomes(poss, settings)  # needs all possessions, incl. set pieces, to look ahead
    poss = poss[~poss["start_type"].isin(settings["excluded_start_types"])]
    poss = _treatment(poss, events, settings)
    poss = _features(poss, matches, settings)
    poss = poss.dropna(subset=["x", "y"])  # a handful of possessions have no location
    labels = settings["features"]["phase_labels"]   # descriptive only, never model inputs
    table = poss[ID_COLUMNS + feature_columns(settings) + labels + TREATMENT_COLUMNS + OUTCOME_COLUMNS]
    check_no_banned(table.columns, settings)
    return table.reset_index(drop=True)


def add_tracking(table: pd.DataFrame, path, settings: dict) -> pd.DataFrame:
    """Join the tracking features if the file exists (the build also works without it)."""
    if not Path(path).exists():
        return table
    cols = settings["features"]["tracking"] + ["trk_nearest_def_id"]  # the id is NOT a feature
    trk = pd.read_csv(path)[["match_id", "event_id"] + cols]
    out = table.merge(trk, on=["match_id", "event_id"], how="left", validate="one_to_one")
    check_no_banned(out.columns, settings)
    return out
