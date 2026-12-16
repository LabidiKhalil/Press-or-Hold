"""Step 1 of the pipeline: data -> possession table.

Usage:
    python scripts/build_table.py                     # downloads data into data/matches if needed
    python scripts/build_table.py --data-dir PATH     # use a local clone's `data` folder instead
Output: data/aggregates/possessions.parquet and a short summary in the terminal.
"""

import argparse
from pathlib import Path

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repo root, so "src" imports work

from src.config import load_settings, resolve
from src.data.loader import ensure_data, load_events, load_match_info
from src.features.table import add_tracking, build_possession_table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", help="folder containing matches.json (e.g. opendata/data)")
    args = parser.parse_args()

    settings = load_settings()
    data_dir = Path(args.data_dir) if args.data_dir else resolve(settings["data"]["dir"])
    ensure_data(data_dir, settings["data"]["source_url"])

    table = build_possession_table(load_events(data_dir), load_match_info(data_dir), settings)

    table = add_tracking(table, resolve(settings["tracking_file"]), settings)

    out = resolve("data/aggregates") / "possessions.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(out, index=False)

    print(f"Saved {out}")
    print(f"Rows (open-play possessions): {len(table):,} from {table['match_id'].nunique()} matches, "
          f"{table['trk_x'].isna().sum()} without tracking at the decision time")
    print(table.filter(like="status_").apply(lambda s: s.value_counts()).fillna(0).astype(int).T.to_string())
    main = table[table["status_main"].isin(["pressed", "held"])]
    for name, rule in settings["effects"]["triggers"].items():
        (column, values), = rule.items()
        t = main[main[column].isin(values)]
        print(f"  {name:15s} rows={len(t):6,}  pressed={(t['status_main'] == 'pressed').sum():6,}  "
              f"held={(t['status_main'] == 'held').sum():6,}")


if __name__ == "__main__":
    main()
