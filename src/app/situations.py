"""Turns saved rows into coach-readable situations and looks up their call.

What it does: tags each opponent reception (trigger, third, line band), finds the cells of the
saved `decisions` table that describe it, and picks the most specific one with enough evidence.
Input: the situations table and the decisions of one profile, indexed by cell (both already saved).
Output: tags, plain-language text and a `Call` per situation. Nothing is fitted or computed here.
"""

from dataclasses import dataclass, field

import pandas as pd

from src.app.contract import CELL_LEVELS, THIRD_TEXT, TRIGGER_TEXT


@dataclass
class Call:
    cell: str
    level: str
    label: str
    score: float
    lo: float
    hi: float
    n_pressed: int
    n_held: int
    others: list[dict] = field(default_factory=list)   # the other cells that also describe the situation


def add_tags(sit: pd.DataFrame, triggers: dict, line_bands: list) -> pd.DataFrame:
    """Same trigger and line-band rules as the backend (configs/settings.yaml), applied to saved rows."""
    out = sit.copy()
    hits = {name: out[col].isin(vals) for name, rule in triggers.items() for col, vals in rule.items()}
    out["triggers"] = [tuple(n for n in hits if hits[n].iloc[i]) for i in range(len(out))]
    low, high = line_bands
    h = out["trk_last_line_height"]
    out["line_band"] = pd.Series("mid", index=out.index).mask(h < low, "low").mask(h > high, "high")
    return out


def candidate_cells(row: pd.Series) -> list[tuple[str, str]]:
    """(level, cell id) for every saved cell that describes this reception."""
    third, band = row["third_dt"], row["line_band"]
    cells = []
    for t in row["triggers"]:
        cells += [("third_x_trigger", f"third_x_trigger|{third}|{t}"), ("trigger_x_line", f"trigger_x_line|{t}|{band}"),
                  ("trigger", f"trigger|{t}")]
    return cells + [("third", f"third|{third}"), ("overall", "overall")]


def pick_call(row: pd.Series, by_cell: pd.DataFrame) -> Call | None:
    """The most specific cell whose label is not NOT ENOUGH EVIDENCE; ties go to the narrowest range.

    If every matching cell lacks evidence, the most specific one is returned with that label.
    """
    found = [(lvl, c) for lvl, c in candidate_cells(row) if c in by_cell.index]
    if not found:
        return None
    rows = [{"level": lvl, "cell": c, **by_cell.loc[c].to_dict()} for lvl, c in found]
    rank = {lvl: i for i, lvl in enumerate(CELL_LEVELS)}
    usable = [r for r in rows if r["label"] != "NOT ENOUGH EVIDENCE"] or rows
    best = min(usable, key=lambda r: (rank[r["level"]], r["hi"] - r["lo"]))
    others = [r for r in rows if r["cell"] != best["cell"]]
    return Call(best["cell"], best["level"], best["label"], float(best["score"]), float(best["lo"]), float(best["hi"]),
                int(best["n_pressed"]), int(best["n_held"]), others)


def cell_text(cell: str) -> str:
    """'third_x_trigger|attacking_third|back_pass' -> 'a back pass in our defensive third'."""
    kind, *parts = cell.split("|")
    if kind == "overall":
        return "all opponent receptions"
    if kind == "third":
        return f"receptions in {THIRD_TEXT.get(parts[0], parts[0])}"
    if kind == "trigger":
        return f"{TRIGGER_TEXT.get(parts[0], parts[0])}"
    if kind == "third_x_trigger":
        return f"{TRIGGER_TEXT.get(parts[1], parts[1])} in {THIRD_TEXT.get(parts[0], parts[0])}"
    if kind == "trigger_x_line":
        return f"{TRIGGER_TEXT.get(parts[0], parts[0])} with our last line {parts[1]}"
    return cell


def headline(row: pd.Series) -> str:
    """Short feed title: the first trigger (or the start type) and where it happened."""
    what = TRIGGER_TEXT.get(row["triggers"][0]) if row["triggers"] else str(row["start_type"]).replace("_", " ")
    return f"{what.capitalize()} in {THIRD_TEXT.get(row['third_dt'], row['third_dt'])}"


def clock(row: pd.Series) -> str:
    return f"{int(row['minute'])}'"


def what_happened(row: pd.Series) -> list[str]:
    """Event facts only (counts, not estimates)."""
    pressed = row["status_main"] == "pressed"
    lines = ["We pressed (a press started by 1 s after the reception)" if pressed else "We held shape (no press in that window)"]
    lines.append("We won the ball back within 5 s" if bool(row["regain_5s"]) else "We did not win it back within 5 s")
    if "ladder_advanced" in row and bool(row["ladder_advanced"]):
        lines.append("The attack then advanced 10 m or shot")
    return lines
