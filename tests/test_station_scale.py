"""Per-mountain station_scale (pipeline.mountain_observations / scale_observations):
a station below the ski terrain, calibrated against an on-mountain reference."""

from __future__ import annotations

import math

import pandas as pd

from config import MOUNTAINS
from ski import pipeline


def _frame():
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-07-01"]),
        "swe_inches": [10.0, 10.5, 0.0],
        "snow_depth_inches": [50.0, 54.0, 0.0],
        "new_snow_24hr": [float("nan"), 4.0, 0.0],
        "mean_temp_f": [20.0, 18.0, 60.0],
    })


def test_scale_multiplies_snow_not_temperature():
    out = pipeline.scale_observations(_frame(), 1.42)
    assert out["snow_depth_inches"].tolist()[:2] == [50.0 * 1.42, 54.0 * 1.42]
    assert out["swe_inches"].iloc[1] == 10.5 * 1.42
    assert out["new_snow_24hr"].iloc[1] == 4.0 * 1.42
    assert math.isnan(out["new_snow_24hr"].iloc[0])        # unknown stays unknown
    assert out["mean_temp_f"].tolist() == [20.0, 18.0, 60.0]


def test_bare_ground_stays_bare():
    """A summer 0" reading must not become snow (the cover gate depends on it)."""
    out = pipeline.scale_observations(_frame(), 1.42)
    assert out["snow_depth_inches"].iloc[2] == 0.0


def test_no_scale_is_identity_and_does_not_copy():
    f = _frame()
    assert pipeline.scale_observations(f, None) is f
    assert pipeline.scale_observations(f, 1.0) is f


def test_input_frame_not_mutated():
    f = _frame()
    pipeline.scale_observations(f, 1.42)
    assert f["snow_depth_inches"].iloc[0] == 50.0


def test_only_jackson_hole_is_scaled():
    scaled = [k for k, m in MOUNTAINS.items() if m.get("station_scale")]
    assert scaled == ["jackson_hole"]


def test_calibrated_mountain_skips_published_siting_factor():
    """The measured calibration replaces the published-snowfall siting factor, so
    the two can't stack (1.42 x 1.22)."""
    obs = pipeline.scale_observations(_frame(), 1.42)
    assert pipeline.siting_factor("jackson_hole", obs, 10, "swe_gain") == 1.0


def test_mountain_observations_applies_scale(tmp_path):
    from ski.db import upsert_observations
    db = str(tmp_path / "t.db")
    upsert_observations(db, "689:WY:SNTL", _frame())
    raw = pipeline.read_observations(db, "689:WY:SNTL")
    got = pipeline.mountain_observations(MOUNTAINS["jackson_hole"], db)
    assert got["snow_depth_inches"].iloc[0] == raw["snow_depth_inches"].iloc[0] * 1.42
    # The DB itself keeps the station's raw reading.
    assert pipeline.read_observations(db, "689:WY:SNTL")["snow_depth_inches"].iloc[0] == 50.0
