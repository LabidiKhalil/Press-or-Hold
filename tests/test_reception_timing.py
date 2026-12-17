"""Regression tests for the three reception timing fixes.
Use tiny tracking and score examples with distinct frame and treatment labels.
Check both snapshots, sensitivity inclusion and the coach view of late starts.
"""

import json

import pandas as pd

from scripts.run_reception_sensitivity import from_reception
from src.app.adapter import _main_situations
from src.config import load_settings
from src.features.tracking import match_features


def test_tracking_reads_both_frames_by_possession_index(tmp_path):
    match = {"home_team": {"id": 1}, "home_team_side": ["left_to_right"],
             "pitch_length": 105, "pitch_width": 68,
             "players": [{"id": 1, "team_id": 1}, {"id": 2, "team_id": 2}]}
    (tmp_path / "1_match.json").write_text(json.dumps(match))
    frames = [{"frame": f, "period": 1, "player_data": [
        {"player_id": 1, "x": f, "y": 0}, {"player_id": 2, "x": 0, "y": 0}]}
        for f in [5, 15, 30, 40]]
    (tmp_path / "1_tracking_extrapolated.jsonl").write_text("\n".join(map(json.dumps, frames)))
    poss = pd.DataFrame({"event_id": [2, 1], "frame_start": [50, 20], "frame_end": [60, 40],
                         "team_id": 1, "player_id": 1}, index=[9, 3])
    out = match_features(tmp_path, 1, poss, load_settings())
    assert out[["event_id", "trk_x", "trk_x_early"]].values.tolist() == [[2, 40, 30], [1, 15, 5]]


def test_sensitivity_excludes_only_strictly_earlier_starts():
    rows = pd.DataFrame({"event_id": [1, 2, 3, 4], "frame_start": 10,
                         "first_engagement_frame": [9, 10, 11, None]})
    assert from_reception(rows)["event_id"].tolist() == [2, 3, 4]


def test_app_counts_late_as_held_when_main_does():
    scores = pd.DataFrame({"status_main": ["already", "pressed", "held", "late"]})
    assert _main_situations(scores, True)["status_main"].tolist() == ["pressed", "held", "held"]
    assert _main_situations(scores, False)["status_main"].tolist() == ["pressed", "held"]
