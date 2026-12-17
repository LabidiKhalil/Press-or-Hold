"""Export the app after the research build for private review or static hosting.
Inputs are saved calls, event facts and optional local replays.
Writes to ignored archive/ only. Never commit the generated exports.
"""

import base64
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.app.adapter import load_app_data
from src.app.document import document
from src.app.workspace import packed
from src.config import resolve


def main() -> None:
    """Export a portable HTML and a folder with lazy-loaded match assets."""
    data = load_app_data()
    if data.is_sample:
        raise SystemExit("Build research outputs before exporting. No sample app exported.")
    out = resolve("archive/xpress-site/dist")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(document(external=True), encoding="utf-8")
    for name, packet in packed(data).items():
        (out / f"{name}.bin").write_bytes(base64.b64decode(packet))
    resolve("archive/xpress.html").write_text(document(), encoding="utf-8")
    print(f"Private review files ready in {out} and archive/xpress.html")


if __name__ == "__main__":
    main()
