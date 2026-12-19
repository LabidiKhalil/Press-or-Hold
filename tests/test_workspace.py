"""Check the read-only browser contract independently of local data.
Use tiny saved-shape fixtures and a synthetic tracking frame.
Verify replay orientation, call fidelity and sample isolation.
"""

import base64
import gzip
import json
import re

import pytest

from src.app.adapter import load_app_data
from src.app.document import document
from src.app.replays import encode_frame, sample_frames
from src.app.workspace import packed, payload


def test_offline_ui_bundles_both_plex_weights():
    """Fonts must travel with the document even when packets are external."""
    html = document(external=True)
    faces = re.findall(r"@font-face\s*\{([^}]+)\}", html)
    assert len(faces) == 2
    for weight in (400, 700):
        face = next(f for f in faces if f"font-weight:{weight}" in f)
        assert "font-family:Plex" in face
        data = face.split("data:font/ttf;base64,", 1)[1].split(")", 1)[0]
        font = base64.b64decode(data, validate=True)
        assert font.startswith(b"\x00\x01\x00\x00")
        assert "IBM Plex Sans Condensed".encode("utf-16-be") in font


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


def test_balance_passes_through_and_missing_file_fails_safe(tmp_path):
    from src.app.workspace import _balance
    table, notes = _balance(tmp_path)
    assert table == {} and "missing" in notes[0]      # browser treats every group as failing
    (tmp_path / "balance.csv").write_text("cell,n_pressed,n_held,max_smd,worst_feature,passes\n"
                                          "overall,100,90,0.08,x,True\ntrigger|goal_kick,5,9,1.1,x,False\n")
    table, notes = _balance(tmp_path)
    assert table == {"overall": [0.08, True], "trigger|goal_kick": [1.1, False]} and not notes
