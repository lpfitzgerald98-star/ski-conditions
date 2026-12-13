"""Bridger-Teton Avalanche Center (BTAC) study plots -- on-mountain snow for
Jackson Hole.

Jackson Hole has no SNOTEL on its terrain. The nearest, Phillips Bench (8,170 ft,
off-resort near Teton Pass), reads like the resort's mid-mountain, so the app used
to grade Jackson on mid-mountain snow while Grand Targhee's SNOTEL sits at 9,260 ft.
BTAC's manual study plots ARE on the mountain (Rendezvous Bowl 9,580 ft, Raymer
9,360 ft, Mid-Mountain 8,180 ft, Base 6,510 ft) and have a daily morning record
back to the 2000-01 winter. A 38-day check across four winters (Dec 2026): Rendezvous
Bowl median depth 74" vs Phillips Bench 51.5" vs Grand Targhee 78".

ACCESS. BTAC's public "24 Hour Weather Summary" page loads its table from
`view.btjhwxavyproject.com/php-api/am_wx.php?action=getday&day=YYYY-MM-DD`: free,
no key, one request returns every plot's morning numbers for that day. It is the
backend of a public page, not a documented API, so we use it gently: only the
request the page itself makes, one per day of record, spaced out, with a
descriptive User-Agent. The plots report in winter only (roughly Oct-May); a
summer day returns no rows.

HISTORY. Pulling 25 winters one day at a time is ~6,700 requests, far too slow
for the nightly build's "station new to the DB gets its full history" path, so
the period of record ships as a seed file (btac_seed/<station>.csv, built once by
scripts/btac_seed.py) and the network only ever fetches the tail after it.

Mapping onto the canonical obs frame (same as every other source):
  depth    (HS, in, morning)          -> snow_depth_inches
  newsnow  (HN24, in, measured board) -> new_snow_24hr   (REPORTED, not derived)
  (maxtemp + mintemp) / 2 (F)         -> mean_temp_f     (Tier-2 density proxy)
  no total SWE on a study plot        -> swe_inches = NaN (season metric new_snow)
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from ski.sources import http

BASE = "https://view.btjhwxavyproject.com/php-api/am_wx.php"
USER_AGENT = "gladegrade-ski-conditions (daily snow grade; contact via GitHub repo)"
SEED_DIR = Path(__file__).with_name("btac_seed")
PAUSE_S = 1.0          # between day requests -- be gentle with a volunteer-run backend
COLUMNS = ["date", "swe_inches", "snow_depth_inches", "new_snow_24hr", "mean_temp_f"]


def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def fetch_day(day: date, timeout: int = 30) -> list[dict]:
    """Every plot's morning row for one day ([] in summer / no data)."""
    resp = http.get(BASE, params={"action": "getday", "day": day.isoformat()},
                    headers={"User-Agent": USER_AGENT}, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    rows = data.get("data", data) if isinstance(data, dict) else data
    return rows or []


def row_for(rows: list[dict], station_id: str) -> dict | None:
    for r in rows:
        if str(r.get("station_id")) == str(station_id):
            return r
    return None


def to_record(day: date, r: dict | None) -> dict:
    """One plot row -> one canonical obs record (all-NaN when the plot didn't report)."""
    r = r or {}
    tmax, tmin = _num(r.get("maxtemp")), _num(r.get("mintemp"))
    return {
        "date": pd.Timestamp(day),
        "swe_inches": np.nan,
        "snow_depth_inches": _num(r.get("depth")),
        "new_snow_24hr": _num(r.get("newsnow")),
        "mean_temp_f": (tmax + tmin) / 2 if not (np.isnan(tmax) or np.isnan(tmin)) else np.nan,
    }


def load_seed(station_id: str) -> pd.DataFrame:
    """The shipped period-of-record history for a plot (empty frame if none)."""
    path = SEED_DIR / f"{station_id}.csv"
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(path, parse_dates=["date"])
    for c in COLUMNS:
        if c not in df:
            df[c] = np.nan
    return df[COLUMNS]


def _winter(d: date) -> bool:
    """Days the plots can report on (Oct 1 - Jun 15). Skipping summer saves
    ~100 empty requests a year on a cold pull."""
    return d.month >= 10 or d <= date(d.year, 6, 15)


def fetch_station_daily(station: str, since: date | None = None,
                        until: date | None = None, pause: float = PAUSE_S) -> pd.DataFrame:
    """Canonical obs frame for a BTAC plot. `station` is the storage id
    "btac:<station_id>" (e.g. "btac:2" = Rendezvous Bowl).

    Full pull (since=None): the shipped seed history plus the days after it.
    Incremental (since=date): just since..today, one request per day."""
    station_id = station.split(":", 1)[-1]
    until = until or date.today()
    frames = []
    if since is None:
        seed = load_seed(station_id)
        frames.append(seed)
        since = (seed["date"].max().date() + timedelta(days=1)) if not seed.empty \
            else date(2000, 10, 1)
    recs = []
    d = since
    while d <= until:
        if _winter(d):
            recs.append(to_record(d, row_for(fetch_day(d), station_id)))
            if pause:
                time.sleep(pause)
        d += timedelta(days=1)
    if recs:
        frames.append(pd.DataFrame(recs, columns=COLUMNS))
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.concat(frames, ignore_index=True)
    # A day the plot didn't report (summer, a gap) carries nothing: drop it rather
    # than store an all-NaN row that would read as "station reported, no snow".
    df = df.dropna(subset=["snow_depth_inches", "new_snow_24hr"], how="all")
    return df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
