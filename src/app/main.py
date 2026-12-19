"""Streamlit entry point for the read-only xPress workspace.
Inputs are saved comparison tables and optional sampled tracking clips.
Output is the same A2 review interface as the private offline export.
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.app.document import WEB, document
from src.app.workspace import AGG, PLAYBOOK

st.set_page_config(page_title="xPress · Press or Hold", layout="wide")
st.html("""<style>
header[data-testid="stHeader"] { display: none }
.stMainBlockContainer { padding: 0; max-width: none }
.stMainBlockContainer [data-testid="stElementContainer"]:has(> iframe[data-testid="stIFrame"]) {
  height: 100dvh;
}
iframe[data-testid="stIFrame"] { display: block; width: 100%; height: 100%; border: 0 }
</style>""")


@st.cache_resource(max_entries=2, show_spinner="Loading saved comparisons…")
def render(source: str, revision: tuple) -> str:
    """Refresh on a new build, retaining no per-user selections on the server."""
    return document(source)


files = [*AGG.glob("*.*"), *AGG.glob("replays/*.gz"), *WEB.glob("*"), *PLAYBOOK.parent.glob(PLAYBOOK.name)]  # playbook edits refresh too
revision = tuple(sorted((p.name, p.stat().st_mtime_ns) for p in files))
source = "sample" if st.query_params.get("sample") == "1" else "auto"
st.iframe(render(source, revision), height="stretch", alt="xPress football analysis workspace")
