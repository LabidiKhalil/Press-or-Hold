"""Check the read-only browser contract independently of local data.
Use tiny saved-shape fixtures and a synthetic tracking frame.
Verify replay orientation, call fidelity and sample isolation.
"""

import base64
import gzip
import json

import pytest

from src.app.adapter import load_app_data
from src.app.document import document
from src.app.replays import encode_frame, sample_frames
from src.app.workspace import packed, payload


def test_replay_frames_include_decision_arrival_and_cutoff():
    frames = sample_frames(26, 34, 10)
    assert frames[0] == 26 and 34 in frames and 44 in frames and frames[-1] == 64


def test_second_half_changes_orientation():
    meta = {"home_team_side": ["left_to_right", "right_to_left"], "pitch_length": 100, "pitch_width": 70}
    frame = {"period": 2, "player_data": [{"player_id": 88, "x": 50, "y": 35}]}
    assert base64.b64decode(encode_frame(frame, meta, {88: 7})) == bytes([7, 0, 255])


def test_group_and_player_values_pass_through():
    data = load_app_data("sample")
    view = payload(data)
    for r in data.decisions.itertuples():
        label, score, lo, hi, a, b = view["decisions"][r.preset][r.cell]
        assert label == r.label and (a, b) == (r.n_pressed, r.n_held)
        assert [score, lo, hi] == pytest.approx([r.score, r.lo, r.hi])
    first = data.situations.sort_values(["match_id", "minute", "event_id"]).iloc[0]
    row = view["events"][0]
    assert row[10] == first.trk_nearest_def_id
    assert row[4] == pytest.approx(52.5 - first.trk_x, abs=.051)
    assert row[5] == pytest.approx(34 + first.trk_y, abs=.051)


def test_sample_has_no_real_replays_or_names(tmp_path):
    packets = packed(load_app_data("sample"), tmp_path)
    assert list(packets) == ["study"]
    body = json.loads(gzip.decompress(base64.b64decode(packets["study"])))
    assert body["sample"] and not body["checks"]
    html = document("sample")
    assert "SAMPLE DATA, NOT RESULTS" in html and "/*APP*/" not in html
    assert "SAMPLE DATA, NOT RESULTS" in document(external=True)
