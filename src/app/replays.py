"""Reduce local tracking to short, read-only replay clips for the browser.
Inputs are SkillCorner match JSON, LFS tracking and the saved decision frames.
Output is one compressed file per match, with no raw event or tracking files in Git.
"""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

from src.features.tracking import _frame_number


def sample_frames(start: int, arrival: int, fps: int) -> list[int]:
    """Retain release, arrival and the cutoff exactly. Interpolate only for display."""
    end = arrival + 3 * fps
    return sorted(set(range(start, end, max(1, fps // 3))) | {arrival, arrival + fps, end})


def encode_frame(frame: dict, meta: dict, roster: dict) -> str:
    """Map home attacks to the right. Encode shirt/team and two pitch coordinates."""
    side = meta["home_team_side"][frame["period"] - 1]
    direction = 1 if side == "left_to_right" else -1
    packed = bytearray()

    def add(code, item):
        if item.get("x") is None or item.get("y") is None:
            return
        x = 0.5 + direction * item["x"] / meta["pitch_length"]
        y = 0.5 - direction * item["y"] / meta["pitch_width"]
        packed.extend([code, *[max(0, min(255, round(v * 255))) for v in (x, y)]])

    for player in frame["player_data"]:
        if player["player_id"] in roster:
            add(roster[player["player_id"]], player)
    add(255, frame.get("ball_data") or {})
    return base64.b64encode(packed).decode()


def match_clips(folder: Path, mid: int, rows: pd.DataFrame, fps: int) -> dict:
    """Stream one match once. Keep only the frames that a clip can request."""
    root = folder / "matches" / str(mid)
    meta = json.loads((root / f"{mid}_match.json").read_text(encoding="utf-8"))
    home = meta["home_team"]["id"]
    players = {p["id"]: p for p in meta["players"] if p["team_id"] in [home, meta["away_team"]["id"]]}
    roster = {pid: (0 if p["team_id"] == home else 128) + int(p.get("number") or 0)
              for pid, p in players.items()}
    wanted = set()
    for r in rows.itertuples():
        wanted.update(sample_frames(int(r.decision_frame), int(r.frame_start), fps))
    frames = {}
    with (root / f"{mid}_tracking_extrapolated.jsonl").open(encoding="utf-8") as file:
        for line in file:
            if _frame_number(line) not in wanted:
                continue
            frame = json.loads(line)
            if frame["period"]:
                frames[frame["frame"]] = [frame["period"], frame["timestamp"], encode_frame(frame, meta, roster)]
    return {"home": home, "away": meta["away_team"]["id"], "date": meta["date_time"][:10],
            "names": {str(t["id"]): t["short_name"] for t in (meta["home_team"], meta["away_team"])},
            "roster": roster, "frames": frames}


def build_replays(folder: Path, output: Path, fps: int) -> None:
    """Write reusable clip assets beside the saved tables. Never called by the UI."""
    rows = pd.read_parquet(output / "scores.parquet")
    (output / "matches.json").write_bytes((folder / "matches.json").read_bytes())
    target = output / "replays"
    target.mkdir(parents=True, exist_ok=True)
    for mid, events in rows.groupby("match_id"):
        clip = match_clips(folder, int(mid), events, fps)
        payload = json.dumps(clip, separators=(",", ":")).encode()
        (target / f"{mid}.gz").write_bytes(gzip.compress(payload, compresslevel=3, mtime=0))
        print(f"Match {mid}: {len(clip['frames'])} replay frames", flush=True)
