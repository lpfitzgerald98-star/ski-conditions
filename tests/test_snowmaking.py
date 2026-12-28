"""Tests for config.SNOWMAKING_OPEN: a Vermont resort running on man-made snow
reads open even when its valley station sees bare ground.

No network. Run standalone:  python tests/test_snowmaking.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import date, timedelta

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MOUNTAINS, SNOWMAKING_OPEN  # noqa: E402
from ski.card import scorecard  # noqa: E402
from ski.db import upsert_observations  # noqa: E402
from ski.pipeline import mountain_station  # noqa: E402
from ski.score import open_on_snowmaking  # noqa: E402


def _bare_valley_card(key: str, as_of: date) -> dict:
    """Score `key` on `as_of` from a station that has read a dusting all autumn --
    what the Vermont COOP stations reported on Dec 12 2026 (0-1" base, <1" new)."""
    station = mountain_station(MOUNTAINS[key])
    rows = []
    for wy in (2022, 2023, 2024, 2025, 2026, 2027):
        depth = 0.0
        start = date(wy - 1, 10, 1)
        for i in range(200):
            d = start + timedelta(days=i)
            if d > as_of:
                break
            new = 2.0 if (wy < 2027 and i % 4 == 0) else (0.1 if i % 6 == 0 else 0.0)
            depth = depth + new if wy < 2027 else 1.0
            rows.append({"date": pd.Timestamp(d), "swe_inches": None,
                         "snow_depth_inches": depth, "new_snow_24hr": new})
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        upsert_observations(path, station, pd.DataFrame(rows))
        return scorecard(key, db_path=path, as_of=as_of, use_network=False)
    finally:
        os.unlink(path)


def test_open_northeast_resorts_are_in_the_snowmaking_set():
    assert {"stowe", "killington", "sugarbush", "stratton",
            "sunday_river", "sugarloaf", "whiteface"} <= SNOWMAKING_OPEN


def test_newly_added_resort_reads_open_on_a_bare_valley_station():
    c = _bare_valley_card("sunday_river", date(2026, 12, 12))
    assert c["in_season"] is True
    assert c["open_on_snowmaking"] is True


def test_open_vermont_resort_on_a_bare_valley_station_reads_open():
    c = _bare_valley_card("stowe", date(2026, 12, 12))
    assert c["in_season"] is True
    assert c["open_on_snowmaking"] is True
    assert c["preseason"] is None


def test_outside_its_season_window_it_still_reads_closed():
    c = _bare_valley_card("stowe", date(2026, 11, 10))   # window starts Dec 1
    assert c["in_season"] is False
    assert c["open_on_snowmaking"] is False


def test_mountain_not_in_the_set_keeps_the_snow_only_verdict():
    assert "wildcat" not in SNOWMAKING_OPEN
    c = _bare_valley_card("wildcat", date(2026, 12, 12))
    assert c["in_season"] is False
    assert c["open_on_snowmaking"] is False


def test_override_rules():
    assert open_on_snowmaking(False, True, True) is True
    assert open_on_snowmaking(None, True, True) is True
    assert open_on_snowmaking(True, True, True) is False   # snow already says open
    assert open_on_snowmaking(False, True, False) is False  # outside window
    assert open_on_snowmaking(False, False, True) is False  # not a snowmaking resort


def test_silent_station_still_reads_open():
    """Killington, Dec 16 2026: its station then (Chittenden) had sent no snow reading for 46 days."""
    station = mountain_station(MOUNTAINS["killington"])
    rows = [{"date": pd.Timestamp(date(2026, 10, 31)), "swe_inches": None,
             "snow_depth_inches": 0.0, "new_snow_24hr": 0.0}]
    for wy in (2023, 2024, 2025, 2026):
        for i in range(0, 180, 3):
            d = date(wy - 1, 11, 1) + timedelta(days=i)
            rows.append({"date": pd.Timestamp(d), "swe_inches": None,
                         "snow_depth_inches": 5.0, "new_snow_24hr": 1.0})
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        upsert_observations(path, station, pd.DataFrame(rows))
        c = scorecard("killington", db_path=path, as_of=date(2026, 12, 16),
                      use_network=False)
    finally:
        os.unlink(path)
    assert c["stale"] is True
    assert c["in_season"] is True
    assert c["open_on_snowmaking"] is True


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
