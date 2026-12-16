"""Measures what happened after each reception (the outcomes).

What it does: for every possession, looks forward in time within the same match and
period, identically for pressed and held possessions:
- regain curve: the defending team wins the ball within 2/5/10/15/20 s, BEFORE the
  next stoppage (a throw-in won after the ball goes out is not a regain);
- 15 s ladder: regained in 5 s / regained 5-15 s / contained / attack advanced or shot;
- shot within 15 s, and the end-of-possession goals (loss, back/long pass, wide...).
Input: player possessions (all of them, set pieces included, so we can look ahead).
Output: the same rows plus the outcome columns. Times in frames (10 per second).
"""

import numpy as np
import pandas as pd


def _next_opponent_frame(team: np.ndarray, frame: np.ndarray) -> np.ndarray:
    """For each row: frame where the OTHER team next starts a possession (inf if never)."""
    out = np.full(len(team), np.inf)
    last_seen: dict = {}
    for i in range(len(team) - 1, -1, -1):  # walk backwards, remembering each team's next start
        others = [f for t, f in last_seen.items() if t != team[i]]
        out[i] = min(others) if others else np.inf
        last_seen[team[i]] = frame[i]
    return out


def _next_shot_frame_same_team(g: pd.DataFrame) -> np.ndarray:
    """For each row: frame of the next SHOT by the same team (incl. this possession).
    A shot is taken when its possession ENDS, so we use frame_end."""
    out = np.full(len(g), np.inf)
    for _, idx in g.groupby("team_id").indices.items():
        sub = g.iloc[idx]
        shot_frames = np.where(sub["end_type"].eq("shot"), sub["frame_end"].astype(float), np.inf)
        out[idx] = np.minimum.accumulate(shot_frames[::-1])[::-1]  # earliest shot at or after each row
    return out


def _max_progress(team, start, x_start, x_end, end) -> np.ndarray:
    """Furthest the attacking team moved the ball forward (m) before `end`, in its own possessions."""
    out = np.full(len(team), np.nan)
    for i in range(len(team)):
        j, best = i, np.nan
        while j < len(team) and start[j] <= end[i] and team[j] == team[i]:
            best = np.fmax(best, x_end[j])  # fmax skips a missing end position
            j += 1
        out[i] = best - x_start[i]
    return out


def _forward(g: pd.DataFrame, settings: dict) -> pd.DataFrame:
    fps, o = settings["frames_per_second"], settings["outcomes"]
    team, start = g["team_id"].to_numpy(), g["frame_start"].to_numpy(float)
    stop_here = np.where(g["game_interruption_after"].notna(), g["frame_end"].astype(float), np.inf)
    stop = np.minimum.accumulate(stop_here[::-1])[::-1]       # end of the next stoppage-ending possession
    opp = _next_opponent_frame(team, start)
    regain = np.where(opp <= stop, opp, np.inf)               # a regain must come before the stoppage
    delay = regain - start
    out = {f"regain_{s}s": delay <= s * fps for s in o["regain_curve_seconds"]}
    shot = _next_shot_frame_same_team(g)
    out["shot_15s"] = (shot - start <= o["shot_seconds"] * fps) & (shot <= opp)
    ladder = o["ladder_seconds"] * fps
    end = np.minimum(start + ladder, stop)
    progress = _max_progress(team, start, g["x_start"].to_numpy(float), g["x_end"].to_numpy(float), end)
    regained_5 = delay <= 5 * fps
    regained_15 = delay <= ladder
    shot_in_window = (shot <= end) & (shot <= opp)
    advanced = ~regained_15 & (shot_in_window | (progress >= o["advance_metres"]))
    out.update({"ladder_regain_5_15s": regained_15 & ~regained_5, "ladder_advanced": advanced,
                "ladder_contained": ~regained_15 & ~advanced})
    return pd.DataFrame(out, index=g.index)


def add_outcomes(possessions: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Return possessions with all outcome columns added."""
    df = possessions.sort_values(["match_id", "period", "frame_start"]).reset_index(drop=True).copy()
    forward = pd.concat([_forward(g, settings) for _, g in df.groupby(["match_id", "period"])])
    df = df.join(forward)
    df["forced_backward"] = (df["end_type"].isin(settings["outcomes"]["forced_backward_end_types"])
                             | df["pass_direction"].eq("backward"))
    df["epv_delta"] = df["possession_epv_delta_for"]
    df["loses_ball"] = df["end_type"].eq("possession_loss")
    # pass_direction / pass_range describe the pass the carrier PLAYS (an outcome).
    df["forced_back_or_long"] = df["pass_direction"].eq("backward") | df["pass_range"].eq("long")
    df["pushed_wide"] = df["channel_end"].isin(["wide_left", "wide_right"])
    # SkillCorner leaves this empty sometimes: keep it missing, do not call it "not tight".
    ease = df["passing_option_ease_end"]
    df["options_tight_end"] = ease.isin(["hard", "very_hard"]).astype("float").where(ease.notna())
    df["dangerous_pass"] = df["player_targeted_dangerous"].eq(True)  # empty = no pass = not dangerous
    return df
