"""Convert saved tables into the small, explicit contract used by the browser.
Inputs are the application adapter, optional saved checks and replay clips.
Output contains event facts, saved group results and display configuration only.
"""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd
import yaml

from src.app.contract import AppData, GOAL_TEXT, THIRD_TEXT, TRIGGER_TEXT
from src.app.weights import effective
from src.config import resolve

PLAYBOOK = resolve("configs/playbook.yaml")  # coaching text for the app only; never read by the build

AGG = resolve("data/aggregates")


def _moments(data: AppData) -> list:
    """Rotate to our goal on the left. Keep all overlapping trigger tags."""
    rows = []
    order = ["match_id", "period", "frame_start", "minute", "event_id"]
    for m in data.situations.sort_values([k for k in order if k in data.situations]).itertuples():
        rows.append([int(m.match_id), int(m.defending_team_id), str(m.event_id), int(m.minute),
                     round(52.5 - m.trk_x, 1), round(34 + m.trk_y, 1), m.third_dt, m.line_band,
                     m.triggers, int(m.status_main != "pressed"), int(m.trk_nearest_def_id),
                     bool(m.regain_5s), bool(m.ladder_advanced), bool(m.kept),
                     int(getattr(m, "period", 0)), int(getattr(m, "decision_frame", 0)),
                     int(getattr(m, "frame_start", 0)), int(getattr(m, "player_id", 0)),
                     bool(getattr(m, "decision_fallback", False)), bool(getattr(m, "shot_15s", False))])
    return rows


def _checks(folder: Path) -> dict:
    report = json.loads((folder / "checks.json").read_text(encoding="utf-8"))
    late = report["sensitivity"]["late_excluded"]["regain_5s"]
    return {"calibration": report["calibration"]["ok"], "placebo": report["placebo_verdict"],
            "turnover": report["turnover"]["verdict"], "trim": report["trimmed"],
            "sensitivity": [late[k] for k in ("effect", "lo", "hi")]}


def _balance(folder: Path) -> tuple[dict, list]:
    """cell -> [max_smd, passes] from scripts/run_balance.py. Missing file: every group fails."""
    path = folder / "balance.csv"
    if not path.exists():
        return {}, ["balance.csv is missing, so every group is shown as discussion only. Run scripts/run_balance.py."]
    b = pd.read_csv(path)
    return {r.cell: [r.max_smd, bool(r.passes)] for r in b.itertuples()}, []


def payload(data: AppData, folder: Path = AGG) -> dict:
    """Pass through calls exactly, including cells with inadequate samples."""
    effects, players, games = {}, {}, []
    for r in data.effects.itertuples():
        if r.level == "player":
            if r.goal == "regain_5s":
                players[int(r.player_id)] = [r.effect, r.lo, r.hi, r.n_pressed, r.n_held]
        elif r.goal in GOAL_TEXT or (r.cell == "overall" and r.goal in ("regain_2s", "regain_10s")):  # banner
            effects.setdefault(r.cell, {})[r.goal] = [r.effect, r.lo, r.hi, r.sign, r.sd]
    for m in data.matches.sort_values("date").itertuples():
        for team, other in [(m.home_id, m.away_id), (m.away_id, m.home_id)]:
            games.append([int(m.match_id), int(team), data.team(team), data.team(other), m.date])
    profiles = data.settings["presets"]
    decisions = {p: {} for p in profiles}
    for r in data.decisions.itertuples():
        decisions[r.preset][r.cell] = [r.label, r.score, r.lo, r.hi, r.n_pressed, r.n_held]
    balance, missing = ({}, []) if data.is_sample else _balance(folder)
    result = dict(sample=data.is_sample, balance=balance, games=games, events=_moments(data), players=data.player_names,
                  playerRanges=players, decisions=decisions, effects=effects, rules={**data.settings["calls"], "balance_limit": data.settings["checks"]["turnover"]["max_smd"]},
                  weights={p: effective(data, profile) for p, profile in profiles.items()},
                  triggers=list(TRIGGER_TEXT), thirds=list(THIRD_TEXT), goals=GOAL_TEXT,
                  fps=data.settings["frames_per_second"], bands=data.settings["effects"]["line_bands"],
                  window=data.settings["treatment"]["definitions"]["main"]["window_seconds"],
                  playbook=yaml.safe_load(PLAYBOOK.read_text(encoding="utf-8")) if PLAYBOOK.exists() else {},
                  notes=data.notes if data.is_sample else missing, checks={} if data.is_sample else _checks(folder))
    # Browser JSON has no NaN. Missing values must never become zero.
    return json.loads(pd.Series(result, dtype=object).to_json(force_ascii=False, double_precision=12))


def packed(data: AppData, folder: Path = AGG) -> dict:
    """Only decode the selected match's replays in the browser."""
    raw = json.dumps(payload(data, folder), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    packets = {"study": base64.b64encode(gzip.compress(raw.encode(), mtime=0)).decode()}
    if not data.is_sample:
        for mid in data.matches.match_id.unique():
            path = folder / "replays" / f"{mid}.gz"
            if path.exists():
                packets[str(mid)] = base64.b64encode(path.read_bytes()).decode()
    return packets
