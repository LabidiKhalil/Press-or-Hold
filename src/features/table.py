"""Builds the analysis table: one row = one opponent open-play possession at reception.

What it does: keeps open-play player possessions, sets the decision time (ball leaves
the passer), labels each possession by WHEN a press started (already / pressed / late /
held) under each treatment definition, adds features and outcomes.
Input: events (from data.load_events), match info, the tracking features file.
Output: the `possessions` table described in docs/data_schema.md.
Banned "pressure" columns are never copied into the table.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.features.clock import decision_frames
from src.features.outcomes import add_outcomes
from src.features.tracking import FEATURES as TRACKING_COLUMNS

ID_COLUMNS = ["match_id", "event_id", "period", "frame_start", "frame_end", "decision_frame",
              "decision_fallback", "attacking_team_id", "defending_team_id", "player_id", "player_name"]
EVENT_COLUMNS = ["x", "y", "pass_distance_received", "n_defenders_goal_side", "last_line_height", "minute",
                 "third", "channel", "start_type", "received_from", "pass_range_received", "role",
                 "game_state", "defending_phase", "organised_defense"]
TREATMENT_COLUMNS = ["pressed", "pressed_within_2s", "pressed_excl_other", "n_engagements",
                     "first_engagement_subtype", "first_presser_id", "first_engagement_frame"]
OUTCOME_COLUMNS = ["regain_2s", "regain_5s", "regain_10s", "regain_15s", "regain_20s", "ladder_regain_5_15s",
                   "ladder_contained", "ladder_advanced", "shot_15s", "forced_backward", "epv_delta",
                   "loses_ball", "direct_win", "forced_loss_indirect", "forced_back_or_long", "pushed_wide",
                   "options_tight_end", "dangerous_pass"]


def press_status(eng_frames: list, decision: float, reception: float, window_frames: float) -> str:
    """already: a press started before the decision time; pressed: started in the window;
    late: only after the window; held: no press at all."""
    if not eng_frames:
        return "held"
    if min(eng_frames) < decision:
        return "already"
    return "pressed" if min(eng_frames) <= reception + window_frames else "late"


def add_status(df: pd.DataFrame, eng: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """One status column per treatment definition: status_<name>."""
    fps = settings["frames_per_second"]
    early = settings["clock"]["early_seconds"] * fps
    keys = list(zip(df["match_id"], df["event_id"]))
    for name, d in settings["treatment"]["definitions"].items():
        e = eng[eng["event_subtype"] != d["exclude_subtype"]] if "exclude_subtype" in d else eng
        frames = e.groupby(["match_id", "poss_event_id"])["frame_start"].apply(list).to_dict()
        decision = df["decision_frame"] - (early if d.get("earlier") else 0)
        df[f"status_{name}"] = [press_status(frames.get(k, []), dt, rec, d["window_seconds"] * fps)
                                for k, dt, rec in zip(keys, decision, df["frame_start"])]
    return df


def _treatment(poss: pd.DataFrame, eng: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Round-1 descriptive columns (any engagement during the possession) + the new status."""
    agg = eng.sort_values("frame_start").groupby(["match_id", "poss_event_id"]).agg(
        n_engagements=("event_id", "size"), first_engagement_frame=("frame_start", "min"),
        first_engagement_subtype=("event_subtype", "first"), first_presser_id=("player_id", "first"),
        n_not_other=("event_subtype", lambda s: (s != "other").sum()),
        direct=("end_type", lambda s: s.isin(settings["treatment"]["direct_results"]).any()),
    ).reset_index()
    out = poss.merge(agg, left_on=["match_id", "event_id"], right_on=["match_id", "poss_event_id"], how="left")
    out["n_engagements"] = out["n_engagements"].fillna(0).astype(int)
    out["pressed"] = out["n_engagements"] > 0
    out["pressed_within_2s"] = (out["first_engagement_frame"] - out["frame_start"]) <= 2 * settings["frames_per_second"]
    out["pressed_excl_other"] = out["n_not_other"].fillna(0) > 0
    # A tackle is a press AND a loss by definition: split it off from losses the press only forced.
    out["direct_win"] = out["direct"].eq(True)
    out["forced_loss_indirect"] = out["loses_ball"] & ~out["direct_win"]
    return add_status(out, eng, settings)


def _features(df: pd.DataFrame, matches: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Event features (rescaled to 105 x 68). Reception-time ones stay descriptive (configs/features.yaml)."""
    df = df.merge(matches[["match_id", "pitch_length", "pitch_width", "home_team_id", "away_team_id"]],
                  on="match_id", how="left")
    df["x"] = df["x_start"] * settings["pitch"]["length"] / df["pitch_length"]
    df["y"] = df["y_start"] * settings["pitch"]["width"] / df["pitch_width"]
    df["attacking_team_id"] = df["team_id"]
    df["defending_team_id"] = np.where(df["team_id"].eq(df["home_team_id"]), df["away_team_id"], df["home_team_id"])
    role_of = {pos: role for role, positions in settings["roles"].items() for pos in positions}
    df["role"] = df["player_position"].map(role_of).fillna("other")
    df["third"], df["channel"] = df["third_start"], df["channel_start"]
    df["received_from"] = df["pass_direction_received"].fillna("not_a_pass")
    df["pass_range_received"] = df["pass_range_received"].fillna("not_a_pass")
    df["n_defenders_goal_side"] = df["n_opponents_ahead_start"]
    df["last_line_height"] = df["last_defensive_line_height_start"]
    df["defending_phase"] = df["team_out_of_possession_phase_type"]
    df["organised_defense"] = df["organised_defense"].map({True: "yes", False: "no"}).fillna("unknown")
    df["minute"] = df["minute_start"]
    return df


def zones(x: pd.Series, y: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Third and channel from a position (attacking towards +x, y > 0 = left), 105 x 68 pitch."""
    third = pd.cut(x, [-np.inf, -17.5, 17.5, np.inf], labels=["defensive_third", "middle_third", "attacking_third"])
    # lines at the 6-yard box (+-9.16 m) and the penalty box (+-20.16 m)
    channel = pd.cut(y, [-np.inf, -20.16, -9.16, 9.16, 20.16, np.inf],
                     labels=["wide_right", "half_space_right", "center", "half_space_left", "wide_left"])
    return third.astype(str).where(x.notna()), channel.astype(str).where(y.notna())


def add_tracking(table: pd.DataFrame, path, settings: dict) -> pd.DataFrame:
    """Join the decision-time tracking features (required: every position comes from them)."""
    if not Path(path).exists():
        raise FileNotFoundError(f"{path} missing: run scripts/build_tracking.py --data-dir <opendata/data> first")
    cols = [c + s for s in ["", "_early"] for c in TRACKING_COLUMNS]
    out = table.merge(pd.read_csv(path)[["match_id", "event_id"] + cols], on=["match_id", "event_id"],
                      how="left", validate="one_to_one")
    for s in ["", "_early"]:
        out[f"third_dt{s}"], out[f"channel_dt{s}"] = zones(out[f"trk_x{s}"], out[f"trk_y{s}"])
    check_no_banned(out.columns, settings)
    return out


def check_no_banned(columns, settings: dict) -> None:
    """Raise if any column name starts with a banned (pressure) prefix."""
    bad = [c for c in columns if any(str(c).startswith(p) for p in settings["banned_feature_prefixes"])]
    if bad:
        raise ValueError(f"Banned pressure columns found (they would leak the treatment): {bad}")


def build_possession_table(events: pd.DataFrame, matches: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Return the analysis table (see docs/data_schema.md)."""
    poss = events[events["event_type"].eq("player_possession")]
    poss = add_outcomes(poss, settings)  # needs all possessions, incl. set pieces, to look ahead
    clock = pd.concat([decision_frames(g, settings) for _, g in poss.groupby("match_id")])
    poss[["decision_frame", "decision_fallback"]] = clock[["decision_frame", "decision_fallback"]]
    poss = poss[~poss["start_type"].isin(settings["excluded_start_types"])]
    eng = events[events["event_type"].eq("on_ball_engagement")].dropna(subset=["associated_player_possession_event_id"])
    eng = eng.assign(poss_event_id=eng["associated_player_possession_event_id"].astype(str))
    poss = _treatment(poss, eng, settings)
    poss = _features(poss, matches, settings).dropna(subset=["x", "y"])
    status = [c for c in poss.columns if c.startswith("status_")]
    table = poss[ID_COLUMNS + EVENT_COLUMNS + TREATMENT_COLUMNS + status + OUTCOME_COLUMNS]
    check_no_banned(table.columns, settings)
    return table.reset_index(drop=True)
