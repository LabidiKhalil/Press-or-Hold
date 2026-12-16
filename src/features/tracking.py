"""Tracking features at the decision snapshot.

What it does: for every possession, takes the tracking frame when the ball left the
previous player (before the reception; a press already under way can still show here) and measures the
situation around the receiver: nearest defender, players nearby, defenders goal-side,
size of the defending block. Also names the nearest defender (the "responsible" player
when the team holds).
Input: a match folder of the SkillCorner open data (needs the Git LFS tracking file).
Output: one row per possession event_id. Uses only json/numpy/pandas.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

MAX_LOOKBACK = 30  # frames (3 s): use the previous possession's end if it is this recent


def snapshot_frames(poss: pd.DataFrame) -> pd.Series:
    """Frame of the decision snapshot for each possession of ONE match."""
    p = poss.sort_values("frame_start")
    prev_end = p["frame_end"].shift(1)
    ok = (p["frame_start"] - prev_end).between(0, MAX_LOOKBACK)
    snap = np.where(ok, prev_end, p["frame_start"] - 5)
    return pd.Series(snap.astype(int), index=p.index)


def _team_maps(match_json: dict):
    team_of, gk = {}, set()
    for pl in match_json["players"]:
        team_of[pl["id"]] = pl["team_id"]
        if (pl.get("player_role") or {}).get("acronym") == "GK":
            gk.add(pl["id"])
    home = match_json["home_team"]["id"]
    sides = match_json["home_team_side"]  # per period: direction home attacks
    return team_of, gk, home, sides


def match_features(match_dir: Path, match_id: int, poss: pd.DataFrame) -> pd.DataFrame:
    mj = json.loads((match_dir / f"{match_id}_match.json").read_text(encoding="utf-8"))
    team_of, gk, home, sides = _team_maps(mj)
    snaps = snapshot_frames(poss)
    wanted = set(snaps.tolist())
    frames = {}
    with open(match_dir / f"{match_id}_tracking_extrapolated.jsonl", encoding="utf-8") as f:
        for line in f:
            fr = json.loads(line)
            if fr["frame"] in wanted and fr["player_data"]:
                frames[fr["frame"]] = fr
    rows = []
    for idx, r in poss.iterrows():
        out = {"match_id": match_id, "event_id": r["event_id"]}
        fr = frames.get(int(snaps[idx]))
        if fr is not None and fr.get("period"):
            pts = {p["player_id"]: (p["x"], p["y"]) for p in fr["player_data"] if p["x"] is not None}
            rec = pts.get(r["player_id"])
            att = r["team_id"]
            # direction in which the ATTACKING team attacks in this period
            home_dir = sides[fr["period"] - 1]
            att_dir = 1 if (home_dir == "left_to_right") == (att == home) else -1
            if rec is not None:
                d = [(pid, np.hypot(x - rec[0], y - rec[1]), x, y) for pid, (x, y) in pts.items()
                     if team_of.get(pid) not in (None, att)]
                a = [np.hypot(x - rec[0], y - rec[1]) for pid, (x, y) in pts.items()
                     if team_of.get(pid) == att and pid != r["player_id"]]
                if d:
                    near = min(d, key=lambda t: t[1])
                    outf = [t for t in d if t[0] not in gk]
                    xs = np.array([t[2] for t in outf]); ys = np.array([t[3] for t in outf])
                    out.update({
                        "trk_nearest_def_dist": near[1],
                        "trk_nearest_def_id": near[0],
                        "trk_def_within_10m": sum(t[1] <= 10 for t in d),
                        "trk_att_within_10m": sum(v <= 10 for v in a),
                        "trk_def_goal_side": int(sum((t[2] - rec[0]) * att_dir > 0 for t in outf)),
                        "trk_def_length": float(xs.max() - xs.min()) if len(xs) else np.nan,
                        "trk_def_width": float(ys.max() - ys.min()) if len(ys) else np.nan,
                    })
        rows.append(out)
    return pd.DataFrame(rows)


def build_tracking_features(data_dir: Path, events: pd.DataFrame) -> pd.DataFrame:
    """All matches that have a real (downloaded) tracking file. Skips LFS stubs."""
    out = []
    poss = events[events["event_type"].eq("player_possession")]
    for mid, g in poss.groupby("match_id"):
        mdir = data_dir / "matches" / str(mid)
        f = mdir / f"{mid}_tracking_extrapolated.jsonl"
        if not f.exists() or f.stat().st_size < 1_000_000:
            continue
        out.append(match_features(mdir, mid, g))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()
