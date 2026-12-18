"""Assemble the xPress interface for both Streamlit and private offline review.
Inputs are trusted local UI assets and compressed, read-only study packets.
Output is one HTML document. No data or generated HTML belongs in source control.
"""

import json
from pathlib import Path

from src.app.adapter import load_app_data
from src.app.workspace import packed

WEB = Path(__file__).parent / "web"
SCRIPTS = ("state", "calls", "grid", "replay", "pages", "flow", "explain", "events")


def document(source: str = "auto", *, external: bool = False) -> str:
    """Render the identical UI with embedded packets or relative asset paths."""
    html = (WEB / "index.html").read_text(encoding="utf-8")
    style = "\n".join(p.read_text(encoding="utf-8") for p in sorted(WEB.glob("*.css")))
    js = "\n".join((WEB / f"{s}.js").read_text(encoding="utf-8") for s in SCRIPTS)
    packets = None if external else packed(load_app_data(source))
    return html.replace("/*STYLE*/", style).replace("/*APP*/", js).replace("/*PACKETS*/", json.dumps(packets))
