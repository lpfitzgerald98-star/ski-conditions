"""Build (or extend) the shipped history for a BTAC study plot.

The plots' public feed serves one day per request, so a period-of-record pull is
thousands of requests: done once here, written to ski/sources/btac_seed/<id>.csv
and committed, so the nightly build only fetches the days after it (see
ski/sources/btac.py). Resumable: re-running extends the file from its last date.

    python scripts/btac_seed.py 2                  # Rendezvous Bowl, to today
    python scripts/btac_seed.py 2 --until 2026-12-01
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ski.sources import btac  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("station_id", help='BTAC plot id, e.g. "2" (Rendezvous Bowl)')
    ap.add_argument("--until", type=date.fromisoformat, default=date.today() - timedelta(days=1))
    ap.add_argument("--pause", type=float, default=btac.PAUSE_S)
    a = ap.parse_args()

    path = btac.SEED_DIR / f"{a.station_id}.csv"
    seed = btac.load_seed(a.station_id)
    start = seed["date"].max().date() + timedelta(days=1) if not seed.empty else date(2000, 10, 1)
    print(f"fetching {start} .. {a.until} for plot {a.station_id}")
    new = btac.fetch_station_daily(f"btac:{a.station_id}", since=start, until=a.until, pause=a.pause)
    df = pd.concat([seed, new], ignore_index=True).drop_duplicates("date", keep="last")
    df = df.sort_values("date")
    btac.SEED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, date_format="%Y-%m-%d", float_format="%.2f")
    print(f"wrote {len(df)} days to {path}")


if __name__ == "__main__":
    main()
