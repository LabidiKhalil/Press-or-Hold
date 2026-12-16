"""The two figures: overlap (propensity histogram) and effects by trigger.

Input: the scores and effects tables. Output: two PNG files in assets/.
Colours: the first two slots of a colour-blind-safe palette (blue, orange).
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BLUE, ORANGE, INK, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#e1e0d9"


def _clean(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def overlap_figure(scores: pd.DataFrame, trim, path) -> None:
    """Recalibrated press probability for pressed and held cases."""
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bins = np.linspace(0, 1, 41)
    for mask, color, name in [(scores["treated"], BLUE, "Pressed"), (~scores["treated"], ORANGE, "Held")]:
        ax.hist(scores.loc[mask, "propensity"], bins=bins, histtype="step", linewidth=2, color=color, label=name)
    for limit in trim:
        ax.axvline(limit, color=INK, linestyle="--", linewidth=1)
    _clean(ax)
    ax.set(xlabel="Estimated probability of a press (dashed = trim limits)", ylabel="Possessions",
           title="Overlap: how likely was a press, for pressed and held cases", xlim=(0, 1))
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def effects_figure(effects: pd.DataFrame, path) -> None:
    panels = [("regain_5s", "Ball won back within 5 s (higher = good)"),
              ("ladder_advanced", "Attack advanced 10 m or shot in 15 s (higher = bad)")]
    d = effects[effects["level"] == "trigger"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, (goal, title) in zip(axes, panels):
        g = d[d["goal"] == goal].iloc[::-1]
        y = np.arange(len(g))
        ax.errorbar(g["effect"] * 100, y, xerr=[(g["effect"] - g["lo"]) * 100, (g["hi"] - g["effect"]) * 100],
                    fmt="o", color=BLUE, markersize=8, linewidth=2)
        ax.axvline(0, color=INK, linewidth=1)
        _clean(ax)
        ax.set_yticks(y, [t.replace("_", " ") for t in g["trigger"]])
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Press minus hold, percentage points (95% range)")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
