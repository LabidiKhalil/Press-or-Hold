"""Gets and loads the SkillCorner open data (events, phases, match info).

What it does: downloads the files we need from SkillCorner's GitHub if they are
not on disk yet, then loads all matches into dataframes.
Input: the data folder from the settings (or a local clone of SkillCorner/opendata).
Output: events (all dynamic events of all matches) and a match-info table.
Tracking files are NOT handled here (only the keeper case study needs them).
"""

import json
import urllib.request
from pathlib import Path

import pandas as pd

MATCH_FILES = ["{id}_match.json", "{id}_dynamic_events.csv", "{id}_phases_of_play.csv"]


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, dest)


def ensure_data(data_dir: Path, source_url: str) -> Path:
    """Make sure matches.json and each match's files exist locally. Returns the data folder.

    Works with a fresh folder (downloads) or with a local clone of the repo
    (point data_dir to the clone's `data` folder; nothing is downloaded then).
    """
    index = data_dir / "matches.json"
    if not index.exists():
        _download(f"{source_url}/matches.json", index)
    for m in json.loads(index.read_text(encoding="utf-8")):
        for pattern in MATCH_FILES:
            name = pattern.format(id=m["id"])
            path = data_dir / "matches" / str(m["id"]) / name
            if not path.exists():
                _download(f"{source_url}/matches/{m['id']}/{name}", path)
    return data_dir


def match_ids(data_dir: Path) -> list[int]:
    return [m["id"] for m in json.loads((data_dir / "matches.json").read_text(encoding="utf-8"))]


def load_match_info(data_dir: Path) -> pd.DataFrame:
    """One row per match: ids, date, teams, pitch size."""
    rows = []
    for mid in match_ids(data_dir):
        mj = json.loads((data_dir / "matches" / str(mid) / f"{mid}_match.json").read_text(encoding="utf-8"))
        rows.append({
            "match_id": mid,
            "date": mj["date_time"][:10],
            "home_team": mj["home_team"]["short_name"],
            "away_team": mj["away_team"]["short_name"],
            "home_team_id": mj["home_team"]["id"],
            "away_team_id": mj["away_team"]["id"],
            "pitch_length": mj["pitch_length"],
            "pitch_width": mj["pitch_width"],
        })
    return pd.DataFrame(rows)


def load_events(data_dir: Path) -> pd.DataFrame:
    """All dynamic events of all matches in one dataframe (adds match_id)."""
    frames = []
    for mid in match_ids(data_dir):
        df = pd.read_csv(data_dir / "matches" / str(mid) / f"{mid}_dynamic_events.csv", low_memory=False)
        df["match_id"] = mid
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def load_phases(data_dir: Path) -> pd.DataFrame:
    """All phases of play of all matches in one dataframe (adds match_id if missing)."""
    frames = []
    for mid in match_ids(data_dir):
        df = pd.read_csv(data_dir / "matches" / str(mid) / f"{mid}_phases_of_play.csv")
        df["match_id"] = mid
        frames.append(df)
    return pd.concat(frames, ignore_index=True)
