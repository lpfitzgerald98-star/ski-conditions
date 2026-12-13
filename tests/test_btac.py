"""BTAC study-plot source (ski/sources/btac.py). No network: http.get is stubbed."""

from __future__ import annotations

import math
from datetime import date

import pandas as pd

from ski.sources import btac


class _Resp:
    def __init__(self, payload):
        self._p = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._p


def _day(depth, new, tmax="20", tmin="10", sid="2"):
    return {"data": [
        {"station_id": "1", "display_name": "Summit 10,450", "depth": None, "newsnow": None},
        {"station_id": sid, "display_name": "RBowl 9,580", "depth": depth, "newsnow": new,
         "maxtemp": tmax, "mintemp": tmin},
    ]}


def test_to_record_maps_fields():
    r = btac.to_record(date(2026, 1, 5), {"depth": "74", "newsnow": "6.0", "maxtemp": "20", "mintemp": "10"})
    assert r["snow_depth_inches"] == 74.0
    assert r["new_snow_24hr"] == 6.0
    assert r["mean_temp_f"] == 15.0
    assert math.isnan(r["swe_inches"])


def test_fetch_incremental_skips_summer_and_missing(monkeypatch):
    calls = []
    days = {
        "2026-06-14": _day("10", "0.0"),
        "2026-06-15": {"data": []},            # plot stopped reporting
    }

    def fake_get(url, params=None, **kw):
        calls.append(params["day"])
        return _Resp(days.get(params["day"], {"data": []}))

    monkeypatch.setattr(btac.http, "get", fake_get)
    df = btac.fetch_station_daily("btac:2", since=date(2026, 6, 14), until=date(2026, 6, 20), pause=0)
    # Jun 16-20 is summer: never requested. Jun 15 returned nothing: no row stored.
    assert calls == ["2026-06-14", "2026-06-15"]
    assert list(df["date"].dt.strftime("%Y-%m-%d")) == ["2026-06-14"]
    assert df.iloc[0]["snow_depth_inches"] == 10.0


def test_full_pull_starts_after_seed(monkeypatch, tmp_path):
    seed = pd.DataFrame({"date": pd.to_datetime(["2026-12-01", "2026-12-02"]),
                         "swe_inches": [float("nan")] * 2, "snow_depth_inches": [30.0, 33.0],
                         "new_snow_24hr": [0.0, 3.0], "mean_temp_f": [15.0, 12.0]})
    seed.to_csv(tmp_path / "2.csv", index=False)
    monkeypatch.setattr(btac, "SEED_DIR", tmp_path)
    asked = []
    monkeypatch.setattr(btac.http, "get",
                        lambda url, params=None, **kw: (asked.append(params["day"]), _Resp(_day("35", "2.0")))[1])
    df = btac.fetch_station_daily("btac:2", until=date(2026, 12, 3), pause=0)
    assert asked == ["2026-12-03"]
    assert list(df["snow_depth_inches"]) == [30.0, 33.0, 35.0]


def test_jackson_hole_uses_rendezvous_bowl():
    from config import MOUNTAINS
    from ski import pipeline
    m = MOUNTAINS["jackson_hole"]
    assert m["data_source"] == "btac"
    assert pipeline.mountain_station(m) == "btac:2"
    assert pipeline.mountain_metric(m) == "new_snow"
