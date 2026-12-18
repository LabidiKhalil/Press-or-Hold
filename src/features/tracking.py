"""Tracking features at the decision time (when the ball left the previous player).

What it does: for every possession, reads the tracking frame at the decision time
(and 1 s earlier, for a sensitivity run) and measures the situation around the
receiver: where he stands, nearest defender, players nearby, defenders goal-side,
height and size of the defending block, defenders near the ball.
Positions are turned so the attacking team attacks towards +x, on a 105 x 68 pitch.
Input: a match folder of the SkillCorner open data (needs the Git LFS tracking file).
Output: one row per possession event_id. Uses only json/numpy/pandas.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.clock import decision_frames

FEATURES = ["trk_x", "trk_y", "trk_nearest_def_dist", "trk_nearest_def_id", "trk_def_within_10m",
            "trk_att_within_10m", "trk_def_goal_side", "trk_last_line_height", "trk_def_length",
            "trk_def_width", "trk_def_near_ball_10m"]


def _frame_number(line: str) -> int:
    """Read the frame number without parsing the whole (large) line."""
    return int(line[10:line.index(",")])  # every line starts with {"frame": N,


def frame_features(fr: dict, r, ctx: dict, settings: dict) -> dict:
    """Situation around the receiver r in one tracking frame (empty dict if not visible)."""
    near = settings["tracking"]["near_metres"]
    pts = {p["player_id"]: (p["x"], p["y"]) for p in fr["player_data"] if p["x"] is not None}
    rec = pts.get(r["player_id"])
    if rec is None or not fr.get("period"):
        return {}
    home_dir = ctx["sides"][fr["period"] - 1]
    sign = 1 if (home_dir == "left_to_right") == (r["team_id"] == ctx["home"]) else -1
    sx, sy = sign * 105 / ctx["length"], sign * 68 / ctx["width"]  # turn and rescale
    team_of, att = ctx["team_of"], r["team_id"]
    dist = lambda x, y: float(np.hypot(x - rec[0], y - rec[1]))  # noqa: E731 (real metres)
    defs = [(pid, dist(x, y), x * sx, y * sy) for pid, (x, y) in pts.items() if team_of.get(pid) not in (None, att)]
    mates = [dist(x, y) for pid, (x, y) in pts.items() if team_of.get(pid) == att and pid != r["player_id"]]
    if not defs:
        return {}
    outfield = [d for d in defs if d[0] not in ctx["gk"]]
    xs, ys = np.array([d[2] for d in outfield]), np.array([d[3] for d in outfield])
    ball = fr.get("ball_data") or {}
    near_ball = (sum(np.hypot(x - ball["x"], y - ball["y"]) <= near for pid, (x, y) in pts.items()
                     if team_of.get(pid) not in (None, att)) if ball.get("x") is not None else np.nan)
    nearest = min(defs, key=lambda d: d[1])
    return {
        "trk_x": rec[0] * sx, "trk_y": rec[1] * sy,
        "trk_nearest_def_dist": nearest[1], "trk_nearest_def_id": nearest[0],
        "trk_def_within_10m": sum(d[1] <= near for d in defs),
        "trk_att_within_10m": sum(v <= near for v in mates),
        "trk_def_goal_side": int((xs > rec[0] * sx).sum()),
        # defenders defend the goal at x = +52.5: line height = distance of the deepest one from it
        "trk_last_line_height": float(52.5 - xs.max()) if len(xs) else np.nan,
        "trk_def_length": float(np.ptp(xs)) if len(xs) else np.nan,
        "trk_def_width": float(np.ptp(ys)) if len(ys) else np.nan,
        "trk_def_near_ball_10m": near_ball,
    }


def match_features(match_dir: Path, match_id: int, poss: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Extract decision and earlier snapshots for one match."""
    mj = json.loads((match_dir / f"{match_id}_match.json").read_text(encoding="utf-8"))
    ctx = {"team_of": {p["id"]: p["team_id"] for p in mj["players"]},
           "gk": {p["id"] for p in mj["players"] if (p.get("player_role") or {}).get("acronym") == "GK"},
           "home": mj["home_team"]["id"], "sides": mj["home_team_side"],
           "length": mj["pitch_length"], "width": mj["pitch_width"]}
    snap = decision_frames(poss, settings)["decision_frame"]
    early = snap - int(settings["clock"]["early_seconds"] * settings["frames_per_second"])
    wanted, frames = set(snap) | set(early), {}
    with open(match_dir / f"{match_id}_tracking_extrapolated.jsonl", encoding="utf-8") as f:
        for line in f:
            if _frame_number(line) in wanted:
                fr = json.loads(line)
                frames[fr["frame"]] = fr
    rows = []
    for idx, r in poss.iterrows():
        out = {"match_id": match_id, "event_id": r["event_id"]}
        for suffix, frame in [("", snap[idx]), ("_early", early[idx])]:
            fr = frames.get(int(frame))
            feats = frame_features(fr, r, ctx, settings) if fr else {}
            out.update({k + suffix: feats.get(k, np.nan) for k in FEATURES})
        rows.append(out)
    return pd.DataFrame(rows)


def build_tracking_features(data_dir: Path, events: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """All matches that have a real (downloaded) tracking file. Skips LFS stubs."""
    out = []
    poss = events[events["event_type"].eq("player_possession")]
    for mid, g in poss.groupby("match_id"):
        mdir = data_dir / "matches" / str(mid)
        f = mdir / f"{mid}_tracking_extrapolated.jsonl"
        if not f.exists() or f.stat().st_size < 1_000_000:
            continue
        out.append(match_features(mdir, mid, g, settings))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()
