"""Step 1 of the pipeline: data -> possession table.

Usage:
    python scripts/build_table.py                     # downloads data into data/opendata if needed
    python scripts/build_table.py --data-dir PATH     # use a local clone's `data` folder instead
Output: artifacts/possessions.parquet and a short summary in the terminal.
"""

import argparse
from pathlib import Path

from pressorhold.config import load_settings, resolve
from pressorhold.data import ensure_data, load_events, load_match_info
from pressorhold.table import build_possession_table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", help="folder containing matches.json (e.g. opendata/data)")
    args = parser.parse_args()

    settings = load_settings()
    data_dir = Path(args.data_dir) if args.data_dir else resolve(settings["data"]["dir"])
    ensure_data(data_dir, settings["data"]["source_url"])

    table = build_possession_table(load_events(data_dir), load_match_info(data_dir), settings)

    out = resolve("artifacts") / "possessions.parquet"
    out.parent.mkdir(exist_ok=True)
    table.to_parquet(out, index=False)

    print(f"Saved {out}")
    print(f"Rows (open-play possessions): {len(table):,} from {table['match_id'].nunique()} matches")
    print(f"Pressed: {table['pressed'].sum():,}   Held: {(~table['pressed']).sum():,}")
    print(table.groupby("pressed")[["regain_5s", "shot_15s", "forced_backward", "epv_delta"]].mean().round(3))


if __name__ == "__main__":
    main()
