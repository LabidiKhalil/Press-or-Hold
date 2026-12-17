"""One clock for the whole study: the decision time of each possession.

What it does: decision time = the frame when the ball left the previous player
(the end of the previous possession), if that is recent; otherwise a fixed time
before the reception. Every model feature is measured at or before this frame.
Input: the player possessions of ONE match, and the settings.
Output: decision_frame and decision_fallback (True = fixed time before reception) per possession.
"""

import numpy as np
import pandas as pd


def decision_frames(poss: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Return decision frames and fallback flags indexed by possession row."""
    fps, clock = settings["frames_per_second"], settings["clock"]
    p = poss.sort_values("frame_start")
    prev_end = p["frame_end"].shift(1)
    recent = (p["frame_start"] - prev_end).between(0, clock["max_lookback_seconds"] * fps)
    fallback = p["frame_start"] - clock["fallback_seconds"] * fps
    return pd.DataFrame({"decision_frame": np.where(recent, prev_end, fallback).astype(int),
                         "decision_fallback": ~recent}, index=p.index)
