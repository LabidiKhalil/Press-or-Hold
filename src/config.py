"""Loads the project settings.

What it does: reads configs/settings.yaml into a plain dictionary.
Input: optional path to a settings file.
Output: dict with every setting, plus settings['features'] (configs/features.yaml)
and settings['checks'] (configs/checks.yaml).
"""

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SETTINGS = PROJECT_ROOT / "configs" / "settings.yaml"


def load_settings(path: str | Path | None = None) -> dict:
    """Return the settings as a dict."""
    with open(path or DEFAULT_SETTINGS, encoding="utf-8") as f:
        settings = yaml.safe_load(f)
    for key in ["features", "checks"]:  # the feature registry and the pass rules live in their own files
        settings[key] = yaml.safe_load((PROJECT_ROOT / "configs" / f"{key}.yaml").read_text(encoding="utf-8"))
    return settings


def resolve(path: str | Path) -> Path:
    """Turn a path from the settings into an absolute path (relative to the project root)."""
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p
