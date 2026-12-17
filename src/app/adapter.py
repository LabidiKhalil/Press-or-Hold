"""Read-only adapter: saved research outputs (or fixtures) -> `AppData`.

What it does: reads the saved tables in data/aggregates and checks them against the schema
(docs/data_schema.md). If a file or column is missing it says so and falls back to fixtures.
Input: `source` = "auto" (saved outputs if complete, else sample) or "sample".
Output: an `AppData`. It never trains, fits or recomputes anything; the app reads, it does not analyse.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.app.contract import AppData
from src.app.fixtures import build_sample
from src.app.situations import add_tags
from src.config import load_settings, resolve
from src.models.calls import load_presets

AGG = "data/aggregates"
NEEDED = {
    "scores.parquet": ["match_id", "event_id", "minute", "attacking_team_id", "defending_team_id", "player_name", "trk_x",
                       "trk_y", "third_dt", "channel_dt", "role", "start_type", "received_from", "trk_last_line_height",
                       "status_main", "regain_5s", "ladder_advanced", "trk_nearest_def_id", "first_presser_id", "kept",
                       "period", "player_id", "decision_frame", "frame_start", "decision_fallback", "shot_15s"],
    "decisions.parquet": ["preset", "cell", "level", "score", "lo", "hi", "n_pressed", "n_held", "label"],
    "effects.parquet": ["level", "cell", "goal", "effect", "lo", "hi", "sign", "sd", "benefit", "benefit_lo", "benefit_hi",
                        "n_pressed", "n_held", "player_id", "player_name"],
}


def _saved(name: str) -> Path:
    return resolve(AGG) / name


def _problems() -> list[str]:
    """Why the saved outputs cannot be used (empty list = they can)."""
    out = []
    for name, cols in NEEDED.items():
        if not _saved(name).exists():
            out.append(f"{name} is missing")
            continue
        have = set(pd.read_parquet(_saved(name)).columns)
        out += [f"{name} lacks column '{c}'" for c in cols if c not in have]
    if not _saved("checks.json").exists():
        out.append("checks.json is missing")
    return out


def _team_names(S: dict) -> tuple[dict[int, str], pd.DataFrame | None]:
    """Team names and dates come from SkillCorner's matches.json, which the saved tables do not carry."""
    for folder in [os.environ.get("XPRESS_OPENDATA", ""), str(resolve(AGG)), str(resolve(S["data"]["dir"])),
                   str(resolve("../opendata/data"))]:
        path = Path(folder) / "matches.json"
        if folder and path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
            names = {}
            for m in raw:
                names[m["home_team"]["id"]] = m["home_team"]["short_name"]
                names[m["away_team"]["id"]] = m["away_team"]["short_name"]
            table = pd.DataFrame([{"match_id": m["id"], "home_id": m["home_team"]["id"], "away_id": m["away_team"]["id"],
                                   "date": m["date_time"][:10]} for m in raw])
            return names, table
    return {}, None


def _main_situations(scores: pd.DataFrame, late_as_held: bool) -> pd.DataFrame:
    """Show the same press and hold groups as the main comparison."""
    if late_as_held:
        scores = scores.assign(status_main=scores["status_main"].replace({"late": "held"}))
    return scores[scores["status_main"].isin(["pressed", "held"])].reset_index(drop=True)


def _connected(S: dict, presets: dict) -> AppData:
    scores = pd.read_parquet(_saved("scores.parquet"), columns=NEEDED["scores.parquet"])
    sit = _main_situations(scores, S["treatment"]["late_as_held"])
    sit = add_tags(sit, S["effects"]["triggers"], S["effects"]["line_bands"])
    effects = pd.read_parquet(_saved("effects.parquet"))
    robust = json.loads(_saved("checks.json").read_text(encoding="utf-8"))["robustness"]["goals"]
    names, matches = _team_names(S)
    if matches is None:
        pairs = sit.groupby("match_id")[["attacking_team_id", "defending_team_id"]].agg(lambda s: sorted(set(s)))
        matches = pd.DataFrame([{"match_id": m, "home_id": a[0], "away_id": a[1], "date": ""} for m, a in
                                zip(pairs.index, pairs["attacking_team_id"])])
    pl = effects[effects["level"] == "player"].drop_duplicates("player_id")
    stamp = lambda n: datetime.fromtimestamp(_saved(n).stat().st_mtime).strftime("%Y-%m-%d %H:%M")  # noqa: E731
    notes = ["Calls refer to the selected group, including when evidence is insufficient.",
             "Defender names come from the player effect rows; other ids show as 'Player <id>'.",
             "Pressed/held counts are event data; calls, ranges and effects are model output."]
    if not names:
        notes.append("Team names need SkillCorner's matches.json: set XPRESS_OPENDATA to its folder. Ids are shown until then.")
    return AppData(
        status="connected", note="Saved research outputs. The research is still under review; see the Evidence page.",
        provenance=[{"source": n, "rows": len(pd.read_parquet(_saved(n))), "saved_at": stamp(n)} for n in NEEDED],
        matches=matches[matches["match_id"].isin(sit["match_id"])].reset_index(drop=True), team_names=names,
        player_names={int(i): str(n) for i, n in zip(pl["player_id"], pl["player_name"])}, situations=sit,
        decisions=pd.read_parquet(_saved("decisions.parquet")), effects=effects, boot=None,
        robust_goals={g: bool(v["headline"]) and g not in S["never_weighted"] for g, v in robust.items()},
        settings={**S, "presets": presets}, notes=notes)


def load_boot(data: AppData) -> pd.DataFrame | None:
    """Bootstrap draws are only read when custom weights need them (saved file, 3 MB)."""
    if data.boot is None and _saved("effects_boot.parquet").exists():
        data.boot = pd.read_parquet(_saved("effects_boot.parquet"))
    return data.boot


def load_app_data(source: str = "auto") -> AppData:
    S, presets = load_settings(), load_presets()
    weighted = [g for g in S["goals"] if g not in S["never_weighted"] and g not in {"regain_5s", "epv_delta", "shot_15s", "dangerous_pass"}]
    problems = [] if source == "sample" else _problems()
    if source != "sample" and not problems:
        return _connected(S, presets)
    data = build_sample({**S, "presets": presets}, presets, weighted)
    if problems:
        data.notes = [f"Saved outputs not used: {p}" for p in problems] + data.notes
    return data
