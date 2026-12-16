"""Measures what happened after each reception (the outcomes).

What it does: for every possession, looks forward in time within the same match
and period and labels four outcomes, identically for pressed and held possessions.
Input: possessions with match_id, period, frame_start, frame_end, team_id, end_type, pass_direction,
possession_epv_delta_for, pass_range,
channel_end, passing_option_ease_end, player_targeted_dangerous.
Output: the same rows plus the outcome columns (old four and the coach goals).
Times are in frames (10 per second). Windows come from the settings.
"""

import numpy as np
import pandas as pd


def _next_opponent_frame(g: pd.DataFrame) -> np.ndarray:
    """For each row: frame where the OTHER team next starts a possession (NaN if never)."""
    team = g["team_id"].to_numpy()
    frame = g["frame_start"].to_numpy(dtype=float)
    out = np.full(len(g), np.nan)
    # Walk backwards: remember the most recent possession start of each team seen so far.
    last_seen: dict = {}
    for i in range(len(g) - 1, -1, -1):
        others = [f for t, f in last_seen.items() if t != team[i]]
        out[i] = min(others) if others else np.nan
        last_seen[team[i]] = frame[i]
    return out


def _next_shot_frame_same_team(g: pd.DataFrame) -> np.ndarray:
    """For each row: frame of the next SHOT by the same team (incl. this possession).
    A shot is taken when its possession ENDS, so we use frame_end."""
    out = np.full(len(g), np.nan)
    for _, idx in g.groupby("team_id").indices.items():
        sub = g.iloc[idx]
        shot_frames = np.where(sub["end_type"].eq("shot"), sub["frame_end"].astype(float), np.inf)
        # reverse cumulative minimum = earliest shot at or after each row
        nxt = np.minimum.accumulate(shot_frames[::-1])[::-1]
        out[idx] = np.where(np.isinf(nxt), np.nan, nxt)
    return out


def add_outcomes(possessions: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Return possessions with the four outcome columns added."""
    fps = settings["frames_per_second"]
    regain_frames = settings["outcomes"]["regain_seconds"] * fps
    shot_frames = settings["outcomes"]["shot_seconds"] * fps
    backward_ends = settings["outcomes"]["forced_backward_end_types"]

    df = possessions.sort_values(["match_id", "period", "frame_start"]).reset_index(drop=True).copy()
    next_opp = np.full(len(df), np.nan)
    next_shot = np.full(len(df), np.nan)
    for _, idx in df.groupby(["match_id", "period"]).indices.items():
        g = df.iloc[idx]
        next_opp[idx] = _next_opponent_frame(g)
        next_shot[idx] = _next_shot_frame_same_team(g)

    delay_opp = next_opp - df["frame_start"].to_numpy(dtype=float)
    delay_shot = next_shot - df["frame_start"].to_numpy(dtype=float)
    shot_before_regain = np.isnan(next_opp) | (next_shot <= next_opp)

    df["regain_5s"] = (delay_opp <= regain_frames)
    df["shot_15s"] = (delay_shot <= shot_frames) & shot_before_regain
    df["forced_backward"] = df["end_type"].isin(backward_ends) | df["pass_direction"].eq("backward")
    df["epv_delta"] = df["possession_epv_delta_for"]
    return _add_goals(df)


def _add_goals(df: pd.DataFrame) -> pd.DataFrame:
    """Extra coach goals, read from how the possession ENDED (never used as inputs)."""
    df["loses_ball"] = df["end_type"].eq("possession_loss")
    # pass_direction / pass_range describe the pass the carrier PLAYS (an outcome).
    df["forced_back_or_long"] = df["pass_direction"].eq("backward") | df["pass_range"].eq("long")
    df["pushed_wide"] = df["channel_end"].isin(["wide_left", "wide_right"])
    # SkillCorner leaves this empty sometimes: keep it missing, do not call it "not tight".
    ease = df["passing_option_ease_end"]
    df["options_tight_end"] = ease.isin(["hard", "very_hard"]).astype("float").where(ease.notna())
    # Empty when no pass was played: then no dangerous pass was made.
    df["dangerous_pass"] = df["player_targeted_dangerous"].eq(True)
    return df
