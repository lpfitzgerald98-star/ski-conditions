"""Orchestration: ingest raw data (write) and compute a report (read).

Kept deliberately thin -- the interesting logic lives in `grading` (read-side)
and the source clients (write-side). This just wires a mountain key to them.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from config import (COMPARABLE_FRESH_WINDOW_DAYS, COVER_GATE, CRUST_MEMORY,
                    DATA_STALE_DAYS,
                    DB_PATH, DEFAULT_BASE_OFFSET_IN, DENSITY_MIN_SNOW_IN,
                    FORECAST_HORIZON_WEIGHTS,
                    FORECAST_HORIZONS_HOURS, FRESH_WINDOW_DAYS, IN_SEASON_GATE,
                    INGEST_OVERLAP_DAYS, MEDIUM_RANGE, MOUNTAINS, NO_FIXED_SEASON,
                    POST_SEASON, POWDER_DECAY, PRESEASON, SEASON_END_OVERRIDES,
                    SNOWMAKING_OPEN,
                    SEASON_METRIC, SEASON_SWE_TO_SNOWFALL_RATIO, SEASON_TOTAL_START_DOWY,
                    SITING_CALIBRATION, SNOW_MODEL, SNOWFALL_NORMALS, STORM_THRESHOLDS,
                    TERRAIN_STATS)
from ski import forecast_log, quality_log
from ski import score as score_mod
from ski.db import (get_station_meta, max_observation_date, read_observations,
                    set_station_meta, upsert_observations)
from ski.watercalendar import (days_from_season_start, in_season_window,
                               month_day_to_dowy, season_ended_on, season_progress,
                               water_year)
from ski.grading import (
    BaseGrade,
    MonthGrade,
    SeasonGrade,
    StormGrade,
    default_alert_floor,
    detect_storm_events,
    grade_base,
    grade_rolling_window,
    grade_season_to_date,
    grade_storm,
    historical_window_distribution,
    percentile_rank,
    season_adjusted_floor,
)
from ski.sources import acis, bcsws, cdec, eccc, nws, openmeteo, snotel

# ---------------------------------------------------------------------------
# Historical data sources
# ---------------------------------------------------------------------------
# One registry entry per `data_source`. Adding a network/region = add a source
# client + a row here + config entries; nothing else in the pipeline changes.
#   fetch     -> (station_id) -> canonical obs frame
#   id_field  -> which MOUNTAINS key holds this source's station id
#   metric    -> default season metric (SWE-gain where SWE exists, else new_snow)
SOURCES = {
    "snotel": {"fetch": snotel.fetch_station_daily, "id_field": "snotel_station", "metric": "swe_gain"},
    "acis":   {"fetch": acis.fetch_station_daily,   "id_field": "acis_sid",       "metric": "new_snow"},
    "cdec":   {"fetch": cdec.fetch_station_daily,   "id_field": "cdec_station",    "metric": "swe_gain"},
    "eccc":   {"fetch": eccc.fetch_station_daily,   "id_field": "eccc_station",    "metric": "new_snow"},
    "bcsws":  {"fetch": bcsws.fetch_station_daily,  "id_field": "bcsws_station",   "metric": "swe_gain"},
    "openmeteo": {"fetch": openmeteo.fetch_station_daily, "id_field": "openmeteo_id", "metric": "new_snow"},
}
DEFAULT_SOURCE = "snotel"


def get_mountain(key: str) -> dict:
    try:
        return MOUNTAINS[key]
    except KeyError:
        raise KeyError(f"unknown mountain '{key}'; known: {sorted(MOUNTAINS)}") from None


def _source(m: dict) -> dict:
    src = m.get("data_source", DEFAULT_SOURCE)
    try:
        return SOURCES[src]
    except KeyError:
        raise KeyError(f"unknown data_source '{src}'; known: {sorted(SOURCES)}") from None


def mountain_station(m: dict) -> str:
    """The storage key (raw_observations.station_id) for a mountain's history.

    Each source uses its own id space (NRCS triplet, ACIS GHCN id, CDEC id, ECCC
    climate id), so keys never collide across sources."""
    return m[_source(m)["id_field"]]


def mountain_observations(m: dict, db_path: str = DB_PATH) -> pd.DataFrame:
    """A mountain's stored history, as the scorer should see it.

    Normally the station's rows as stored. A mountain with a `station_scale`
    (config.MOUNTAINS; see Jackson Hole) reads a station that sits below its ski
    terrain, calibrated against a real on-mountain reference: its snow depth, SWE
    and new snow are multiplied by that factor here, at read time, so every
    consumer (letter grade, cover/in-season gates, base display, ranking, trip
    climatology) sees the same calibrated mountain, while the DB keeps the
    station's raw values. Density (SWE gain / depth gain) and every same-station
    percentile are unchanged by a common multiplier, as they should be."""
    obs = read_observations(db_path, mountain_station(m))
    return scale_observations(obs, m.get("station_scale"))


def scale_observations(obs: pd.DataFrame, scale: float | None) -> pd.DataFrame:
    """Multiply a frame's snow quantities by `scale` (None/1.0 -> unchanged)."""
    if not scale or scale == 1.0 or obs is None or obs.empty:
        return obs
    obs = obs.copy()
    for col in ("snow_depth_inches", "swe_inches", "new_snow_24hr"):
        if col in obs:
            obs[col] = obs[col] * scale
    return obs


def mountain_terrain(key: str) -> dict:
    """A mountain's static character facts (config.TERRAIN_STATS): vertical_
    drop_ft, skiable_acres, pct_advanced_expert. {} for a key with no entry
    (none currently, but callers use .get() so a future roster addition
    without terrain data yet just drops out of that component, not an error)."""
    return TERRAIN_STATS.get(key, {})


def station_annual_snowfall_in(obs: pd.DataFrame, wy_start: int,
                               metric: str) -> tuple[float | None, int]:
    """(median full-water-year fresh-snowfall total on the common inches scale,
    number of usable years) for a station's whole record -- the number a
    resort's published 'average annual snowfall' should roughly match if the
    station actually sits on the mountain. The siting-calibration denominator."""
    if obs is None or obs.empty:
        return None, 0
    from ski.grading import _daily_increment, _prepare
    df = _prepare(obs, wy_start)
    if df.empty:
        return None, 0
    inc = _daily_increment(df, metric).clip(lower=0)
    by_wy = inc.groupby(df["wy"]).sum()
    by_wy = by_wy[by_wy > 5]      # drop empty/partial shoulder years
    if len(by_wy) < SITING_CALIBRATION["min_years"]:
        return None, int(len(by_wy))
    total = float(by_wy.median())
    if metric == "swe_gain":
        total *= SEASON_SWE_TO_SNOWFALL_RATIO
    return total, int(len(by_wy))


def siting_factor(key: str, obs: pd.DataFrame, wy_start: int, metric: str) -> float:
    """The station-siting calibration multiplier for a mountain's RANKING
    quantity inputs (see config.SITING_CALIBRATION for the full rationale).

    factor = 1 + trust * (published_annual / station_measured_annual - 1),
    clamped. 1.0 (no correction) whenever either side of the ratio is missing:
    no published normal for this resort, or too little station history to
    trust its own annual median."""
    if MOUNTAINS.get(key, {}).get("station_scale"):
        # Already calibrated against a measured on-mountain reference (see
        # mountain_observations); the published-snowfall estimate would stack on
        # top of it and double-count.
        return 1.0
    published = SNOWFALL_NORMALS.get(key)
    if not published:
        return 1.0
    measured, _n = station_annual_snowfall_in(obs, wy_start, metric)
    if not measured:
        return 1.0
    ratio = published / measured
    factor = 1.0 + SITING_CALIBRATION["trust"] * (ratio - 1.0)
    return max(SITING_CALIBRATION["clamp_lo"],
               min(SITING_CALIBRATION["clamp_hi"], factor))


def mountain_metric(m: dict) -> str:
    """Season metric for a mountain: explicit per-mountain override, else the
    source default (SWE-gain for SWE networks, new_snow for depth/snowfall ones),
    else the global default."""
    return m.get("season_metric") or _source(m).get("metric") or SEASON_METRIC


def mountain_wy_start(m: dict) -> int:
    """Month the accumulation water year begins for a mountain. Explicit
    `water_year_start_month`, else by hemisphere: Southern (latitude < 0) uses May
    so a Jun-Oct season stays in one water year; Northern uses Oct (the default)."""
    if m.get("water_year_start_month"):
        return m["water_year_start_month"]
    lat = m.get("latitude")
    return 5 if (lat is not None and lat < 0) else 10


def mountain_season_start(m: dict) -> int:
    """Day-of-water-year the season accumulation should start on for a mountain --
    its `season_window` start, else 1. Keeps the season-to-date coverage check
    honest for stations that only report in-season (e.g. on-mountain ECCC)."""
    window = m.get("season_window")
    if window and window.get("start"):
        return month_day_to_dowy(*window["start"], start_month=mountain_wy_start(m))
    return 1


def ingest_mountain(key: str, db_path: str = DB_PATH, full: bool = False) -> int:
    """Fetch history for the mountain's station and store raw rows.

    Dispatches on `data_source` via the SOURCES registry (SNOTEL / ACIS / CDEC /
    ECCC / BCSWS / Open-Meteo).

    Incremental by default: if the station already has stored observations, only
    the tail from (latest stored date - INGEST_OVERLAP_DAYS) forward is fetched,
    and upsert merges it. A station with no rows -- first run, or a lost DB
    cache -- falls back to a full period-of-record pull, so the system always
    self-heals. `full=True` forces the full pull regardless (the `--full-ingest`
    escape hatch)."""
    m = get_mountain(key)
    station = mountain_station(m)
    sm = m.get("snow_model")
    model_version = str(SNOW_MODEL["version"])
    if sm is not None and get_station_meta(db_path, station, "snow_model_version") != model_version:
        full = True   # history was computed on another model (or raw reanalysis): redo all of it
    since = None
    if not full:
        last = max_observation_date(db_path, station)
        if last is not None:
            since = last - timedelta(days=INGEST_OVERLAP_DAYS)
    if sm is None:
        df = _source(m)["fetch"](station, since=since)
        return upsert_observations(db_path, station, df)
    # Own snowpack model (config.SNOW_MODEL): it's stateful, so an incremental
    # fetch starts at the water-year boundary where the model resets, not at the
    # overlap date -- one call either way, just a longer tail.
    wy = mountain_wy_start(m)
    if since is not None:
        since = date(since.year if since.month >= wy else since.year - 1, wy, 1)
    df = openmeteo.fetch_station_daily(station, since=since,
                                       snow_model={**sm, "reset_month": wy})
    n = upsert_observations(db_path, station, df)
    set_station_meta(db_path, station, "snow_model_version", model_version)
    return n


def grade_mountain(key: str, db_path: str = DB_PATH, as_of: date | None = None) -> SeasonGrade:
    """Compute the season-to-date grade from stored raw observations."""
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    return grade_season_to_date(obs, as_of=as_of, metric=mountain_metric(m),
                                season_start_dowy=mountain_season_start(m),
                                wy_start_month=mountain_wy_start(m))


def grade_mountain_month(
    key: str, db_path: str = DB_PATH, as_of: date | None = None, window_days: int = 30
) -> MonthGrade:
    """Compute the trailing rolling-window ('hot month') grade."""
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    return grade_rolling_window(obs, as_of=as_of, window_days=window_days,
                                metric=mountain_metric(m),
                                wy_start_month=mountain_wy_start(m))


def grade_mountain_base(
    key: str, db_path: str = DB_PATH, as_of: date | None = None,
    field_name: str = "snow_depth_inches",
) -> BaseGrade:
    """Grade the current snowpack (depth by default) vs the same date in history."""
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    return grade_base(obs, as_of=as_of, field_name=field_name,
                      wy_start_month=mountain_wy_start(m))


def mountain_alert_floor(key: str, window_hours: int, season_percentile: float | None) -> float:
    """Resolve the alert floor for a mountain+window+season: per-mountain base
    (falling back to the global default) scaled by how the season is going."""
    m = get_mountain(key)
    base = default_alert_floor(window_hours, base=m.get("storm_floor_inches"))
    return season_adjusted_floor(base, season_percentile)


def this_season_storms(
    key: str, db_path: str = DB_PATH, as_of: date | None = None, top_n: int = 3
) -> list[StormGrade]:
    """Biggest storms of the current season, with alert floors adapted to how the
    season is going (lean years lower the bar)."""
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    if obs.empty:
        return []
    wy_start = mountain_wy_start(m)
    season_pct = grade_season_to_date(
        obs, as_of=as_of, metric=mountain_metric(m),
        season_start_dowy=mountain_season_start(m), wy_start_month=wy_start).percentile
    season_wy = water_year(as_of or date.today(), wy_start)
    out = []
    for wh in (24, 72):
        floor = mountain_alert_floor(key, wh, season_pct)
        out.extend(detect_storm_events(obs, wh, water_year_filter=season_wy,
                                       top_n=top_n, alert_floor=floor,
                                       wy_start_month=wy_start))
    return out


def has_nws(m: dict) -> bool:
    """Whether a mountain has an NWS grid. NWS (api.weather.gov) is US-only;
    mountains without one fall back to the global Open-Meteo forecast API for
    their forecast/weather sub-scores (see fetch_outlook_for_mountain)."""
    return bool(m.get("nws_office") and m.get("nws_grid"))


def fetch_outlook_for_mountain(key: str):
    """Provider-neutral forecast Outlook for a mountain: NWS where a grid exists
    (US), otherwise Open-Meteo's global forecast API (Canada, Southern
    Hemisphere) -- every mountain gets forecast + weather signals now, not just
    the US roster.

    Recent trailing actuals (the refreeze/crust signal) always come from
    Open-Meteo's `past_days`: it's one cheap global endpoint, so the US (NWS
    forward) path just borrows it too rather than scraping station observations.
    """
    m = get_mountain(key)
    lat, lon = m.get("latitude"), m.get("longitude")
    # Mountains on our own snowpack model (config.SNOW_MODEL -- NZ/AU) also get
    # their forecast sampled at the model elevation with the rain/snow split
    # redone there (openmeteo.resplit_precip_phase).
    sm = m.get("snow_model")
    if has_nws(m):
        outlook = nws.fetch_outlook(m["nws_office"], *m["nws_grid"])
        if lat is not None and lon is not None:
            try:
                outlook.recent = openmeteo.fetch_recent_conditions(lat, lon, snow_model=sm)
            except Exception:  # noqa: BLE001 -- crust signal is best-effort
                pass
        return outlook
    if lat is not None and lon is not None:
        return openmeteo.fetch_forecast_outlook(lat, lon, snow_model=sm)
    return None


def fetch_nws(key: str):
    """Return (forecast_periods, active_alerts) for the mountain."""
    m = get_mountain(key)
    office, gx, gy = m["nws_office"], *m["nws_grid"]
    forecast = nws.fetch_forecast(office, gx, gy)
    alerts = nws.fetch_active_alerts(m["latitude"], m["longitude"])
    return forecast, alerts


def mountain_scorecard(
    key: str, db_path: str = DB_PATH, as_of: date | None = None,
    use_network: bool = True, retro: bool = False,
) -> dict:
    """Assemble all sub-scores for the mountain card.

    Returns the individual grade objects plus a `subscores` dict (0-100 each) ready
    to feed `score.overall_score(subscores, profile)`. Network failures degrade
    gracefully: forecast falls back to neutral, weather to base-depth-only.

    `retro` scores a PAST `as_of` with no live data: the "incoming" storm is
    reconstructed from the snow the station actually recorded in the forward window
    (what a weekend outlook really turned out to be). Thaw/weather stay absent --
    the DB stores snow, not temperature. `retro` and `use_network` are exclusive;
    retro implies offline.
    """
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    metric = mountain_metric(m)
    wy_start = mountain_wy_start(m)
    terrain = mountain_terrain(key)
    siting = siting_factor(key, obs, wy_start, metric)
    season = grade_season_to_date(obs, as_of=as_of, metric=metric,
                                  season_start_dowy=mountain_season_start(m),
                                  wy_start_month=wy_start)
    month = grade_rolling_window(obs, as_of=as_of, metric=metric, wy_start_month=wy_start)
    base = grade_base(obs, as_of=as_of, wy_start_month=wy_start)

    window = m.get("season_window")
    sp = None
    if window:
        sp = season_progress(as_of or date.today(), window["start"], window["end"])

    fresh = fresh_snow_total(obs, as_of=as_of)
    fresh_24h = fresh_snow_total(obs, as_of=as_of, window_days=1)   # powder alerts
    fresh_48h = fresh_snow_total(obs, as_of=as_of, window_days=2)   # top-picks panel
    # The comparable score's "fresh" input: a shorter, more "right now" window
    # than the 7-day figure above (see config.GLOBAL_SCORE_WEIGHTS docstring).
    fresh_72h = fresh_snow_total(obs, as_of=as_of, window_days=COMPARABLE_FRESH_WINDOW_DAYS)

    outlook = None
    if use_network:
        try:
            outlook = fetch_outlook_for_mountain(key)
        except Exception:  # noqa: BLE001 -- offline/degraded is fine, stay neutral
            outlook = None

    forecast_sub = None
    forecast_72h_in = None
    per_horizon_out = None       # 24/48/72h breakout for the expandable card section
    incoming = None
    weather = None
    weather_q = None
    thaw = 0.0
    refreeze = 0.0
    if outlook is not None:
        thaw = score_mod.thaw_index(outlook.rain_72h_in, outlook.tmax_72h_f,
                                    season_progress=sp)
        rec = outlook.recent
        if rec is not None:
            refreeze = score_mod.refreeze_index(
                rec.rain_72h_in, rec.tmax_72h_f, rec.tmin_24h_f, fresh)
        try:
            # The "incoming" badge stays exactly as before -- the single biggest
            # of the 24/72h storm windows, unrelated to the horizon blend below.
            inc = forecast_incoming_storms(key, db_path, outlook=outlook, obs=obs)
            incoming = max(inc, key=lambda s: s.total_inches) if inc else None
        except Exception:  # noqa: BLE001
            pass
        # The forecast SUB-SCORE, in contrast, blends 24/48/72h (near-term
        # weighted heaviest) with a temperature-based precip-phase correction --
        # see weighted_incoming_percentile / config.FORECAST_HORIZON_WEIGHTS.
        weighted_pct, has, per_horizon = weighted_incoming_percentile(
            key, outlook, db_path, obs=obs)
        # The comparable score's "forecast" input: the absolute (not
        # percentile) 72h phase-adjusted total -- "how much more is coming",
        # in the same inches unit as the other three comparable inputs.
        forecast_72h_in = next(
            (ph["predicted_inches"] for ph in per_horizon if ph["horizon_hours"] == 72), None)
        per_horizon_out = per_horizon
        # The 4-10 day medium-range band folds in on top, at a small
        # confidence-tapered weight (see combine_forecast_percentile /
        # config.MEDIUM_RANGE) -- it can nudge the blend but never dominate it.
        mr_pct = medium_range_percentile(key, outlook.medium_range, db_path, obs=obs)
        combined_pct = combine_forecast_percentile(
            weighted_pct, mr_pct,
            outlook.medium_range.weight_factor if outlook.medium_range else 0.0)
        mr_has_snow = outlook.medium_range is not None and \
            outlook.medium_range.mid_in >= STORM_THRESHOLDS["grade_baseline_min_inches"]
        forecast_sub = score_mod.forecast_score(combined_pct, has or mr_has_snow, thaw=thaw)
        weather = outlook.current
        if weather is not None:
            weather_q = score_mod.weather_quality(
                weather.temperature_f, weather.wind_mph, weather.sky_cover_pct)
        # Best-effort log of what was predicted, for the forecast-accuracy
        # backtest (forecast_accuracy). A logging failure must never sink a
        # scorecard render.
        try:
            when = as_of or date.today()
            log_rows = [(key, when, ph["horizon_hours"], ph["predicted_inches"],
                         ph["predicted_percentile"], ph["tmax_f"]) for ph in per_horizon]
            if outlook.medium_range is not None:
                log_rows.append((key, when, outlook.medium_range.horizon_hours,
                                 outlook.medium_range.mid_in, mr_pct, None))
            forecast_log.record_many(db_path, log_rows)   # one connection, not ~5
        except Exception:  # noqa: BLE001
            pass
    elif retro:
        # Historical date: the "incoming" storm is what actually fell next, read
        # from the DB. Snow only -- no thaw/weather without stored temperature.
        inc = retro_incoming_storms(key, as_of, db_path, obs=obs)
        incoming = max(inc, key=lambda s: s.total_inches) if inc else None
        has = incoming is not None and \
            incoming.total_inches >= STORM_THRESHOLDS["grade_baseline_min_inches"]
        forecast_sub = score_mod.forecast_score(
            incoming.percentile if incoming else None, has, thaw=0.0)

    conditions_sub = score_mod.conditions_score(
        base.percentile, fresh_7d_inches=fresh, weather_q=weather_q)
    conditions_sub = score_mod.apply_refreeze(conditions_sub, refreeze)
    offset = m.get("base_offset_in", DEFAULT_BASE_OFFSET_IN)
    eff_depth = settled_cover_depth(obs, as_of or date.today(), base_offset_in=offset)
    cover = score_mod.cover_factor(eff_depth)
    age = observation_age_days(obs, as_of or date.today())
    stale = age is not None and age >= DATA_STALE_DAYS
    # True / False / None(unknown). Gates BOTH the overall score and the
    # within-region rank, so the two can never disagree about whether the mountain
    # is skiable. Note "in_season" in `subscores` is an unrelated legacy key -- it
    # means the trailing-30d percentile, not this gate.
    in_season = score_mod.is_in_season(eff_depth, fresh)
    # A snowmaking resort inside its season window is open whatever its valley
    # station reads (config.SNOWMAKING_OPEN).
    on_snowmaking = score_mod.open_on_snowmaking(
        in_season, key in SNOWMAKING_OPEN,
        bool(window) and in_season_window(as_of or date.today(),
                                          tuple(window["start"]), tuple(window["end"])),
        stale)
    if on_snowmaking:
        in_season = True
    # Absolute skiability: the honest "how good is the skiing right now", from
    # inches only (settled base + recency/horizon-weighted fresh+forecast, scaled
    # by surface/weather quality). This is the headline that governs the grade in
    # both directions -- see score.skiability_score / SKIABILITY_GRADE_THRESHOLDS.
    # New-snow density (Phase 2): light/dry vs. heavy/wet snow of the same depth.
    # Tier 1 -- measured SWE-gain/depth-gain from stored obs (SNOTEL + Mammoth);
    # Tier 2 -- a snowfall-weighted recent temperature from the Open-Meteo recent
    # pull, for everyone else. `density_ratio` is a water fraction; None when there
    # was no meaningful recent snow to judge (density then drops out, neutral).
    density_ratio = measured_new_snow_density(obs, as_of)
    if density_ratio is None and outlook is not None and outlook.recent is not None:
        rec = outlook.recent
        if rec.snowfall_72h_in is not None and rec.snowfall_72h_in >= DENSITY_MIN_SNOW_IN:
            density_ratio = score_mod.density_from_temp(rec.snow_temp_72h_f)
    density_quality = score_mod.density_score(density_ratio)     # 0-100 or None
    density_factor = score_mod.density_powder_factor(density_ratio)   # [floor,1]
    # Wind loading/scour (Phase 3): sustained recent wind strips/slabs fresh snow.
    # Magnitude comes from the Open-Meteo recent pull (every mountain borrows it);
    # the scour penalty is gated by how much loose new snow there is to move.
    wind_mph = outlook.recent.wind_sustained_72h_mph \
        if (outlook is not None and outlook.recent is not None) else None
    wind_quality = score_mod.wind_quality(wind_mph)              # 0-100 or None
    wind_scour = score_mod.wind_scour_index(wind_mph, fresh_72h)  # 0..1
    # Buried rain/melt crust (Phase 5b, pillow stations only): a longer memory than
    # the trailing-72h refreeze. The skiability headline, the quality score, and the
    # commentary see the WORSE of the two; the self-relative `overall`/conditions
    # keep the trailing signal alone (buried crust is inferential, so we contain it).
    buried = buried_crust_index(obs, as_of)
    effective_crust = max(refreeze, buried or 0.0)
    # The skiability HEADLINE uses effective_crust even offline (a buried crust is
    # real whether or not we have a live forecast). The snow-quality AGGREGATE and
    # the commentary stay outlook-gated, though: a lone "no buried crust" reading
    # with nothing else known isn't a full quality verdict, and emitting one would
    # break the honest offline null (Phase 0) and inflate retro leaderboards.
    crust_for_quality = effective_crust if outlook is not None else None
    # Age-decayed on-ground powder (Phase 5): replaces the recent/week/7-day-cliff
    # step. Passed as BOTH the recent and 7-day args so effective_powder_in's
    # week bucket contributes nothing (the decay already spans the whole window);
    # the density factor still discounts it, and the forecast term still adds on.
    decayed_powder = decayed_new_snow_in(obs, as_of, refreeze=effective_crust)
    skiability = score_mod.skiability_score(
        eff_depth, decayed_powder, decayed_powder, forecast_72h_in,
        weather_q=weather_q, refreeze=effective_crust, thaw=thaw,
        recent_density_factor=density_factor, wind_scour=wind_scour)
    # Early-season head start (config.PRESEASON): replaces the skiing grade and the
    # live rank. A quiet station gets none rather than a grade off old snow.
    preseason = None
    season_ended = None
    if window and key not in NO_FIXED_SEASON:
        when = as_of or date.today()
        if not stale and score_mod.in_preseason_window(
                days_from_season_start(when, window["start"]), in_season):
            preseason = score_mod.preseason_score(eff_depth, fresh, forecast_72h_in)
        # Snow can outlast the lifts, so past its season a mountain has no skiing
        # grade or rank however deep the base (config.POST_SEASON).
        override = SEASON_END_OVERRIDES.get(key)
        season_ended = season_ended_on(when, window["start"], window["end"],
                                       POST_SEASON["grace_days"], PRESEASON["lead_days"],
                                       date(*override) if override else None)
    # Explainable "how good is the surface" signal (Phase 0 scaffold): one named,
    # debuggable number built from the surface-quality signals already computed
    # here. crust/thaw are only meaningful with a forecast, so they read None
    # off-network (matching the thaw_index/refreeze_index card fields below);
    # density/wind are placeholders until Phases 2/3. SCAFFOLD ONLY -- surfaced on
    # the card but weighted 0 everywhere, so it moves no grade. See
    # config.SNOW_QUALITY_WEIGHTS / docs/snow-quality-plan.md.
    snow_quality = score_mod.snow_quality_score(
        weather_q=weather_q,
        refreeze=crust_for_quality,
        thaw=thaw if outlook is not None else None,
        density=density_quality,
        wind=wind_quality)
    # Best-effort log of the live-only quality inputs (wind/thaw/warmth have no
    # stored history, so this is the only way they can ever be backtested -- see
    # ski/quality_log.py). Live path only; a logging failure never sinks a card.
    if outlook is not None:
        try:
            rec = outlook.recent
            cur = outlook.current
            quality_log.record(db_path, key, as_of or date.today(), outlook.provider, {
                "wind_sustained_72h_mph": wind_mph,
                "wind_quality": wind_quality,
                "wind_scour": wind_scour,
                "thaw_index": thaw,
                "refreeze_index": refreeze,
                "weather_quality": weather_q,
                "current_temp_f": cur.temperature_f if cur else None,
                "current_wind_mph": cur.wind_mph if cur else None,
                "sky_cover_pct": cur.sky_cover_pct if cur else None,
                "rain_72h_in": outlook.rain_72h_in,
                "tmax_72h_f": outlook.tmax_72h_f,
                "recent_rain_72h_in": rec.rain_72h_in if rec else None,
                "recent_tmax_72h_f": rec.tmax_72h_f if rec else None,
                "recent_tmin_24h_f": rec.tmin_24h_f if rec else None,
                "recent_snowfall_72h_in": rec.snowfall_72h_in if rec else None,
                "recent_snow_temp_72h_f": rec.snow_temp_72h_f if rec else None,
                "density_ratio": density_ratio,
                "snow_quality": snow_quality.value if snow_quality else None,
            })
        except Exception:  # noqa: BLE001
            pass
    subscores = {
        "season": season.percentile,
        "in_season": month.percentile,
        "forecast": forecast_sub,
        "conditions": conditions_sub,
    }
    return {
        "season": season, "month": month, "base": base,
        "incoming": incoming, "weather": weather, "weather_quality": weather_q,
        "fresh_7d": fresh, "fresh_24h": fresh_24h,
        "fresh_48h": fresh_48h, "fresh_72h": fresh_72h, "cover_factor": cover, "effective_depth": eff_depth,
        "in_season": in_season, "open_on_snowmaking": on_snowmaking,
        "data_age_days": age, "stale": stale,
        "skiability": skiability, "snow_quality": snow_quality,
        "preseason": preseason, "season_ended": season_ended,
        # New-snow water fraction (Phase 2), for the card + commentary. None when
        # there was no meaningful recent snow to judge.
        "new_snow_density": density_ratio,
        # Wind (Phase 3): sustained recent wind (mph) and the resulting scour
        # penalty 0..1, for the card + commentary. None/0 off the live path.
        "wind_sustained_mph": wind_mph,
        "wind_scour": wind_scour,
        # Per-horizon 24/48/72h forecast breakout (predicted inches + percentile),
        # for the card's expandable forecast section. None off the live path.
        "forecast_horizons": per_horizon_out,
        "outlook": outlook, "thaw_index": thaw if outlook is not None else None,
        # Crust severity the headline/quality/commentary see: the worse of the
        # trailing-72h refreeze and the Phase 5b buried crust. None when neither is
        # known (no outlook and not a pillow station).
        "refreeze_index": crust_for_quality,
        # The buried-crust component on its own (Phase 5b), so the card/commentary
        # can tell an OLD buried rain crust from a fresh melt-freeze. None off pillow.
        "buried_crust_index": buried,
        # Absolute, cross-mountain-comparable inputs for ski.comparable's
        # global/regional score -- distinct from the self-relative percentiles
        # above (see config.GLOBAL_SCORE_WEIGHTS).
        # Siting-calibrated RANKING inputs only (config.SITING_CALIBRATION): a
        # proxy/valley station under-catches what the ski terrain gets, so the
        # cross-mountain quantity comparison corrects toward the resort's
        # published annual snowfall. The skiability headline, cover gate, and
        # in-season gate above deliberately stay UNcalibrated -- they answer
        # "is there snow at the station", not "how does it rank".
        "comparable_inputs": {
            "base_in": None if eff_depth is None else eff_depth * siting,
            "fresh_in": None if fresh_72h is None else fresh_72h * siting,
            "season_in": comparable_season_in(obs, m, as_of, siting),
            "forecast_in": forecast_72h_in,
            # Phase 4: the 0-100 SnowQuality value joins the leaderboard blend as a
            # quality component (percentile-ranked across the population like the
            # inches inputs). Not inches, but a comparable cross-mountain quantity.
            # None (no recent storm / off-network) simply drops out of the blend.
            "quality": snow_quality.value,
            # Mountain character (config.TERRAIN_STATS): STATIC facts about the
            # resort itself, not today's conditions -- present on every live row
            # regardless of season/network, since a mountain's size and terrain
            # mix don't depend on the weather. See config.GLOBAL_SCORE_WEIGHTS.
            # .get() so a resort missing one field (e.g. no published acreage)
            # simply carries None there -- drops out of that component's blend.
            "vertical_drop_ft": terrain.get("vertical_drop_ft"),
            "skiable_acres": terrain.get("skiable_acres"),
            "pct_advanced_expert": terrain.get("pct_advanced_expert"),
        },
        "subscores": subscores, "season_progress": sp,
    }


def _latest_within(obs: pd.DataFrame, as_of: date, field: str,
                   days: int) -> float | None:
    """Most recent non-null `field` in the `days` before `as_of`, else None.

    Deliberately looser than `grade_base`'s +/-3 day date-matching. That tolerance
    exists to line a value up against the same calendar day in history; this one
    just asks "what is on the ground now", and a 4-day-old reading answers it fine.
    (Alta reported 0.0" on Jul 6; on Jul 10 the tighter window called that "no
    data" and sent the gate to a proxy that invented 100 inches of base.)
    """
    end = pd.Timestamp(as_of)
    start = end - pd.Timedelta(days=days)
    win = obs[(obs["date"] >= start) & (obs["date"] <= end)].dropna(subset=[field])
    return None if win.empty else float(win.iloc[-1][field])


def _last_reading(obs: pd.DataFrame, as_of: date,
                  field: str) -> tuple[float, pd.Timestamp] | tuple[None, None]:
    """The most recent non-null `field` at or before `as_of`, at ANY age."""
    rows = obs[obs["date"] <= pd.Timestamp(as_of)].dropna(subset=[field])
    if rows.empty:
        return None, None
    last = rows.iloc[-1]
    return float(last[field]), last["date"]


def _snowfall_since(obs: pd.DataFrame, after: pd.Timestamp, as_of: date) -> float:
    """New snow reported strictly after `after`, through `as_of`. 0.0 if silent."""
    win = obs[(obs["date"] > after) & (obs["date"] <= pd.Timestamp(as_of))]["new_snow_24hr"]
    return 0.0 if win.notna().sum() == 0 else float(win.sum(skipna=True))


def _carried_forward_cover(obs: pd.DataFrame, as_of: date) -> float | None:
    """A stale-but-known BARE reading, carried forward. See config.IN_SEASON_GATE.

    Seasonal stations (ACIS COOP, mostly) report 0.0" through the spring and then
    stop for the summer. Their last word was "no snow", and snow cannot appear
    without snowfall -- so if nothing has fallen since, the mountain is still bare.
    Without this, that known zero degrades to "unknown", the cover gate disengages,
    and a season-to-date percentile from last winter carries a bare mountain to the
    top of the leaderboard in July.

    Deliberately narrow. Only a sub-threshold reading carries: a station that went
    quiet holding a deep base may have melted out, and we genuinely don't know. Any
    reported snowfall since the reading voids it. And it expires after
    `carry_forward_days`, so a station that dies in autumn isn't called bare all
    winter.
    """
    limit = IN_SEASON_GATE["min_depth_in"]
    depth, when = _last_reading(obs, as_of, "snow_depth_inches")
    if depth is None:
        swe, when = _last_reading(obs, as_of, "swe_inches")
        depth = None if swe is None else swe * COVER_GATE["swe_to_depth_ratio"]
    if depth is None or depth >= limit:
        return None
    if (pd.Timestamp(as_of) - when).days > IN_SEASON_GATE["carry_forward_days"]:
        return None
    if _snowfall_since(obs, when, as_of) > 0:
        return None       # it snowed after that reading; cover may have grown
    return depth


def observation_age_days(obs: pd.DataFrame, as_of: date) -> int | None:
    """Days between `as_of` and the most recent observation carrying ANY usable
    field (depth / SWE / new snow). None when the station has never reported.

    This is the staleness signal `mountain_scorecard` surfaces (`data_age_days`)
    and `apply_stale_cap` gates on -- a station that has gone entirely silent, as
    opposed to one reporting a known bare reading (which the cover/in-season gates
    already handle via carry-forward)."""
    if obs is None or obs.empty:
        return None
    end = pd.Timestamp(as_of)
    got = obs[obs["date"] <= end].dropna(
        subset=["snow_depth_inches", "swe_inches", "new_snow_24hr"], how="all")
    if got.empty:
        return None
    return int((end - got["date"].max()).days)


def settled_cover_depth(obs: pd.DataFrame, as_of: date,
                        base_offset_in: float = 0.0) -> float | None:
    """Best available estimate of the settled base depth ON THE GROUND NOW.

    Every branch is a STOCK. The previous version fell back to the season-to-date
    total -- a flow that only ever grows -- so a mountain that accumulated 33" of
    water over the winter still read as 100" of base in July and the cover gate
    opened all the way for bare ground.

    Preference order, best evidence first:
      1. measured snow depth, within recency_days         (49/79 mountains)
      2. current SWE x swe_to_depth_ratio, within recency (SWE pillows: CDEC, BC-SWS)
      3. trailing-30d snowfall x snowfall_settle_ratio    (snowfall-only: ECCC, ACIS)
      4. a stale but sub-threshold reading, carried forward when no snow has
         fallen since (seasonal stations that stop reporting in summer)

    (3) is a real estimate, not a fudge: it decays as snowfall stops, which is the
    whole point. Snowfall-only stations would otherwise have NO cover gate at all,
    which is strictly more permissive than the bug we're fixing.

    None when the station reports nothing usable -- an unknown cover, not a zero.

    `base_offset_in` (a mountain's valley-station under-read correction, see
    config.DEFAULT_BASE_OFFSET_IN) lifts a POSITIVE reading only. A station reading
    0" is genuinely bare and stays bare, so the offset can never manufacture summer
    cover; the carried-forward BARE branch is likewise never lifted.
    """
    if obs is None or obs.empty:
        return None
    recency = IN_SEASON_GATE["recency_days"]

    def lift(v: float | None) -> float | None:
        return v + base_offset_in if (v is not None and v > 0) else v

    depth = _latest_within(obs, as_of, "snow_depth_inches", recency)
    if depth is not None:
        return lift(depth)

    swe = _latest_within(obs, as_of, "swe_inches", recency)
    if swe is not None:
        return lift(swe * COVER_GATE["swe_to_depth_ratio"])

    recent_snowfall = fresh_snow_total(obs, as_of, window_days=30)
    if recent_snowfall is not None:
        return lift(recent_snowfall * COVER_GATE["snowfall_settle_ratio"])

    return _carried_forward_cover(obs, as_of)


def fresh_snow_total(obs: pd.DataFrame, as_of: date | None = None,
                     window_days: int = FRESH_WINDOW_DAYS) -> float | None:
    """Total new snow (inches) over the trailing `window_days` ending `as_of`.

    Absolute inches, not a percentile -- the cross-mountain "did it snow lately"
    signal. None when the window has no usable observations (e.g. SWE-only
    stations, or the station hasn't reported recently)."""
    if obs is None or obs.empty:
        return None
    as_of = as_of or date.today()
    end = pd.Timestamp(as_of)
    start = end - pd.Timedelta(days=window_days - 1)
    win = obs[(obs["date"] >= start) & (obs["date"] <= end)]["new_snow_24hr"]
    if win.notna().sum() == 0:
        return None
    return float(win.sum(skipna=True))


def decayed_new_snow_in(obs: pd.DataFrame, as_of: date | None = None,
                        refreeze: float = 0.0) -> float | None:
    """Age-decayed on-ground powder inches for the skiability headline (Phase 5).

    Each day's new snow is weighted by 0.5 ** (age_days / half_life), summed over
    the trailing POWDER_DECAY['max_age_days']. The half-life is POWDER_DECAY's cold
    value when the pack is undisturbed and shortens toward `min_half_life_days` as
    the recent melt-freeze (`refreeze`, 0..1) rises -- so cold powder lingers and
    thawed powder fades fast. Continuous, so there is no hard 7-day cliff: a storm
    eight days ago still counts, just less than the same storm yesterday.

    None when the window has no usable new-snow observations (same convention as
    fresh_snow_total)."""
    if obs is None or obs.empty:
        return None
    as_of = as_of or date.today()
    end = pd.Timestamp(as_of)
    p = POWDER_DECAY
    start = end - pd.Timedelta(days=p["max_age_days"] - 1)
    win = obs[(obs["date"] >= start) & (obs["date"] <= end)][["date", "new_snow_24hr"]]
    if win["new_snow_24hr"].notna().sum() == 0:
        return None
    melt = max(0.0, min(1.0, refreeze))
    half_life = max(p["min_half_life_days"], p["half_life_days_cold"] / (1.0 + p["melt_accel"] * melt))
    age_days = (end - win["date"]).dt.days.clip(lower=0)
    # Same exponential kernel as the Trip Predictor's lead-time decay, one source of
    # truth (score.decay_weight). .map over the <=max_age_days-row window is cheap --
    # this is not the hot full-history path _prepare warns about.
    weights = age_days.map(lambda a: score_mod.decay_weight(a, half_life))
    contrib = win["new_snow_24hr"].clip(lower=0).fillna(0.0) * weights
    return float(contrib.sum())


def buried_crust_index(obs: pd.DataFrame, as_of: date | None = None) -> float | None:
    """Severity 0 (none) .. 1 (firm buried ice) of a persisting rain/melt crust,
    from the stored pillow record (Phase 5b). SNOTEL + Mammoth only.

    A rain-on-snow or strong melt pulse adds WATER without HEIGHT: a day whose SWE
    jumps by >= CRUST_MEMORY['rain_swe_in'] while depth rises no more than
    'depth_flat_in' is such a pulse (a snowfall would raise both). Each pulse's
    severity (from the SWE jump) then fades as new snow buries it -- 'bury_full_in'
    inches since the pulse largely erases it. The worst still-relevant crust wins.

    Returns None when the station lacks a usable SWE+depth pair in the window (not
    a pillow station) -- unknown, not zero, so those mountains fall back to the
    trailing refreeze signal. 0.0 when it IS a pillow station with no live crust."""
    if obs is None or obs.empty:
        return None
    as_of = as_of or date.today()
    c = CRUST_MEMORY
    end = pd.Timestamp(as_of)
    start = end - pd.Timedelta(days=c["lookback_days"] - 1)
    win = obs[(obs["date"] >= start) & (obs["date"] <= end)].sort_values("date")
    if win["swe_inches"].notna().sum() < 2 or win["snow_depth_inches"].notna().sum() < 2:
        return None                    # not a SWE+depth (pillow) station
    dswe = win["swe_inches"].diff()
    ddepth = win["snow_depth_inches"].diff()
    worst = 0.0
    for i, (_, row) in enumerate(win.iterrows()):
        ds, dd = dswe.iloc[i], ddepth.iloc[i]
        if pd.isna(ds) or pd.isna(dd):
            continue
        if ds >= c["rain_swe_in"] and dd <= c["depth_flat_in"]:
            severity = _ramp_local(ds, c["rain_swe_in"], c["rain_swe_full_in"])
            snow_since = win[win["date"] > row["date"]]["new_snow_24hr"].clip(lower=0).sum(skipna=True)
            burial = 1.0 - _ramp_local(float(snow_since), c["bury_zero_in"], c["bury_full_in"])
            worst = max(worst, severity * burial)
    return float(worst)


def _ramp_local(x: float, lo: float, hi: float) -> float:
    """0 at/below lo, 1 at/above hi, linear between (mirrors score._ramp; kept here
    so pipeline helpers don't reach into score for a two-line utility)."""
    if hi <= lo:
        return 1.0 if x >= hi else 0.0
    return min(1.0, max(0.0, (x - lo) / (hi - lo)))


def measured_new_snow_density(obs: pd.DataFrame, as_of: date | None = None,
                              window_days: int = COMPARABLE_FRESH_WINDOW_DAYS) -> float | None:
    """New-snow water fraction (SWE gain / depth gain) over the trailing window --
    the Tier-1 (measured) density signal for stations with BOTH SWE and depth
    (the 36 SNOTEL + Mammoth; verified 2026-07-17).

    Depth gain is the trailing new-snow total; water gain is the sum of positive
    day-over-day SWE changes in the window (settling/melt days, which are negative,
    don't count as new water). Returns None when either channel is missing or the
    accumulation is below DENSITY_MIN_SNOW_IN -- too little to tell light from
    heavy, so the caller falls back to the Tier-2 temperature estimate. Clamped to
    a physically plausible band so a data glitch can't emit an absurd ratio."""
    if obs is None or obs.empty:
        return None
    as_of = as_of or date.today()
    end = pd.Timestamp(as_of)
    start = end - pd.Timedelta(days=window_days - 1)
    win = obs[(obs["date"] >= start) & (obs["date"] <= end)]
    if win.empty or win["swe_inches"].notna().sum() == 0:
        return None            # no SWE channel -> not a measured-density station
    depth_gain = win["new_snow_24hr"].sum(skipna=True) if win["new_snow_24hr"].notna().any() else 0.0
    if depth_gain < DENSITY_MIN_SNOW_IN:
        return None
    # Water gain: positive SWE steps within the window, including the step from the
    # last reading just before it (so a storm that began on `start` isn't clipped).
    prior = obs[obs["date"] < start]["swe_inches"].dropna()
    swe_series = win["swe_inches"].dropna()
    if not prior.empty:
        swe_series = pd.concat([prior.iloc[[-1]], swe_series])
    water_gain = float(swe_series.diff().clip(lower=0).sum(skipna=True))
    if water_gain <= 0.0:
        return None
    # float(): depth_gain is a numpy scalar from pandas .sum(); keep the ratio a
    # plain Python float so it stays JSON-serializable through the card and the
    # snow-quality component breakdown.
    return float(max(0.02, min(0.40, water_gain / float(depth_gain))))


def season_snow_equivalent_in(season: SeasonGrade) -> float | None:
    """Season-to-date total in a common FRESH-SNOWFALL-inches unit, for ski.comparable.

    `grade_season_to_date` cumulates whichever metric a mountain's source
    provides: `swe_gain` (water-inches, the SWE networks) or `new_snow`
    (already snow-inches, the ACIS/ECCC/Open-Meteo depth-change networks). A
    global comparable pool can't mix the two, so water-inches are converted to
    fresh snowfall via SEASON_SWE_TO_SNOWFALL_RATIO (~10:1, the fresh-snow
    density) -- NOT the settled-depth ratio, which understated SWE stations
    ~3-4x and buried Utah/Colorado/Tahoe/the Rockies against snowfall-reporting
    stations. See config.SEASON_SWE_TO_SNOWFALL_RATIO.
    """
    if season is None or season.current_value is None or math.isnan(season.current_value):
        return None
    if season.metric == "swe_gain":
        return season.current_value * SEASON_SWE_TO_SNOWFALL_RATIO
    return season.current_value


def comparable_season_in(obs: pd.DataFrame, m: dict, as_of: date | None,
                         siting: float) -> float | None:
    """Siting-calibrated season total for the live ranking, counted from the same day
    for every mountain (config.SEASON_TOTAL_START_DOWY). The season GRADE stays on the
    mountain's own start, which keeps its coverage check honest."""
    snow = season_snow_equivalent_in(grade_season_to_date(
        obs, as_of=as_of, metric=mountain_metric(m),
        season_start_dowy=SEASON_TOTAL_START_DOWY, wy_start_month=mountain_wy_start(m)))
    return None if snow is None else snow * siting


def weighted_incoming_percentile(
    key: str, outlook, db_path: str = DB_PATH,
    horizons=FORECAST_HORIZONS_HOURS, weights: dict = FORECAST_HORIZON_WEIGHTS,
    obs: pd.DataFrame | None = None,
) -> tuple[float | None, bool, list[dict]]:
    """Blend the incoming-snow percentile across forecast horizons, near-term
    weighted heaviest (config.FORECAST_HORIZON_WEIGHTS -- forecast skill degrades
    fast past ~3 days). Each horizon's forecast total is first derated for
    temperature (score.phase_adjusted_snow_in): forecast precip at 38F is rain,
    not powder, and must not count toward an incoming storm.

    Percentile is ranked against the same STORM baseline (>= grade_baseline_
    min_inches historical windows) the measured storm letter grade uses -- ranking
    against every window including dry days saturates near 100 for any real storm
    (see STORM_THRESHOLDS's docstring), which would make the boost meaningless.

    Returns (weighted_percentile | None, has_incoming_snow, per_horizon) where
    per_horizon is one dict per horizon (for forecast_log / testing): percentile
    is None only when no horizon has both a phase-adjusted total and a historical
    baseline to rank it against (e.g. a brand-new station).

    `obs` (a pre-loaded observations frame, e.g. from `mountain_scorecard`) skips
    a second full-history DB read; when None it's read fresh, same as before.
    """
    m = get_mountain(key)
    if obs is None:
        obs = mountain_observations(m, db_path)
    baseline = STORM_THRESHOLDS["grade_baseline_min_inches"]
    acc = total_w = 0.0
    has_snow = False
    per_horizon = []
    for wh in horizons:
        raw = outlook.snow_in.get(wh, 0.0)
        tmax = (outlook.tmax_by_window or {}).get(wh)
        adj = score_mod.phase_adjusted_snow_in(raw, tmax)
        if adj >= baseline:
            has_snow = True
        window_days = max(1, wh // 24)
        dist = historical_window_distribution(obs, window_days, baseline) \
            if not obs.empty else np.array([])
        pct = percentile_rank(adj, dist) if dist.size else None
        w = weights.get(wh, 0.0)
        if pct is not None and w > 0:
            acc += w * pct
            total_w += w
        per_horizon.append({"horizon_hours": wh, "predicted_inches": adj,
                            "predicted_percentile": pct, "tmax_f": tmax})
    blended = acc / total_w if total_w > 0 else None
    return blended, has_snow, per_horizon


def medium_range_percentile(key: str, mr, db_path: str = DB_PATH,
                            obs: pd.DataFrame | None = None) -> float | None:
    """Percentile-rank a medium-range band's midpoint against this mountain's
    own history of that same window length -- the same STORM baseline the
    near-term horizons and the measured storm letter grade all use, so a
    medium-range read sits on the identical scale.

    `mr` is an outlook.MediumRangeBand or None. Returns None when there's no
    band, or no history to rank it against (a brand-new station). `obs` (a
    pre-loaded observations frame, e.g. from `mountain_scorecard`) skips a
    second full-history DB read; when None it's read fresh, same as before."""
    if mr is None:
        return None
    m = get_mountain(key)
    if obs is None:
        obs = mountain_observations(m, db_path)
    if obs.empty:
        return None
    window_days = max(1, mr.horizon_hours // 24)
    baseline = STORM_THRESHOLDS["grade_baseline_min_inches"]
    dist = historical_window_distribution(obs, window_days, baseline)
    return percentile_rank(mr.mid_in, dist) if dist.size else None


def combine_forecast_percentile(
    near_term_pct: float | None, mr_pct: float | None, mr_weight_factor: float,
    base_weight: float = MEDIUM_RANGE["weight"],
) -> float | None:
    """Fold the medium-range (4-10d) percentile into the near-term 24/48/72h
    blend at a small, confidence-tapered weight (config.MEDIUM_RANGE['weight']
    scaled by `mr_weight_factor`, which shrinks as the medium-range window
    reaches farther out -- see sources.outlook.medium_range_band). The
    near-term blend implicitly carries a weight of 1.0, so this tier can never
    outweigh it.

    None medium-range percentile leaves the near-term blend untouched (not
    dragged toward a fake neutral). A medium-range-only read (no near-term
    signal at all) falls back to it alone rather than returning None."""
    if mr_pct is None:
        return near_term_pct
    w = base_weight * max(0.0, min(1.0, mr_weight_factor))
    if near_term_pct is None:
        return mr_pct
    return (near_term_pct + mr_pct * w) / (1.0 + w)


def forecast_incoming_storms(
    key: str, db_path: str = DB_PATH, windows_hours=(24, 72), outlook=None,
    obs: pd.DataFrame | None = None,
) -> list[StormGrade]:
    """Grade the snow FORECAST to fall over the next 24/72h against storm history.

    Reuses the same ranking + alert logic as measured storms, so an incoming dump
    is judged on the same scale as past ones. Note the forecast measures snowfall
    while the SNOTEL baseline measures depth change (which undercounts settling),
    so forecast percentiles skew slightly high -- fine for an alert heuristic.

    `outlook` (a pre-fetched sources.outlook.Outlook) avoids a second provider
    call; when None it is fetched via the mountain's provider (NWS or Open-Meteo).
    `obs` (a pre-loaded observations frame, e.g. from `mountain_scorecard`) skips
    a second full-history DB read + season-percentile recompute; when None it's
    read fresh, same as before.
    """
    m = get_mountain(key)
    if obs is None:
        obs = mountain_observations(m, db_path)
    if outlook is None:
        outlook = fetch_outlook_for_mountain(key)
    if outlook is None:
        return []
    now = pd.Timestamp.now(tz="UTC")
    season_pct = (grade_season_to_date(
        obs, metric=mountain_metric(m),
        season_start_dowy=mountain_season_start(m),
        wy_start_month=mountain_wy_start(m)).percentile
        if not obs.empty else None)
    out = []
    for wh in windows_hours:
        # The same temperature check the forecast score applies: snow forecast
        # with a 41F high is mostly rain at the resort, and must not raise a
        # storm alert the score itself wouldn't count (score.phase_adjusted_snow_in).
        total = score_mod.phase_adjusted_snow_in(
            outlook.snow_in.get(wh, 0.0), (outlook.tmax_by_window or {}).get(wh))
        end_date = (now + pd.Timedelta(hours=wh)).date()
        floor = mountain_alert_floor(key, wh, season_pct)
        out.append(grade_storm(total, obs, wh, end_date, alert_floor=floor))
    return out


def retro_incoming_storms(
    key: str, as_of: date, db_path: str = DB_PATH, windows_hours=(24, 72),
    obs: pd.DataFrame | None = None,
) -> list[StormGrade]:
    """The RETROSPECTIVE incoming storm for a past `as_of`: instead of a live
    forecast, grade the snow the station actually recorded in the forward window
    (as_of, as_of + wh]. Same storm-grading scale as the live path, so a
    historical "good weekend" reads on the same curve as a forecast one.

    `obs` (a pre-loaded observations frame, e.g. from `mountain_scorecard`) skips
    a second full-history DB read + season-percentile recompute; when None it's
    read fresh, same as before.
    """
    m = get_mountain(key)
    if obs is None:
        obs = mountain_observations(m, db_path)
    if obs.empty:
        return []
    season_pct = grade_season_to_date(
        obs, as_of=as_of, metric=mountain_metric(m),
        season_start_dowy=mountain_season_start(m),
        wy_start_month=mountain_wy_start(m)).percentile
    start = pd.Timestamp(as_of)
    out = []
    for wh in windows_hours:
        window_days = max(1, wh // 24)
        end = start + pd.Timedelta(days=window_days)
        fwd = obs[(obs["date"] > start) & (obs["date"] <= end)]["new_snow_24hr"]
        total = float(fwd.sum(skipna=True)) if fwd.notna().any() else 0.0
        floor = mountain_alert_floor(key, wh, season_pct)
        out.append(grade_storm(total, obs, wh, end.date(), alert_floor=floor))
    return out


def forecast_accuracy(key: str, db_path: str = DB_PATH,
                      as_of: date | None = None) -> pd.DataFrame:
    """Backtest report: for every LOGGED forecast (forecast_log.record, written
    once per mountain/day/horizon by mountain_scorecard) whose horizon has fully
    elapsed, the predicted snow vs what the station actually recorded in that
    window. This is the validation loop config.FORECAST_HORIZON_WEIGHTS needs to
    be checked against over time.

    Empty until forecasts have been logged AND their horizons have elapsed -- a
    freshly-deployed station needs days to accumulate rows. Northern Hemisphere
    mountains need an in-season winter (Nov onward) before this has anything to
    say; a currently in-season Southern Hemisphere mountain can validate now.
    """
    cols = ["as_of", "horizon_hours", "predicted_inches", "actual_inches",
           "error_inches", "predicted_percentile"]
    m = get_mountain(key)
    obs = mountain_observations(m, db_path)
    log = forecast_log.read_log(db_path, mountain_key=key)
    if log.empty or obs.empty:
        return pd.DataFrame(columns=cols)

    today = as_of or date.today()
    rows = []
    for r in log.itertuples(index=False):
        made_for = pd.Timestamp(r.as_of)
        end = made_for + pd.Timedelta(hours=r.horizon_hours)
        if end.date() > today:
            continue  # horizon hasn't elapsed yet -- nothing to compare against
        fwd = obs[(obs["date"] > made_for) & (obs["date"] <= end)]["new_snow_24hr"]
        actual = float(fwd.sum(skipna=True)) if fwd.notna().any() else 0.0
        rows.append({
            "as_of": made_for.date().isoformat(),
            "horizon_hours": r.horizon_hours,
            "predicted_inches": r.predicted_inches,
            "actual_inches": actual,
            "error_inches": None if r.predicted_inches is None
                           else round(actual - r.predicted_inches, 2),
            "predicted_percentile": r.predicted_percentile,
        })
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)
