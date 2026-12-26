"""Central, tunable configuration for the ski-conditions tracker.

Everything that you might want to re-tune once you see real output lives here:
mountain -> station/grid mappings, the percentile -> letter-grade curve, storm
thresholds, and the data-quality knobs. Nothing about grading is hardcoded in
the compute path -- change a number here and re-run `report`, no DB migration.
"""

# ---------------------------------------------------------------------------
# Mountains
# ---------------------------------------------------------------------------
# Each resort maps to a historical snow station (the grading baseline) and, in the
# US, its NWS grid point (forecast + "what's coming"). `data_source` selects the
# historical network (see pipeline.SOURCES); each has its own station-id key:
#   * "snotel" (default) -> NRCS SNOTEL, the US West. `snotel_station` triplet
#     "<id>:<state>:SNTL"; SWE -> swe_gain metric.
#   * "cdec"   -> California CDEC, the eastern Sierra. `cdec_station`; SWE pillows.
#   * "bcsws"  -> BC Automated Snow Weather Stations. `bcsws_station`; SWE pillows.
#   * "acis"   -> NOAA ACIS/COOP, the US Northeast. `acis_sid` (GHCN); no SWE ->
#     new_snow (daily snowfall) metric.
#   * "eccc"   -> Environment Canada COOP. `eccc_station` (climate id); new_snow.
# NWS is US-only: Canadian (eccc/bcsws) mountains carry no grid and score on
# history + base alone. NWS grid is (office, gridX, gridY) from
# https://api.weather.gov/points/<lat>,<lon>.
#
# `verified` marks whether the station<->resort pairing and grid were confirmed
# against the live APIs. Every entry's NWS grid was resolved live and its station
# picked from live station metadata; `verified: False` flags the few where the
# station is a real compromise (distance/elevation) worth revisiting.
MOUNTAINS = {
    "alta": {
        "name": "Alta, UT",
        "snotel_station": "766:UT:SNTL",
        "snotel_name": "Snowbird",
        "nws_office": "SLC",
        "nws_grid": (108, 167),
        "latitude": 40.5883,
        "longitude": -111.6386,
        "verified": True,
        # Little Cottonwood is a high-snowfall climate; a "good day" bar. An East
        # Coast hill added later would set this far lower (e.g. {24: 4, 72: 8}).
        "storm_floor_inches": {24: 8, 72: 15},
        # Core lift-served season as (month, day). Drives dynamic score weighting.
        # A Southern-Hemisphere resort would use e.g. (6, 15) -> (10, 10).
        # Usual dates of daily operation, from resort announcements where they exist:
        # a weekend-only finish doesn't count, and one poor spring doesn't move the end.
        "season_window": {"start": (11, 20), "end": (4, 26)},
    },
    # --- North America roster (Phase 2) --------------------------------------
    # Each SNOTEL station was chosen as the nearest NRCS SNTL to the resort from
    # the live station metadata (many sit ON the mountain, e.g. "Vail Mountain",
    # "Grand Targhee", "Lone Mountain"=Big Sky); every NWS grid was resolved live
    # via api.weather.gov/points. `verified: False` marks a compromise pairing
    # (station >8 mi away or an elevation mismatch) worth revisiting, not a guess.
    # storm_floor_inches: {24: 8, 72: 15} for deep/maritime climates (Cottonwoods,
    # Tetons, Sierra, PNW), {24: 6, 72: 12} for drier continental ones (CO, MT, NM).
    # NOTE: SNOTEL does not cover the Northeast (0 stations in VT/NH/ME/NY) -- those
    # resorts need a different historical source (see README "Northeast").
    # --- Utah: Snowbird + Park City area (share Alta's SLC office) ---
    "snowbird": {
        "name": "Snowbird, UT",
        "snotel_station": "766:UT:SNTL",
        "snotel_name": "Snowbird",
        "nws_office": "SLC",
        "nws_grid": (107, 166),
        "latitude": 40.581,
        "longitude": -111.6556,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 27), "end": (5, 3)},
    },
    "park_city": {
        "name": "Park City, UT",
        "snotel_station": "814:UT:SNTL",
        "snotel_name": "Thaynes Canyon",
        "nws_office": "SLC",
        "nws_grid": (113, 169),
        "latitude": 40.6514,
        "longitude": -111.508,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 20), "end": (4, 20)},
    },
    "deer_valley": {
        "name": "Deer Valley, UT",
        "snotel_station": "814:UT:SNTL",
        "snotel_name": "Thaynes Canyon",
        "nws_office": "SLC",
        "nws_grid": (114, 168),
        "latitude": 40.6374,
        "longitude": -111.4783,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 5), "end": (4, 20)},
    },
    # --- Utah: Big Cottonwood + Wasatch-back ---
    "brighton": {
        "name": "Brighton, UT",
        "snotel_station": "366:UT:SNTL",
        "snotel_name": "Brighton",
        "nws_office": "SLC",
        "nws_grid": (110, 167),
        "latitude": 40.5977,
        "longitude": -111.5836,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 1), "end": (4, 20)},
    },
    "solitude": {
        "name": "Solitude, UT",
        "snotel_station": "366:UT:SNTL",
        "snotel_name": "Brighton",
        "nws_office": "SLC",
        "nws_grid": (110, 168),
        "latitude": 40.6199,
        "longitude": -111.5919,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (4, 20)},
    },
    "powder_mtn": {
        "name": "Powder Mountain, UT",
        "snotel_station": "1300:UT:SNTL",
        "snotel_name": "Powder Mountain",
        "nws_office": "SLC",
        "nws_grid": (108, 203),
        "latitude": 41.38,
        "longitude": -111.78,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 1), "end": (4, 20)},
    },
    # --- Colorado ---
    "vail": {
        "name": "Vail, CO",
        "snotel_station": "842:CO:SNTL",
        "snotel_name": "Vail Mountain",
        "nws_office": "GJT",
        "nws_grid": (174, 119),
        "latitude": 39.6061,
        "longitude": -106.355,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 13), "end": (4, 19)},
    },
    "breckenridge": {
        "name": "Breckenridge, CO",
        "snotel_station": "531:CO:SNTL",
        "snotel_name": "Hoosier Pass",
        "nws_office": "BOU",
        "nws_grid": (26, 53),
        "latitude": 39.4817,
        "longitude": -106.0384,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 6), "end": (4, 26)},
    },
    "aspen": {
        "name": "Aspen Mountain, CO",
        "snotel_station": "1101:CO:SNTL",
        "snotel_name": "Chapman Tunnel",
        "nws_office": "GJT",
        "nws_grid": (156, 102),
        "latitude": 39.1859,
        "longitude": -106.8175,
        "verified": False,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 26), "end": (4, 19)},
    },
    "steamboat": {
        "name": "Steamboat, CO",
        "snotel_station": "457:CO:SNTL",
        "snotel_name": "Dry Lake",
        "nws_office": "GJT",
        "nws_grid": (162, 159),
        "latitude": 40.457,
        "longitude": -106.8045,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 21), "end": (4, 19)},
    },
    "winter_park": {
        "name": "Winter Park, CO",
        "snotel_station": "1186:CO:SNTL",
        "snotel_name": "Fool Creek",
        "nws_office": "BOU",
        "nws_grid": (37, 70),
        "latitude": 39.8868,
        "longitude": -105.7625,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 22)},
    },
    "telluride": {
        "name": "Telluride, CO",
        # Alta Lakes (1344) is 3.8 mi but only began 2025; Red Mountain Pass has a
        # 46-yr record at matching alpine elevation, 6 mi south.
        "snotel_station": "713:CO:SNTL",
        "snotel_name": "Red Mountain Pass",
        "nws_office": "GJT",
        "nws_grid": (116, 49),
        "latitude": 37.9375,
        "longitude": -107.8123,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 5)},
    },
    "copper": {
        "name": "Copper Mountain, CO",
        "snotel_station": "415:CO:SNTL",
        "snotel_name": "Copper Mountain",
        "nws_office": "BOU",
        "nws_grid": (22, 54),
        "latitude": 39.5022,
        "longitude": -106.1497,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 6), "end": (5, 3)},
    },
    "keystone": {
        "name": "Keystone, CO",
        "snotel_station": "505:CO:SNTL",
        "snotel_name": "Grizzly Peak",
        "nws_office": "BOU",
        "nws_grid": (29, 58),
        "latitude": 39.6084,
        "longitude": -105.9437,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 5)},
    },
    "arapahoe_basin": {
        "name": "Arapahoe Basin, CO",
        "snotel_station": "505:CO:SNTL",
        "snotel_name": "Grizzly Peak",
        "nws_office": "BOU",
        "nws_grid": (32, 59),
        "latitude": 39.6425,
        "longitude": -105.8719,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (10, 15), "end": (6, 1)},
    },
    # --- Wyoming / Montana / Idaho ---
    "jackson_hole": {
        "name": "Jackson Hole, WY",
        "snotel_station": "689:WY:SNTL",
        "snotel_name": "Phillips Bench",
        # Phillips Bench (8,170 ft) sits off-resort near Teton Pass and reads like
        # Jackson Hole's Mid-Mountain plot (8,180 ft), while Grand Targhee's SNOTEL
        # sits at 9,260 ft -- so Jackson was graded on mid-mountain snow. Checked
        # against the Bridger-Teton Avalanche Center's Rendezvous Bowl study plot
        # (9,580 ft, on the mountain) on 38 days across four winters (2022-23 to
        # 2026-27): median snow depth 74" vs Phillips Bench 51.5", a median
        # day-by-day ratio of 1.42 (spread ~1.2-1.8). Every snow reading from
        # Phillips Bench is scaled by this before scoring (pipeline.
        # mountain_observations); the stored data stays raw. Replaces, not stacks
        # on, the published-snowfall siting factor (pipeline.siting_factor).
        # Backtest: scripts/backtest_station_scale.py.
        "station_scale": 1.42,
        "nws_office": "RIW",
        "nws_grid": (40, 144),
        "latitude": 43.5875,
        "longitude": -110.8279,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 27), "end": (4, 13)},
    },
    "grand_targhee": {
        "name": "Grand Targhee, WY",
        "snotel_station": "1082:WY:SNTL",
        "snotel_name": "Grand Targhee",
        "nws_office": "RIW",
        "nws_grid": (37, 154),
        "latitude": 43.7871,
        "longitude": -110.9573,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (4, 20)},
    },
    "big_sky": {
        "name": "Big Sky, MT",
        "snotel_station": "590:MT:SNTL",
        "snotel_name": "Lone Mountain",
        "nws_office": "TFX",
        "nws_grid": (82, 41),
        "latitude": 45.286,
        "longitude": -111.401,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (4, 26)},
    },
    # Yellowstone Club: private resort on Pioneer Mountain, adjoining Big Sky. It
    # publishes no snow report and has no station of its own, so it shares Big
    # Sky's Lone Mountain SNOTEL -- its season/base/fresh grades therefore track
    # Big Sky's. The NWS grid is ALSO Big Sky's for now: api.weather.gov was
    # unreachable when this was added, so re-resolve it via
    # /points/45.25,-111.45 to give the club its own forecast point. Season
    # window copied from Big Sky. verified=False until both are checked.
    "yellowstone_club": {
        "name": "Yellowstone Club, MT",
        "snotel_station": "590:MT:SNTL",
        "snotel_name": "Lone Mountain",
        "nws_office": "TFX",
        "nws_grid": (82, 41),
        "latitude": 45.25,
        "longitude": -111.45,
        "verified": False,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (4, 26)},
    },
    "bridger_bowl": {
        "name": "Bridger Bowl, MT",
        "snotel_station": "365:MT:SNTL",
        "snotel_name": "Brackett Creek",
        "nws_office": "TFX",
        "nws_grid": (102, 64),
        "latitude": 45.818,
        "longitude": -110.899,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 20)},
    },
    "sun_valley": {
        "name": "Sun Valley, ID",
        "snotel_station": "895:ID:SNTL",
        "snotel_name": "Chocolate Gulch",
        "nws_office": "PIH",
        "nws_grid": (48, 93),
        "latitude": 43.671,
        "longitude": -114.351,
        "verified": False,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 26), "end": (4, 20)},
    },
    "schweitzer": {
        "name": "Schweitzer, ID",
        "snotel_station": "738:ID:SNTL",
        "snotel_name": "Schweitzer Basin",
        "nws_office": "OTX",
        "nws_grid": (171, 119),
        "latitude": 48.369,
        "longitude": -116.623,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 27), "end": (4, 12)},
    },
    # --- California: Tahoe / Sierra ---
    "palisades_tahoe": {
        "name": "Palisades Tahoe, CA",
        "snotel_station": "784:CA:SNTL",
        "snotel_name": "Palisades Tahoe",
        "nws_office": "REV",
        "nws_grid": (28, 94),
        "latitude": 39.197,
        "longitude": -120.2357,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 25), "end": (5, 24)},
    },
    "heavenly": {
        "name": "Heavenly, CA",
        "snotel_station": "518:CA:SNTL",
        "snotel_name": "Heavenly Valley",
        "nws_office": "REV",
        "nws_grid": (36, 81),
        "latitude": 38.935,
        "longitude": -119.94,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (4, 25)},
    },
    "kirkwood": {
        "name": "Kirkwood, CA",
        "snotel_station": "1067:CA:SNTL",
        "snotel_name": "Carson Pass",
        "nws_office": "STO",
        "nws_grid": (91, 63),
        "latitude": 38.6847,
        "longitude": -120.0654,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 4), "end": (4, 13)},
    },
    # --- Pacific Northwest ---
    "crystal_mtn": {
        "name": "Crystal Mountain, WA",
        "snotel_station": "642:WA:SNTL",
        "snotel_name": "Morse Lake",
        "nws_office": "SEW",
        "nws_grid": (145, 31),
        "latitude": 46.935,
        "longitude": -121.474,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 27), "end": (5, 3)},
    },
    "stevens_pass": {
        "name": "Stevens Pass, WA",
        "snotel_station": "791:WA:SNTL",
        "snotel_name": "Stevens Pass",
        "nws_office": "SEW",
        "nws_grid": (165, 67),
        "latitude": 47.7448,
        "longitude": -121.089,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 4), "end": (4, 15)},
    },
    "baker": {
        "name": "Mt Baker, WA",
        "snotel_station": "909:WA:SNTL",
        "snotel_name": "Wells Creek",
        "nws_office": "SEW",
        "nws_grid": (157, 123),
        "latitude": 48.857,
        "longitude": -121.679,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (4, 20)},
    },
    "hood_meadows": {
        "name": "Mt Hood Meadows, OR",
        "snotel_station": "651:OR:SNTL",
        "snotel_name": "Mt Hood Test Site",
        "nws_office": "PQR",
        "nws_grid": (144, 88),
        "latitude": 45.331,
        "longitude": -121.665,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (5, 3)},
    },
    "bachelor": {
        "name": "Mt Bachelor, OR",
        "snotel_station": "815:OR:SNTL",
        "snotel_name": "Three Creeks Meadow",
        "nws_office": "PDT",
        "nws_grid": (23, 40),
        "latitude": 43.9793,
        "longitude": -121.688,
        "verified": False,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 4), "end": (5, 10)},
    },
    # --- New Mexico ---
    "taos": {
        "name": "Taos Ski Valley, NM",
        "snotel_station": "1168:NM:SNTL",
        "snotel_name": "Taos Powderhorn",
        "nws_office": "ABQ",
        "nws_grid": (147, 185),
        "latitude": 36.596,
        "longitude": -105.447,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 26), "end": (4, 15)},
    },
    # --- Alaska + additional US majors (SNOTEL; stations on-mountain) ---
    "alyeska": {
        "name": "Alyeska, AK",
        "snotel_station": "1103:AK:SNTL",
        "snotel_name": "Mt. Alyeska",
        "nws_office": "AER",
        "nws_grid": (157, 227),
        "latitude": 60.97,
        "longitude": -149.09,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 28), "end": (4, 25)},
    },
    "wolf_creek": {
        "name": "Wolf Creek, CO",
        "snotel_station": "874:CO:SNTL",
        "snotel_name": "Wolf Creek Summit",
        "nws_office": "PUB",
        "nws_grid": (15, 36),
        "latitude": 37.4722,
        "longitude": -106.793,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 1), "end": (4, 5)},
    },
    "mt_rose": {
        "name": "Mt Rose, NV",
        "snotel_station": "652:NV:SNTL",
        "snotel_name": "Mt Rose Ski Area",
        "nws_office": "REV",
        "nws_grid": (41, 98),
        "latitude": 39.3287,
        "longitude": -119.885,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 25), "end": (4, 25)},
    },
    "bogus_basin": {
        "name": "Bogus Basin, ID",
        "snotel_station": "978:ID:SNTL",
        "snotel_name": "Bogus Basin",
        "nws_office": "BOI",
        "nws_grid": (138, 92),
        "latitude": 43.7626,
        "longitude": -116.101,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 1)},
    },
    "brian_head": {
        "name": "Brian Head, UT",
        "snotel_station": "1154:UT:SNTL",
        "snotel_name": "Brian Head",
        "nws_office": "SLC",
        "nws_grid": (49, 42),
        "latitude": 37.7025,
        "longitude": -112.8497,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 6), "end": (4, 10)},
    },
    # --- Eastern Sierra (CDEC; SWE pillows, so swe_gain metric) ---
    "mammoth": {
        "name": "Mammoth Mountain, CA",
        "data_source": "cdec",
        "cdec_station": "MHP",
        "station_name": "Mammoth Pass",
        "nws_office": "REV",
        "nws_grid": (57, 17),
        "latitude": 37.6308,
        "longitude": -119.0326,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 13), "end": (5, 31)},
    },
    "june_mountain": {
        "name": "June Mountain, CA",
        # Re-homed from CDEC "Gem Pass" (GEM: no SWE since 2023, no depth since
        # Dec 2024) to "Dana Meadows" (9760ft, ~21km): SWE + depth daily since
        # 2005, 119/121 winter days in 2025-26. Kept off Mammoth's MHP so June
        # stays its own data point.
        "data_source": "cdec",
        "cdec_station": "DAN",
        "station_name": "Dana Meadows",
        "nws_office": "REV",
        "nws_grid": (56, 23),
        "latitude": 37.7669,
        "longitude": -119.09,
        "verified": False,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 19), "end": (5, 1)},
    },
    # --- Canada (ECCC/MSC; no SWE -> new_snow metric; NWS is US-only so no
    #     forecast/weather -- these score on history + base). Whistler uses the
    #     on-mountain Roundhouse; Mont-Sainte-Anne station is on-hill. ---
    "whistler_blackcomb": {
        "name": "Whistler Blackcomb, BC",
        "data_source": "eccc",
        "eccc_station": "1108906",
        "station_name": "Whistler Roundhouse",
        "latitude": 50.115,
        "longitude": -122.948,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 20), "end": (5, 18)},
    },
    "kicking_horse": {
        "name": "Kicking Horse, BC",
        # Re-homed from ECCC "Golden A" (the Golden valley airport, ~785m --
        # ~1100m below the ski terrain) to BC ASWS "Caribou Creek" (2A31P): an
        # active alpine snow pillow at 2201m, a near-match to Kicking Horse's
        # ~2450m alpine bowls, vs. the airport's near-total elevation mismatch.
        # It's 24.5km away (not literally on-mountain, hence verified stays
        # False) but in the same Purcell/Columbia Mountains storm-track region
        # -- the same class of regional alpine proxy as Big White's Mission
        # Creek (25.5km, also verified False). 10 water years of history
        # (2015-2025) clear SITING_CALIBRATION's min_years=5.
        "data_source": "bcsws",
        "bcsws_station": "2A31P",
        "station_name": "Caribou Creek",
        "latitude": 51.298,
        "longitude": -117.047,
        "verified": False,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (4, 15)},
    },
    "fernie": {
        "name": "Fernie, BC",
        # Re-homed from ECCC "Fernie" (1152850, the town station: no gap over 15
        # days since 2010, then silent from 2026-08-24) to BC ASWS "Morrissey Ridge"
        # (2C09Q): a snow pillow at 1860m, ~9km away and inside the ski area's
        # elevation range, reporting since 1983. SWE only, so the card's base depth
        # reads N/A (as for Kicking Horse). `watch_station` keeps checking the old
        # one: scripts/station_health.py --watch reports when it comes back.
        "data_source": "bcsws",
        "bcsws_station": "2C09Q",
        "station_name": "Morrissey Ridge",
        "watch_station": {"data_source": "eccc", "id": "1152850", "name": "Fernie",
                          "silent_since": "2026-08-24"},
        "latitude": 49.463,
        "longitude": -115.091,
        "verified": False,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 25), "end": (4, 15)},
    },
    "sun_peaks": {
        "name": "Sun Peaks, BC",
        "data_source": "eccc",
        "eccc_station": "116C8P0",
        "station_name": "Kamloops Pratt Road",
        "latitude": 50.884,
        "longitude": -119.888,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 21), "end": (4, 10)},
    },
    "red_mountain": {
        "name": "Red Mountain, BC",
        # Re-homed from ECCC "Castlegar A" (1141455, silent since Mar 2026; its
        # successor 1141460 reports no snow) to "Nelson Rixen Creek" (760m, 36
        # winters): it records 1.5-2.5x the snow Castlegar's valley floor did.
        # BC ASWS Farron (2B02AP, 1230m) fits better once it has ~5 winters (2029).
        "data_source": "eccc",
        "eccc_station": "114EMDM",
        "station_name": "Nelson Rixen Creek",
        "latitude": 49.101,
        "longitude": -117.82,
        "verified": False,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (4, 10)},
    },
    "nakiska": {
        "name": "Nakiska, AB",
        # Re-homed from ECCC "Kananaskis" (3053600: no rows May-Aug 2026, five days
        # in late Sep, then silent) to ECCC "Banff CS" (3050519, 1397m, ~39km,
        # depth daily since 1995). Live backtest Nakiska rank error 0.06 on Banff
        # vs 0.12 on Open-Meteo. `watch_station` keeps checking Kananaskis.
        "data_source": "eccc",
        "eccc_station": "3050519",
        "station_name": "Banff CS",
        "watch_station": {"data_source": "eccc", "id": "3053600", "name": "Kananaskis",
                          "silent_since": "2026-09-24"},
        "latitude": 50.942,
        "longitude": -115.156,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 25), "end": (4, 19)},
    },
    "mont_tremblant": {
        "name": "Mont Tremblant, QC",
        # ECCC "La Macaza" (7033939) went silent Aug 2024. The ECCC "Mont-Tremblant"
        # station (7045335, 15km) is current but has only 2 winters, under the
        # siting calibration's 5-year minimum, so Open-Meteo reanalysis until ~2029.
        "data_source": "openmeteo",
        "openmeteo_id": "46.21,-74.585",
        "latitude": 46.21,
        "longitude": -74.585,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 26), "end": (4, 5)},
    },
    "mont_sainte_anne": {
        "name": "Mont-Sainte-Anne, QC",
        "data_source": "eccc",
        "eccc_station": "7045326",
        "station_name": "Mont Ste-Anne",
        "latitude": 47.075,
        "longitude": -70.904,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 10)},
    },
    "blue_mountain": {
        "name": "Blue Mountain, ON",
        # Re-homed from ECCC "Markdale" (6114979, silent since Feb 2025) to
        # "Coldwater Warminster" (285m, 47 winters, 121/121 days in 2025-26). It is
        # ~63km east but in the same Georgian Bay snowbelt; unverified against the
        # resort, hence verified False.
        "data_source": "eccc",
        "eccc_station": "6111769",
        "station_name": "Coldwater Warminster",
        "latitude": 44.501,
        "longitude": -80.311,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 15), "end": (3, 25)},
    },
    # --- Canada / BC interior (BC ASWS snow pillows -> SWE, swe_gain metric;
    #     fills the Revelstoke/Silver Star/Big White gap ECCC COOP can't). ---
    "revelstoke": {
        "name": "Revelstoke, BC",
        "data_source": "bcsws",
        "bcsws_station": "2A06P",
        "station_name": "Mount Revelstoke",
        "latitude": 50.958,
        "longitude": -118.163,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (12, 5), "end": (4, 14)},
    },
    "silver_star": {
        "name": "Silver Star, BC",
        "data_source": "bcsws",
        "bcsws_station": "2F10P",
        "station_name": "Silver Star Mountain",
        "latitude": 50.3583,
        "longitude": -119.0625,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 27), "end": (4, 6)},
    },
    "big_white": {
        "name": "Big White, BC",
        "data_source": "bcsws",
        "bcsws_station": "2F05P",
        "station_name": "Mission Creek",
        "latitude": 49.716,
        "longitude": -118.933,
        "verified": False,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 25), "end": (4, 6)},
    },
    # --- Northeast (ACIS/COOP source; SNOTEL has no NE stations) -------------
    # No SWE from COOP, so these grade on the "new_snow" metric (config knob:
    # per-mountain `season_metric`). Lower storm floors -- Eastern storms are
    # smaller. Stations chosen for a reliable DAILY snowfall record; Wildcat uses
    # Pinkham Notch (on-mountain, 96 yr). See each entry's notes for compromises.
    "stowe": {
        "name": "Stowe, VT",
        "data_source": "acis",
        # The iconic on-mountain Mount Mansfield stake (USC00435416, 3950 ft) has
        # a superb 70-yr snow-DEPTH record but reports depth only every other day,
        # so a derived new-snow season metric is all gaps. Jeffersonville (3.7 mi,
        # valley) reports daily snowfall, so the season grade is reliable here.
        "acis_sid": "USC00434261",
        "station_name": "Jeffersonville",
        "season_metric": "new_snow",
        "nws_office": "BTV",
        "nws_grid": (102, 61),
        "latitude": 44.5303,
        "longitude": -72.7814,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 26)},
    },
    "killington": {
        "name": "Killington, VT",
        # Re-homed from ACIS "Chittenden" (USC00431433) to ACIS "Rutland" (USC00436995,
        # 620 ft, ~13 km west, daily since 1916). Chittenden's observer files a month
        # at a time: on 2026-12-17 its newest row was 2026-11-30, so a storm never
        # showed until the month's form came in (9" at the resort on Dec 17, nothing on
        # the card). Rutland reports every morning (2.9" that same day). Chittenden
        # isn't dead, so no `watch_station`: it would flag "back" every month.
        "data_source": "acis",
        "acis_sid": "USC00436995",
        "station_name": "Rutland",
        "season_metric": "new_snow",
        "nws_office": "BTV",
        "nws_grid": (108, 19),
        "latitude": 43.6045,
        "longitude": -72.8201,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (5, 17)},
    },
    "sugarbush": {
        "name": "Sugarbush, VT",
        "data_source": "acis",
        "acis_sid": "USC00437612",
        "station_name": "South Lincoln",
        "season_metric": "new_snow",
        "nws_office": "BTV",
        "nws_grid": (101, 42),
        "latitude": 44.136,
        "longitude": -72.9037,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 21), "end": (5, 3)},
    },
    "stratton": {
        "name": "Stratton, VT",
        "data_source": "acis",
        "acis_sid": "USC00436335",
        "station_name": "Peru",
        "season_metric": "new_snow",
        "nws_office": "ALY",
        "nws_grid": (97, 89),
        "latitude": 43.1134,
        "longitude": -72.9081,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 25), "end": (4, 10)},
    },
    "sugarloaf": {
        "name": "Sugarloaf, ME",
        "data_source": "acis",
        "acis_sid": "USC00174324",
        "station_name": "Kingfield",
        "season_metric": "new_snow",
        "nws_office": "GYX",
        "nws_grid": (59, 120),
        "latitude": 45.0314,
        "longitude": -70.3131,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 20), "end": (5, 3)},
    },
    "sunday_river": {
        "name": "Sunday River, ME",
        "data_source": "acis",
        "acis_sid": "USC00170583",
        "station_name": "Bethel 6 SSE",
        "season_metric": "new_snow",
        "nws_office": "GYX",
        "nws_grid": (46, 91),
        "latitude": 44.4735,
        "longitude": -70.8568,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 15), "end": (5, 3)},
    },
    "wildcat": {
        "name": "Wildcat, NH",
        "data_source": "acis",
        "acis_sid": "USC00276818",
        "station_name": "Pinkham Notch",
        "season_metric": "new_snow",
        "nws_office": "GYX",
        "nws_grid": (35, 80),
        "latitude": 44.2646,
        "longitude": -71.239,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 10)},
    },
    "whiteface": {
        "name": "Whiteface, NY",
        "data_source": "acis",
        "acis_sid": "USC00304555",
        "station_name": "Lake Placid 2 S",
        "season_metric": "new_snow",
        "nws_office": "BTV",
        "nws_grid": (67, 48),
        "latitude": 44.3659,
        "longitude": -73.9026,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 18)},
    },
    "hunter": {
        "name": "Hunter Mountain, NY",
        "data_source": "acis",
        # Was Phoenicia 2SW (USC00306570), which ACIS retired 2025-08-31. Repointed
        # to Delhi 2 SE, the nearest active *long-record* COOP (Catskills, elev
        # 1460 ft, 60+ yrs of daily snowfall) -- close active CoCoRaHS stations
        # exist but lack the historical coverage to rank a within-season percentile.
        "acis_sid": "USC00302036",
        "station_name": "Delhi 2 SE",
        "season_metric": "new_snow",
        "nws_office": "ALY",
        "nws_grid": (59, 39),
        "latitude": 42.1779,
        "longitude": -74.2318,
        "verified": False,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 10)},
    },
    # --- Alberta / Banff (Open-Meteo reanalysis; ECCC COOP has no snow here and
    #     the Alberta pillow network has no open historical API). ---
    "lake_louise": {
        "name": "Lake Louise, AB",
        "data_source": "openmeteo",
        "openmeteo_id": "51.4419,-116.1653",
        "latitude": 51.4419,
        "longitude": -116.1653,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 10), "end": (5, 3)},
    },
    "sunshine_village": {
        "name": "Sunshine Village, AB",
        "data_source": "openmeteo",
        "openmeteo_id": "51.0784,-115.7767",
        "latitude": 51.0784,
        "longitude": -115.7767,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 10), "end": (5, 18)},
    },
    "norquay": {
        "name": "Mt Norquay, AB",
        "data_source": "openmeteo",
        "openmeteo_id": "51.2097,-115.5952",
        "latitude": 51.2097,
        "longitude": -115.5952,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (4, 19)},
    },
    "marmot_basin": {
        "name": "Marmot Basin, AB",
        "data_source": "openmeteo",
        "openmeteo_id": "52.7997,-118.0817",
        "latitude": 52.7997,
        "longitude": -118.0817,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 15), "end": (5, 1)},
    },
    # --- Southern Hemisphere (Open-Meteo ERA5 reanalysis; global, no station
    #     network exists here). Modeled snow, so coarse but internally
    #     consistent for percentile grading. water_year auto-starts in May
    #     (latitude < 0) so the Jun-Oct season stays in one accumulation year. ---
    "perisher": {
        "name": "Perisher, AU",
        "data_source": "openmeteo",
        "openmeteo_id": "-36.4058,148.4131",
        "latitude": -36.4058,
        "longitude": 148.4131,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (6, 8), "end": (10, 5)},
        "snow_model": {"precip_multiplier": 1.5, "elevation_m": 1830},  # Spencers Creek snow course height (calibration site); grid point is 1722m
    },
    "thredbo": {
        "name": "Thredbo, AU",
        "data_source": "openmeteo",
        "openmeteo_id": "-36.5004,148.3025",
        "latitude": -36.5004,
        "longitude": 148.3025,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (6, 8), "end": (10, 5)},
        "snow_model": {"precip_multiplier": 1.5, "elevation_m": 1700},  # mid-mountain (1365-2037m); grid point 1481m is the valley
    },
    "falls_creek": {
        "name": "Falls Creek, AU",
        "data_source": "openmeteo",
        "openmeteo_id": "-36.8656,147.2861",
        "latitude": -36.8656,
        "longitude": 147.2861,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (6, 8), "end": (10, 1)},
        "snow_model": {"precip_multiplier": 1.5},  # see config.SNOW_MODEL
    },
    "mt_buller": {
        "name": "Mt Buller, AU",
        "data_source": "openmeteo",
        "openmeteo_id": "-37.1467,146.4473",
        "latitude": -37.1467,
        "longitude": 146.4473,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (6, 8), "end": (9, 25)},
        "snow_model": {"precip_multiplier": 1.5},  # see config.SNOW_MODEL
    },
    "mt_hotham": {
        "name": "Mt Hotham, AU",
        "data_source": "openmeteo",
        "openmeteo_id": "-36.9761,147.1358",
        "latitude": -36.9761,
        "longitude": 147.1358,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (6, 8), "end": (10, 1)},
        "snow_model": {"precip_multiplier": 1.5},  # see config.SNOW_MODEL
    },
    "coronet_peak": {
        "name": "Coronet Peak, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-44.9206,168.735",
        "latitude": -44.9206,
        "longitude": 168.735,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (6, 13), "end": (10, 5)},
        "snow_model": {"precip_multiplier": 0.51},  # fit to 90cm top, 2026-09-27 (snow-forecast)
    },
    "the_remarkables": {
        "name": "The Remarkables, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-45.0553,168.8144",
        "latitude": -45.0553,
        "longitude": 168.8144,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (6, 14), "end": (10, 10)},
        "snow_model": {"precip_multiplier": 0.65},  # no dated report: mean of Coronet + Cardrona (same basin)
    },
    "cardrona": {
        "name": "Cardrona, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-44.8745,168.9481",
        "latitude": -44.8745,
        "longitude": 168.9481,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (6, 14), "end": (10, 10)},
        "snow_model": {"precip_multiplier": 0.79},  # fit to 112cm upper, 2026-09-26 (snow-forecast)
    },
    "treble_cone": {
        "name": "Treble Cone, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-44.6316,168.8975",
        "latitude": -44.6316,
        "longitude": 168.8975,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (6, 27), "end": (9, 28)},
        "snow_model": {"precip_multiplier": 0.49, "elevation_m": 1580},  # mid-mountain (1200-1960m; grid point 1270m is the base); mult fit to 150cm upper, 2026-09-22
    },
    "mt_hutt": {
        "name": "Mt Hutt, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-43.4706,171.5306",
        "latitude": -43.4706,
        "longitude": 171.5306,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (6, 13), "end": (10, 10)},
        "snow_model": {"precip_multiplier": 1.0},  # fit to 5 reports at 2 elevations, Sep-Oct 2026 (log-RMSE 0.11)
    },
    "whakapapa": {
        "name": "Whakapapa, NZ",
        "data_source": "openmeteo",
        "openmeteo_id": "-39.2546,175.5606",
        "latitude": -39.2546,
        "longitude": 175.5606,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (7, 1), "end": (10, 25)},
        "snow_model": {"precip_multiplier": 0.35},  # fit to 69cm upper, 2026-09-19 (skiresort.com)
    },
    "valle_nevado": {
        "name": "Valle Nevado, CL",
        "data_source": "openmeteo",
        "openmeteo_id": "-33.3547,-70.2489",
        "latitude": -33.3547,
        "longitude": -70.2489,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (6, 15), "end": (10, 1)},
    },
    "portillo": {
        "name": "Portillo, CL",
        "data_source": "openmeteo",
        "openmeteo_id": "-32.8353,-70.1281",
        "latitude": -32.8353,
        "longitude": -70.1281,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (6, 22), "end": (9, 27)},
    },
    "nevados_de_chillan": {
        "name": "Nevados de Chillan, CL",
        "data_source": "openmeteo",
        "openmeteo_id": "-36.9058,-71.4064",
        "latitude": -36.9058,
        "longitude": -71.4064,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (6, 15), "end": (9, 20)},
    },
    "cerro_catedral": {
        "name": "Cerro Catedral, AR",
        "data_source": "openmeteo",
        "openmeteo_id": "-41.1672,-71.4406",
        "latitude": -41.1672,
        "longitude": -71.4406,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (6, 27), "end": (10, 1)},
    },
    "las_lenas": {
        "name": "Las Lenas, AR",
        "data_source": "openmeteo",
        "openmeteo_id": "-35.1497,-70.0781",
        "latitude": -35.1497,
        "longitude": -70.0781,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (6, 27), "end": (9, 30)},
    },
    # --- Europe (Open-Meteo ERA5 reanalysis, same rationale as the Southern
    #     Hemisphere block: no single open station network spans the continent,
    #     and percentile grading only needs a long internally-consistent record).
    #     Leaf regions are mountain RANGES (Alps, Pyrenees, ...), not countries:
    #     France and Italy each straddle two ranges, so the ambiguous resorts set
    #     an explicit "region" override instead of relying on the country-code
    #     parse (see ski/regions.py). ---
    # Alps -- France
    "chamonix": {
        "name": "Chamonix, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "45.9237,6.8694",
        "latitude": 45.9237,
        "longitude": 6.8694,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (5, 1)},
    },
    "val_disere": {
        "name": "Val d'Isere, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "45.4489,6.9797",
        "latitude": 45.4489,
        "longitude": 6.9797,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 28), "end": (5, 1)},
    },
    "val_thorens": {
        "name": "Val Thorens, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "45.2979,6.58",
        "latitude": 45.2979,
        "longitude": 6.58,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 20), "end": (5, 5)},
    },
    "alpe_dhuez": {
        "name": "Alpe d'Huez, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "45.091,6.0686",
        "latitude": 45.091,
        "longitude": 6.0686,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 5), "end": (4, 25)},
    },
    "la_plagne": {
        "name": "La Plagne, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "45.5062,6.6786",
        "latitude": 45.5062,
        "longitude": 6.6786,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 12), "end": (4, 25)},
    },
    # Alps -- Switzerland
    "zermatt": {
        "name": "Zermatt, CH",
        "data_source": "openmeteo",
        "openmeteo_id": "46.0207,7.7491",
        "latitude": 46.0207,
        "longitude": 7.7491,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 15), "end": (5, 1)},
    },
    "verbier": {
        "name": "Verbier, CH",
        "data_source": "openmeteo",
        "openmeteo_id": "46.0964,7.2281",
        "latitude": 46.0964,
        "longitude": 7.2281,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 3), "end": (4, 25)},
    },
    "st_moritz": {
        "name": "St. Moritz, CH",
        "data_source": "openmeteo",
        "openmeteo_id": "46.4908,9.8355",
        "latitude": 46.4908,
        "longitude": 9.8355,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 28), "end": (4, 5)},
    },
    "engelberg": {
        "name": "Engelberg, CH",
        "data_source": "openmeteo",
        "openmeteo_id": "46.8205,8.4013",
        "latitude": 46.8205,
        "longitude": 8.4013,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 20), "end": (5, 3)},
    },
    "davos": {
        "name": "Davos, CH",
        "data_source": "openmeteo",
        "openmeteo_id": "46.8043,9.837",
        "latitude": 46.8043,
        "longitude": 9.837,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 20), "end": (4, 8)},
    },
    # Alps -- Austria
    "st_anton": {
        "name": "St. Anton, AT",
        "data_source": "openmeteo",
        "openmeteo_id": "47.1287,10.2643",
        "latitude": 47.1287,
        "longitude": 10.2643,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 1), "end": (4, 19)},
    },
    "kitzbuehel": {
        "name": "Kitzbuhel, AT",
        "data_source": "openmeteo",
        "openmeteo_id": "47.4467,12.3925",
        "latitude": 47.4467,
        "longitude": 12.3925,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 27), "end": (4, 10)},
    },
    "soelden": {
        "name": "Solden, AT",
        "data_source": "openmeteo",
        "openmeteo_id": "46.9655,11.0079",
        "latitude": 46.9655,
        "longitude": 11.0079,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 10), "end": (5, 5)},
    },
    "ischgl": {
        "name": "Ischgl, AT",
        "data_source": "openmeteo",
        "openmeteo_id": "47.0126,10.2913",
        "latitude": 47.0126,
        "longitude": 10.2913,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 25), "end": (5, 1)},
    },
    # Alps -- Italy (western; the Dolomites resorts below override their region)
    "cervinia": {
        "name": "Cervinia, IT",
        "data_source": "openmeteo",
        "openmeteo_id": "45.9365,7.63",
        "latitude": 45.9365,
        "longitude": 7.63,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 10), "end": (5, 1)},
    },
    "sestriere": {
        "name": "Sestriere, IT",
        "data_source": "openmeteo",
        "openmeteo_id": "44.9565,6.879",
        "latitude": 44.9565,
        "longitude": 6.879,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (12, 5), "end": (4, 15)},
    },
    # Alps -- Germany / Slovenia
    "zugspitze": {
        "name": "Zugspitze (Garmisch), DE",
        "data_source": "openmeteo",
        "openmeteo_id": "47.4212,10.9863",
        "latitude": 47.4212,
        "longitude": 10.9863,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (11, 27), "end": (5, 1)},
    },
    "kranjska_gora": {
        "name": "Kranjska Gora, SI",
        "data_source": "openmeteo",
        "openmeteo_id": "46.4846,13.7837",
        "latitude": 46.4846,
        "longitude": 13.7837,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 5), "end": (3, 20)},
    },
    "cortina": {
        "name": "Cortina d'Ampezzo, IT",
        "data_source": "openmeteo",
        "openmeteo_id": "46.5405,12.1357",
        "latitude": 46.5405,
        "longitude": 12.1357,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 15)},
    },
    "val_gardena": {
        "name": "Val Gardena, IT",
        "data_source": "openmeteo",
        "openmeteo_id": "46.556,11.762",
        "latitude": 46.556,
        "longitude": 11.762,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 4), "end": (4, 6)},
    },
    "baqueira_beret": {
        "name": "Baqueira-Beret, ES",
        "data_source": "openmeteo",
        "openmeteo_id": "42.6986,0.9311",
        "latitude": 42.6986,
        "longitude": 0.9311,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 8)},
    },
    "formigal": {
        "name": "Formigal, ES",
        "data_source": "openmeteo",
        "openmeteo_id": "42.7772,-0.3814",
        "latitude": 42.7772,
        "longitude": -0.3814,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 1), "end": (4, 10)},
    },
    "grandvalira": {
        "name": "Grandvalira, AD",
        "data_source": "openmeteo",
        "openmeteo_id": "42.543,1.7333",
        "latitude": 42.543,
        "longitude": 1.7333,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 4), "end": (4, 8)},
    },
    "saint_lary": {
        "name": "Saint-Lary-Soulan, FR",
        "data_source": "openmeteo",
        "openmeteo_id": "42.8129,0.3218",
        "latitude": 42.8129,
        "longitude": 0.3218,
        "verified": True,
        "storm_floor_inches": {24: 4, 72: 8},
        "season_window": {"start": (12, 5), "end": (4, 5)},
    },
    # Scandinavia
    "are": {
        "name": "Are, SE",
        "data_source": "openmeteo",
        "openmeteo_id": "63.399,13.0815",
        "latitude": 63.399,
        "longitude": 13.0815,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 9), "end": (5, 1)},
    },
    "trysil": {
        "name": "Trysil, NO",
        "data_source": "openmeteo",
        "openmeteo_id": "61.2926,12.2827",
        "latitude": 61.2926,
        "longitude": 12.2827,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 1), "end": (4, 20)},
    },
    "hemsedal": {
        "name": "Hemsedal, NO",
        "data_source": "openmeteo",
        "openmeteo_id": "60.8631,8.551",
        "latitude": 60.8631,
        "longitude": 8.551,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 9), "end": (5, 1)},
    },
    "levi": {
        "name": "Levi, FI",
        "data_source": "openmeteo",
        "openmeteo_id": "67.805,24.809",
        "latitude": 67.805,
        "longitude": 24.809,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (11, 1), "end": (5, 5)},
    },
    "ruka": {
        "name": "Ruka, FI",
        "data_source": "openmeteo",
        "openmeteo_id": "66.165,29.1417",
        "latitude": 66.165,
        "longitude": 29.1417,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (11, 1), "end": (5, 3)},
    },
    # Carpathians
    "poiana_brasov": {
        "name": "Poiana Brasov, RO",
        "data_source": "openmeteo",
        "openmeteo_id": "45.5959,25.5559",
        "latitude": 45.5959,
        "longitude": 25.5559,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 16), "end": (3, 31)},
    },
    "jasna": {
        "name": "Jasna, SK",
        "data_source": "openmeteo",
        "openmeteo_id": "48.9634,19.5836",
        "latitude": 48.9634,
        "longitude": 19.5836,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (11, 28), "end": (4, 10)},
    },
    "kasprowy_wierch": {
        "name": "Kasprowy Wierch, PL",
        "data_source": "openmeteo",
        "openmeteo_id": "49.2317,19.9817",
        "latitude": 49.2317,
        "longitude": 19.9817,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 20), "end": (4, 25)},
    },
    # Balkans
    "bansko": {
        "name": "Bansko, BG",
        "data_source": "openmeteo",
        "openmeteo_id": "41.79,23.45",
        "latitude": 41.79,
        "longitude": 23.45,
        "verified": True,
        "storm_floor_inches": {24: 3, 72: 6},
        "season_window": {"start": (12, 15), "end": (4, 10)},
    },
    # Scotland
    "cairngorm": {
        "name": "Cairngorm Mountain, GB",
        "data_source": "openmeteo",
        "openmeteo_id": "57.133,-3.644",
        "latitude": 57.133,
        "longitude": -3.644,
        "verified": True,
        "storm_floor_inches": {24: 2, 72: 4},
        "season_window": {"start": (12, 15), "end": (4, 15)},
    },
    # Asia -- Japan (2026-08-24: roster had zero Japan entries despite it being one
    # of the world's premier snow-quality destinations -- audit finding). New "Asia"
    # region node added in ski/regions.py, "Japan" leaf under it (see region priors
    # below). Coordinates/elevations from each resort's Wikipedia infobox.
    "niseko": {
        "name": "Niseko, JP",
        "data_source": "openmeteo",
        "openmeteo_id": "42.8635,140.6981",
        "latitude": 42.8635,
        "longitude": 140.6981,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 29), "end": (5, 6)},
    },
    "rusutsu": {
        "name": "Rusutsu, JP",
        "data_source": "openmeteo",
        "openmeteo_id": "42.74968,140.90329",
        "latitude": 42.74968,
        "longitude": 140.90329,
        "verified": True,
        "storm_floor_inches": {24: 8, 72: 15},
        "season_window": {"start": (11, 29), "end": (3, 31)},
    },
    "furano": {
        "name": "Furano, JP",
        "data_source": "openmeteo",
        "openmeteo_id": "43.324,142.352",
        "latitude": 43.324,
        "longitude": 142.352,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 29), "end": (5, 6)},
    },
    "hakuba": {
        "name": "Hakuba Happo-one, JP",
        "data_source": "openmeteo",
        "openmeteo_id": "36.702077,137.837133",
        "latitude": 36.702077,
        "longitude": 137.837133,
        "verified": True,
        "storm_floor_inches": {24: 6, 72: 12},
        "season_window": {"start": (11, 30), "end": (5, 1)},
    },
}

# ---------------------------------------------------------------------------
# Percentile -> letter grade
# ---------------------------------------------------------------------------
# Ordered high -> low. A grade is the first tier whose `min_percentile` the
# value meets or exceeds. Keep the list sorted high->low.
#
# Tuned against 37 yrs of Snowbird SWE-gain (see docs/tuning.md): granular at the
# top (A+ is reserved for ~top 5%, e.g. WY2011/2005), single-letter grades, and a
# bottom band where ~14% of years land D/F (a genuinely bad Utah season -- 2015,
# 2018 -- not merely below average). Median season grades B-.
GRADE_THRESHOLDS = [
    (96, "A+"),
    (88, "A"),
    (80, "A-"),
    (70, "B+"),
    (58, "B"),
    (46, "B-"),
    (34, "C+"),
    (24, "C"),
    (16, "C-"),
    (11, "D"),
    (0,  "F"),
]

# The OVERALL score's letter curve. Deliberately separate from GRADE_THRESHOLDS:
# that curve maps raw PERCENTILES (uniform 0-100 by construction), while the
# overall value is a strict power-mean of mixed sub-scores scaled by the cover
# gate, so its distribution sits much lower -- borrowing the percentile curve
# graded a median mountain in a median week C/D. Calibrated empirically (see
# docs/tuning.md "Overall letter curve"): overall values backtested across the
# full 79-mountain roster x ~15 seasons, 3 in-season dates each (n=3494, median
# value 33, p90 74), cutoffs placed at the same cumulative fractions the
# percentile curve targets (A+ ~ top 4%, median ~ B-, D/F ~ bottom 14%).
OVERALL_GRADE_THRESHOLDS = [
    (85, "A+"),   # p96 of backtested overall values
    (71, "A"),    # p88
    (60, "A-"),   # p80
    (50, "B+"),   # p70
    (39, "B"),    # p58
    (30, "B-"),   # p46  (median season-week ~33 -> B-)
    (23, "C+"),   # p34
    (17, "C"),    # p24
    (13, "C-"),   # p16
    (9,  "D"),    # p11
    (0,  "F"),
]

# ---------------------------------------------------------------------------
# Storm alerting (Phase 2) -- kept separate from grading on purpose.
# ---------------------------------------------------------------------------
# Two baselines on purpose (the raw data forces the distinction):
#   * The storm LETTER GRADE ranks a total against past MEANINGFUL-SNOW windows
#     (>= grade_baseline_min_inches). Ranking against every window incl. dry days
#     saturates -- median 24hr snowfall is 0", so any real storm would read ~100th.
#   * The ALERT ranks against ALL windows (so the absolute floor stays the binding
#     constraint) and additionally requires the floor -- a top-percentile dusting
#     in a historically dry micro-window shouldn't page you.
STORM_THRESHOLDS = {
    "windows_hours": [24, 72],
    "min_inches": {24: 8, 72: 15},     # DEFAULT absolute floor (a "good day no matter what")
    "min_percentile": 90,              # AND top-decile of ALL windows
    "grade_baseline_min_inches": 4,    # "counts as a storm" floor for the LETTER grade
}

# The alert floor is not one fixed number -- 6" means different things by climate
# and by year. Two adjustments layer on top of the default above:
#   1. Per mountain: set `storm_floor_inches` in a MOUNTAINS entry (e.g. an East
#      Coast hill would use a much lower floor than Little Cottonwood).
#   2. Per season (year-relative): in a lean year you're hungry for any snow, so
#      the floor drops; in a fat year small storms are routine, so it can rise.
#      Driven by the current season-to-date percentile.
STORM_ALERT_SEASON_SCALING = {
    "lean_below_pct": 35, "lean_factor": 0.6,   # poor season -> lower the bar (8" -> ~4.8")
    "fat_above_pct": 80,  "fat_factor": 1.0,    # great season -> raise it (1.0 = off; tune up to cut powder-year noise)
}

# ---------------------------------------------------------------------------
# Data-quality knobs
# ---------------------------------------------------------------------------
# Fewer than this many usable historical years -> still show the grade, but flag
# it low-confidence rather than hiding it.
LOW_CONFIDENCE_YEARS = 10

# A historical year only counts toward the season-to-date distribution if it has
# at least this fraction of the days present in [day 1 .. today's day-of-season].
# We skip sparse years rather than interpolating -- interpolation fakes signal.
SEASON_COVERAGE_MIN = 0.90

# Which daily quantity to cumulate for the season-to-date grade:
#   "swe_gain"  -- sum of positive daily SWE (WTEQ) increments. Physically the
#                 snow water accumulated so far. PREFERRED: full station record
#                 (Snowbird has SWE back to 1989 but snow depth only from ~2003).
#   "new_snow"  -- sum of derived new_snow_24hr (positive snow-depth change).
#                 Intuitive inches, but shorter history and undercounts settling.
SEASON_METRIC = "swe_gain"

# ---------------------------------------------------------------------------
# Overall mountain score
# ---------------------------------------------------------------------------
# The overall score is a weighted blend of four 0-100 sub-scores:
#   season     -- season-to-date grade (whole winter so far)
#   in_season  -- rolling-30-day "hot month" grade (recent momentum)
#   forecast   -- incoming snow (NEUTRAL 50 when dry; only ever a boost)
#   conditions -- current base depth + weather quality (how it skis right now)
#
# Pick the profile that matches the question you're asking. Weights need not sum
# to 100; they're normalized over whichever sub-scores are available.
# Manual toggles, each matching a decision horizon:
#   weekend -> next few days: what's on the ground + what's imminently incoming
#   month   -> next ~6-8 weeks: base + season quality dominate; day's weather and
#              the 7-day forecast barely inform a 6-week window
#   season  -> the rest of the season: whole-winter quality dominates
# The default is `dynamic`, which auto-blends by how far into the season it is
# (see DYNAMIC_WEIGHTS) -- the three manual toggles are there for when you
# specifically want that lens.
SCORE_PROFILES = {
    "weekend": {"conditions": 40, "forecast": 35, "in_season": 20, "season": 5},
    "month":   {"season": 35, "conditions": 30, "in_season": 25, "forecast": 10},
    "season":  {"season": 55, "in_season": 20, "conditions": 20, "forecast": 5},
}
DEFAULT_PROFILE = "dynamic"

# `dynamic` interpolates between these two weight sets by season progress (0 at
# the season's start, 1 at its end). Early on there's time for the season to play
# out, so season-history and forecast lead; late, it's now-or-never, so current
# conditions lead. Progress is derived from each mountain's own `season_window`,
# so this works unchanged in the Southern Hemisphere or any calendar.
DYNAMIC_WEIGHTS = {
    "start": {"season": 45, "in_season": 20, "forecast": 20, "conditions": 15},
    "end":   {"season": 10, "in_season": 20, "forecast": 15, "conditions": 55},
}

# How hard weak sub-scores drag the overall down. 1.0 = plain average; lower =
# stricter on the worst component (a great season can't hide bad conditions).
# 0.5 makes bad cases bite while leaving good cases ~unchanged.
SCORE_BLEND_EXPONENT = 0.5

# Forecast downside ("thaw") -- a forecast is not only ever good news. Incoming
# rain or a sustained warm spell destroys the base, so it must score BELOW
# neutral rather than dropping out like a benign dry forecast. The index ramps
# 0..1 (see score.thaw_index):
#   rain: 72h liquid rain, no penalty below rain_zero_in, full at rain_full_in.
#         Rain-on-snow is the primary base-killer, so rain alone can reach 1.0.
#         Absolute + season-blind: rain-on-snow is bad in any month.
#   warmth: 72h max temperature, ramping warm_zero_f..warm_full_f, then scaled
#         by warm_weight -- warm+sunny melts slower than rain, so warmth alone
#         caps at half a full penalty. SEASON-TAPERED (warm_taper_by_progress):
#         warmth is only a threat when it's anomalous. A 45F day in January is a
#         genuine melt event on a base you need for months; the same day in April
#         is just spring at a resort whose product IS warm corn. The warmth
#         weight fades to (1 - warm_taper_by_progress) of full by season's end,
#         keeping a residual so an extreme late-season heat wave still bites.
FORECAST_THAW = {
    "rain_zero_in": 0.10,          # <= this much 72h rain: ignored (drizzle/noise)
    "rain_full_in": 1.00,          # this much rain-on-snow = full thaw penalty
    "warm_zero_f": 40,             # 72h max temp at/below this: no warmth penalty
    "warm_full_f": 55,             # sustained warmth this high = max warmth penalty
    "warm_weight": 0.5,            # warmth alone counts at most half of a full thaw
    "warm_taper_by_progress": 0.8, # late season, warmth counts (1 - 0.8*progress)
}

# Recent refreeze ("crust") -- the BACKWARD mirror of thaw, on the conditions
# side. A thaw the forecast already saw coming vanishes from the score the next
# day, exactly when the surface is worst: rain/melt that has since refrozen is
# boilerplate/ice TODAY. This looks at trailing actuals (score.refreeze_index):
#   thaw_happened: recent 72h rain OR warmth (max of the two ramps) -- was there
#       a melt event? warmth here is NOT season-tapered: a refrozen crust skis
#       like a rink in April as much as in January (unlike the forward warmth
#       threat, which spring makes moot).
#   refroze: coldest temp in the last 24h -- froze_zero_f (no real freeze) down
#       to froze_full_f (hard freeze locks the crust in).
#   heal: fresh snow resurfaces the crust, so the penalty decays as the trailing
#       7-day new-snow total rises (this is WHY fresh snow matters here).
# The result multiplies the conditions sub-score down by at most max_penalty.
REFREEZE = {
    "rain_zero_in": 0.10, "rain_full_in": 0.75,   # recent rain that counts as a thaw
    "warm_zero_f": 36,    "warm_full_f": 50,       # recent warmth that counts as a thaw
    "froze_zero_f": 32,   "froze_full_f": 22,      # tmin: 32 = no freeze, 22 = hard freeze
    "heal_zero_in": 2,    "heal_full_in": 10,      # fresh snow that resurfaces the crust
    "max_penalty": 0.40,                            # an icy day caps conditions at 60%
}

# Conditions sub-score -- "how does it ski RIGHT NOW". Blends the RELATIVE base
# signal (percentile vs this mountain's own history: is it at its best?) with
# ABSOLUTE fresh snow and live weather. Absolute base DEPTH is handled solely by
# the multiplicative cover gate (COVER_GATE below) -- it used to sit here too
# (`base_abs`), which triple-counted thin cover (base_rel + base_abs + gate).
CONDITIONS = {
    # weights are renormalized over whichever parts are available
    "mix": {
        "base_rel": 0.40,   # depth percentile vs own history (relative)
        "fresh": 0.35,      # absolute 7-day new snow (the "right now" signal)
        "weather": 0.25,    # live temp/wind/sky (NWS or Open-Meteo)
    },
    "ideal_temp_f": (15, 30),     # full marks in this band
    "temp_warm_zero_f": 48,       # score hits 0 at/above this (slush)
    "temp_cold_floor_f": -5,      # very cold: unpleasant but still skiable
    "temp_cold_score": 45,        # floor score for deep cold
    "wind_zero_mph": 35,          # score hits 0 at/above this
    "weather_mix": {"temp": 0.50, "wind": 0.35, "sky": 0.15},
}

# Absolute base-depth curve: (inches, score) knots, linear between, clamped at
# the ends. Rough industry intuition: <12" marginal cover, ~24" most terrain
# open, 40"+ solid mid-winter, 60"+ everything's buried.
DEPTH_SCORE_CURVE = [(0, 0), (12, 25), (24, 50), (40, 75), (60, 92), (80, 100)]

# Absolute fresh-snow curve over the trailing 7 days: 0" is a groomer week (not
# terrible -> a real baseline, not zero), 6" is a refresh, 12"+ is a powder week.
FRESH_SCORE_CURVE = [(0, 35), (3, 55), (6, 70), (12, 88), (18, 100)]

# The trailing window (days) for the fresh-snow signal.
FRESH_WINDOW_DAYS = 7

# ---------------------------------------------------------------------------
# Absolute Skiability -- the honest "how good is the skiing here, right now"
# ---------------------------------------------------------------------------
# `overall` (score.overall_score) is SELF-RELATIVE: percentiles vs. this
# mountain's own history, so its best-season-ever can outrank an ordinary one.
# `global_score`/`regional_score` (ski.comparable) are a cross-mountain RANK, so
# in a league-wide bad year the "best" hill still ranks ~100th -> A+. Neither
# answers, in absolute terms, "is the skiing actually good here today?".
#
# skiability_score does. It's built from ABSOLUTE inches only -- no percentiles,
# no ranking -- so a number means the same thing at Alta and at a molehill, and
# it governs the headline grade in BOTH directions: bad conditions can't read
# high off a #1 ranking (cap), great conditions can't be buried by a crowded
# leaderboard (floor). Three factors, each a different role:
#
#   base   -- the ENABLER: coverage decides what's open/safe/smooth, but a deep
#             base with no new snow is solid, not epic. Reuses DEPTH_SCORE_CURVE
#             (saturating), contributes up to SKI_BASE_MAX -- so base alone tops
#             out around B-; powder is required to reach the A range.
#   powder -- the DRIVER: recency-weighted fresh + horizon-discounted forecast,
#             on POWDER_SCORE_CURVE (diminishing returns so ~24" is a near-full
#             bump, not infinite). Contributes up to SKI_POWDER_MAX and can push
#             a good-base day to A+.
#   quality-- the PUNISHER: rain/refreeze/thaw and poor weather scale the whole
#             thing down (multiplicative, floored at SKI_QUALITY_FLOOR). Mostly
#             it can only hurt -- an icy or raining day isn't a good day.
SKI_BASE_MAX = 50.0        # max points from settled base depth (the enabler)
SKI_POWDER_MAX = 60.0      # max points from powder (fresh + incoming; the driver)

# Recency/horizon weights folding fresh + forecast into "effective powder inches".
# Snow on the ground this instant is worth most; older fresh has been skied off /
# settled; imminent forecast powder is nearly as good as on the ground and a real
# reason to go (per the "24 inches incoming is a huge driver" intent).
SKI_POWDER_WEIGHTS = {
    "recent": 1.00,    # trailing COMPARABLE_FRESH_WINDOW_DAYS (~72h) of new snow
    "week": 0.40,      # the rest of the trailing-7d total (days ~3-7, older)
    "forecast": 0.85,  # next-72h phase-adjusted expected snowfall (incoming)
}

# Effective-powder inches -> 0-100. Diminishing returns: a refresh matters, a
# big storm matters a lot, but 36"+ is not linearly better than 24" (you can
# only ski so much powder). ~24" lands near the top -> nearly a full letter.
POWDER_SCORE_CURVE = [(0, 0), (3, 22), (6, 38), (12, 62), (18, 80), (24, 90), (36, 100)]

# ---------------------------------------------------------------------------
# Powder recency decay (Phase 5) -- a great storm yesterday != the same storm 10
# days ago, and cold snow keeps far longer than snow that's since seen a thaw.
# ---------------------------------------------------------------------------
# Replaces the old recent(72h)/week(3-7d)/hard-7-day-cliff step for the skiability
# powder input: each day's new snow decays continuously by age (half-life below),
# and the decay ACCELERATES when the pack has seen a recent melt-freeze (the
# refreeze index) -- cold, dry snow is preserved; a thaw skis the old powder off
# and crusts what's left. Contained to the skiability headline; the comparable
# "fresh" input and the conditions "fresh" sub-score keep their fixed windows.
POWDER_DECAY = {
    "half_life_days_cold": 4.0,  # cold, undisturbed powder: half its value in 4 days
    "min_half_life_days": 1.3,   # a full melt-freeze collapses it this fast
    "melt_accel": 1.6,           # how hard refreeze shortens the half-life
    "max_age_days": 12,          # how far back to look (beyond this, negligible)
}

# ---------------------------------------------------------------------------
# Trip Predictor (future-date ranking) -- the SAME exponential decay curve as the
# powder recency decay above, applied to the INVERSE axis.
# ---------------------------------------------------------------------------
# The recency decay weights an OBSERVATION down as it AGES; the trip blend weights
# TODAY'S CONDITIONS down as the trip date RECEDES. Same kernel (score.decay_weight,
# 0.5 ** (x / half_life)), two axes -- x = observation age there, x = lead time here.
#
# TripScore = w * current_comparable_score + (1 - w) * historical_baseline_score,
# with w = decay_weight(lead_days, half_life_days), blended over whichever terms
# are present (ski.trip.blend_trip_score). At lead 0, w = 1 -> the trip score IS
# today's global/regional score (converges to live scoring); months out, w ~ 0 ->
# the ranking leans entirely on history. Half-life 5d: current conditions are ~25%
# of the blend at 10 days out, ~14% at 14 -- the outer edge of real forecast skill.
TRIP_LEAD_DECAY = {
    "half_life_days": 5.0,   # weight on today's conditions halves every 5 lead days
    "max_lead_days": 366,    # how far out the picker/endpoint will predict
}

# The historical baseline aggregates each mountain's conditions over a +/- window
# of the target date's day-of-water-year, across ALL years (ski.trip.climatology).
# Wider = smoother/more years per estimate but blurs the seasonal curve.
TRIP_WINDOW_DAYS = 7

# The baseline is a comparable score (ski.comparable.score_population) just like the
# live global_score, but with ITS OWN weights: for a trip months out you can't catch
# a specific storm, so the persistent PACK signals (typical base depth, cumulative
# season total by that date) lead, and the transient `fresh` window is demoted (not
# dropped -- averaged over decades it still separates a reliably-snowy-in-March
# climate from one that's tapering off). `forecast` has no meaning in a historical
# window and is omitted.
#
# `quality` is the climatological new-snow density proxy (ski.trip.climatology): the
# multi-decade analog of the live density read, from whichever tier a station has --
# measured SWE-gain/depth-gain (Tier 1, SWE-channel stations) or snowfall-weighted
# historical temperature (Tier 2, depth-only ACIS/ECCC/Open-Meteo networks). It
# carries real weight (0.20, slightly above the live global 0.16) because by mid/late
# winter every serious climate is "deep enough" -- base and season totals saturate and
# stop separating anyone, so density is the signal that actually tells a
# reliably-cold-and-dry mountain from a maritime cement factory. A station with
# NEITHER tier (no SWE channel and no stored temperature) has no density read and
# renormalizes it out, so it only ever helps rank the stations that CAN judge it.
# Weights need not sum to 1 -- score_population renormalizes over whatever's present;
# the ratios are what matter.
# `vertical`/`acreage`/`difficulty` (2026-07-22): the same static mountain-character
# facts as GLOBAL_SCORE_WEIGHTS (see config.TERRAIN_STATS) -- a mountain's inherent
# size/challenge doesn't depend on the trip date any more than it depends on today's
# weather, so it carries the SAME kind of weight here as on the live board (~0.15
# combined, on par with quality/preservation/consistency together). base/season/fresh
# trimmed slightly to make room; quality/preservation/consistency (already validated
# against real climatology this session) are untouched.
# Renormalized to sum exactly 1.0 (2026-07-22 validation Phase 0). PROPORTIONAL,
# so ratios are preserved and comparable._blend renormalizes regardless. Verified
# on the Feb-14 board: max score delta 0.009 / mean 0.003 (4-decimal rounding
# only), ZERO rank changes, top-20 identical. Done so the numbers read as the
# percentages people assume they are.
# EMPIRICALLY REFIT 2026-07-22 (validation Phase 2B). Fitted on a point-in-time
# backtest of 4 Februaries (2021-24) against a QUALITY-AWARE realised-conditions
# outcome, held out on 2025-26: out-of-sample Spearman +0.689 vs +0.569 for the
# previous hand-set weights (gain +0.121, in/out gap +0.082 -- not overfit).
#
# What the data changed, and the one real surprise: the model's best way to encode
# snow QUALITY turned out to be `preservation` (0.096 -> 0.217), not the
# density-based `quality` component (0.192 -> 0.007). Both are quality signals;
# measured against how weeks actually skied, how well the pack HOLDS beat how
# light the snow FELL. Ablation at these weights: base +0.082, preservation
# +0.049, season +0.039 carry essentially all the skill.
#
# NOTHING WAS DELETED. The near-zero components are kept rather than pruned:
# (a) numerically it makes no difference at these weights, (b) terrain character
# (acreage/difficulty/vertical, still 0.116 combined) encodes an explicit product
# requirement -- a bigger, more challenging mountain should outrank a small
# neighbour on equal snow -- which a snow-derived outcome is structurally
# incapable of evaluating either way, so pruning it on this evidence would be a
# category error, and (c) keeping them preserves the option to re-weight.
#
# NOT refit: GLOBAL_SCORE_WEIGHTS (the live board) was never backtested here.
#
# TERRAIN RESTORED + PROMOTED 2026-07-27 (product decision, validated for SAFETY).
# The Phase 2B refit above collapsed vertical (0.048 -> 0.0073) and difficulty
# (0.058 -> 0.0291) because it fit terrain against a SNOW-derived outcome that, by
# its own admission (note (b) above), is structurally incapable of judging terrain
# either way. That silently overrode the explicit product rule stated at
# TERRAIN_STATS / GLOBAL_SCORE_WEIGHTS ("a legendary big mountain should outrank a
# smaller neighbour on equal snow"). Terrain is restored here as a LARGE product
# weight, deliberately EXEMPT from the snow backtest (user intent, 2026-07-27:
# terrain is a large factor, not a tiebreak). GLOBAL_SCORE_WEIGHTS carries the same
# 0.22 block so the live and trip boards agree.
#   - snow signals keep their VALIDATED Phase-2B proportions exactly, scaled to 0.78.
#     base/season/preservation each carry independent skill per the ablation, so they
#     are NOT merged or gutted -- tested: actively de-duping base+season cost -0.010
#     pooled rho, confirming season is not pure redundancy.
#   - a 0.22 terrain block (vertical / difficulty / acreage = 0.077 / 0.077 / 0.066),
#     re-weighted so vertical + steepness lead, not acreage.
#
# WHY 0.22 AND NOT HIGHER -- the REGIONAL cliff (the finding that set this number).
# Swept terrain 0.16..0.30 (6x Feb-14, scripts/backtest_trip.py). Pooled rho barely
# moves (+0.698 -> +0.687) and SNOW-ONLY rho (terrain zeroed) holds at +0.692 the
# whole way -- but per-REGION rho falls off a cliff at ~0.28: Eastern Canada +0.679
# -> -0.015 (within-region order goes RANDOM), Pacific Northwest and Tahoe roughly
# halve, 2-3 regions drop below +0.10. Cause: in maritime, uniformly-small-hill
# regions the mountains barely differ in terrain, so a heavy static terrain weight
# just drowns the snow signal that actually separates them week to week -- and
# regional_score is a live surface (the card's "#3 of 8 in <region> to ski right
# now"). The Jackson-passes-Targhee flip ALSO first occurs at 0.28, i.e. you cannot
# flip that pair without triggering the collapse. So 0.22 is the chosen ceiling:
# terrain is a large ~quarter of the score, EVERY region stays predictive (Eastern
# Canada +0.578), pooled +0.696. Effect: Jackson rises #13 -> #8 and Grand Targhee
# holds #4 -- close, but Targhee's real ~30% snowfall edge (on-mountain station)
# keeps it ahead, which is correct: overriding it would mean randomising 3 regions.
# Every mountain's season total counts from this day of its water year, for both the
# trip ranking and the live board. Counting from each mountain's own season_window start
# handed an earlier listed opening a head start that lasted for months: on Dec 1, Alta
# read 3" from its Dec 1 start and Wolf Creek 55" from Nov 1. Live backtest, 7 seasons,
# against listed starts: rank correlation +0.053 for Nov 15-Dec 1, fading to +0.004 by
# April, flat in the Southern Hemisphere. A station silent before its listed start (Whistler)
# undercounts early snow here; the season grade keeps the mountain's own start for that.
SEASON_TOTAL_START_DOWY = 1
TRIP_BASELINE_WEIGHTS = {
    "base": 0.2990, "season": 0.2790,
    "preservation": 0.1916,
    "vertical": 0.077, "difficulty": 0.077, "acreage": 0.066,
    "quality": 0.0060, "fresh": 0.0033,
    "consistency": 0.0011,
}

# Consistency (Phase: "what skiers want" #frequency/reliability) -- feast-or-famine.
# Skiers value a place that RELIABLY delivers, not one that's epic one year and bare the
# next (the Sierra's knock; Steenburgh's point that Alta's crown is frequency, not just
# low density). Measured as the inter-year coefficient of variation of season-to-date at
# each day-of-water-year -- low CV = reliable. Crucially it's built on the cumulative
# SEASON aggregate, which compares fairly across our mixed roster; a daily powder-day
# frequency does NOT (ERA5/Open-Meteo smooths daily peaks to ~half a point station's, so
# it would bury all 54 reanalysis resorts -- verified, e.g. Val Thorens max daily 20" vs
# Palisades 66"). Needs enough years to mean anything.
CONSISTENCY_MIN_YEARS = 8

# ---------------------------------------------------------------------------
# Regional density & preservation priors (research-grounded)
# ---------------------------------------------------------------------------
# Automated station density math is noisy in confirmable ways: CDEC's SWE sensor
# quantizes in coarse ~0.12" steps (zero-inflating the water fraction -> snow reads
# far too light, e.g. Mammoth), and SNOTEL depth settles within the 24h window (snow
# reads too heavy). So each station's MEASURED climatological water fraction is shrunk
# toward a regional prior taken from the literature, by a trust weight set per network.
#
# Priors are new-snow water fraction (= 1 / snow-to-liquid ratio). Sources:
#   Baxter et al. 2005 (BAMS/Wea.Forecasting), 30-yr SLR climatology, 7760 stations:
#     Rockies CO/WY/MT SLR 15-18; Wasatch (SLC) 14.2; West Coast (Cascades/Sierra)
#     "abruptly 9-11".  Judson & Doesken 2000: Rockies lightest, Cascades & Sierra
#     denser, Olympics heaviest (~250 kg/m3).  Steenburgh 2008: Alta ~8.4% water.
#   International extrapolated from analogous climate + first-hand consensus (interior
#   BC/Alberta "champagne", cold-dry Scandinavia; maritime NZ/Australia/coastal wet).
#   Japan (added 2026-08-24 with the first Japan entries) is the same extrapolated-
#   International case, not a Baxter-caliber peer-reviewed number: no BAMS-style SLR
#   climatology for Japan was found. Multiple independent sources (Cambridge/Annals-
#   of-Glaciology SNOWPACK-Hokkaido modeling; JMA-cited synoptic explainers of the
#   Japan-Sea Polar air-mass Convergence Zone) converge on new-snow water content of
#   roughly 4-8% for Hokkaido's Japan-Sea-facing resorts (Niseko/Rusutsu cited nearer
#   6-8%, interior Furano nearer 4-5%) -- the mechanism is Siberian continental air,
#   deeply subzero (-8 to -21C) even after crossing the Sea of Japan, so the moisture
#   it picks up falls as small, dry crystals rather than the near-freezing maritime
#   snow of a Pacific-coast climate. Set just below Colorado (the lightest literature-
#   grounded prior) to reflect that first-hand/travel-press consensus without
#   overriding an actual peer-reviewed number.
# These are REGIONAL MEANS -- within-region detail comes from the measured read (that's
# why good-data networks keep real trust), so two Utah resorts can still differ.
REGION_DENSITY_PRIOR = {          # water fraction; lower = lighter/drier = better
    "Japan":             0.065,
    "Colorado":          0.068,
    "Northern Rockies":  0.070,
    "Alberta":           0.072,
    "Northern Europe":   0.075,
    "Utah":              0.076,
    "British Columbia":  0.085,
    "Eastern Canada":    0.085,
    "Northeast":         0.090,
    "Southern Europe":   0.090,
    "South America":     0.092,
    "Tahoe & Sierra":    0.105,
    "Pacific Northwest": 0.105,
    "New Zealand":       0.105,
    "Australia":         0.110,
}

# How much to trust a network's MEASURED density vs. the regional prior (0 = pure
# prior, 1 = pure measurement). "Balanced": good-data networks keep real within-region
# signal; known-broken CDEC and depth-less BC-SWS fall to pure prior (this subsumes
# "drop CDEC from Tier-1"). Tier-2 temperature networks are slightly more trusted than
# SNOTEL because the temperature->density path has no settling/quantization artifact.
DENSITY_SOURCE_TRUST = {
    "snotel": 0.3,     # real SWE+depth, but same-day depth SETTLING biases the ratio
                       # heavy in a large, confirmable way (Alta measured ~0.15 wf vs
                       # literature ~0.084) -- so lean mostly on the grounded prior.
    "cdec":   0.0,     # coarse SWE quantization -> ratio unusable; pure prior
    "bcsws":  0.0,     # SWE only, no depth channel -> no Tier-1 read; pure prior
    "acis":   0.6,     # Tier-2 temperature
    "eccc":   0.6,     # Tier-2 temperature
    "openmeteo": 0.6,  # Tier-2 temperature
}
DENSITY_TRUST_DEFAULT = 0.5

# Preservation (Phase: "what skiers want" beyond fresh density) -- how well the pack
# HOLDS between storms, since powder days are <~20% of a season (ZRankings). The
# dominant, measurable driver is midwinter melt exposure: a snowpack that repeatedly
# warms above freezing gets crusty/wet regardless of how the snow first fell. Where a
# station has temperature (Tier-2 networks), preservation is measured from the
# climatological fraction of season days above PRESERVATION_WARM_F; elsewhere it falls
# to a regional prior. Aspect and elevation (the other ZRankings factors) aren't in the
# per-mountain data yet -- flagged for a future pass. Scores are 0-100, higher = better.
PRESERVATION_WARM_F = 32.0        # a day's mean temp above this = melt/rain exposure
PRESERVATION_WARM_PENALTY = 1.3   # warm-day fraction -> score via 100*(1 - penalty*frac)
PRESERVATION_FLOOR = 25.0
# Japan (added 2026-08-24): the same Siberian-continental-cold-air mechanism that
# keeps the snow dry (see REGION_DENSITY_PRIOR) also suppresses midwinter melt --
# multiple sources describe December-February as "near-perfect reliability" with
# consistent deep-subzero temps and few rain events, the opposite of a Pacific-
# coast maritime pattern (PNW/NZ/Australia below). Set below the continental-
# Rockies/Alberta tier because the moisture source is still maritime (Sea of
# Japan) and brief midwinter warm spells are documented; Southern-Europe-ish
# rather than best-in-class. First-hand/travel-press consensus, not a measured
# per-mountain read (same "extrapolated" caveat as the density prior above) --
# a single blended value across Hokkaido (Niseko/Rusutsu/Furano, very consistent)
# and Honshu (Hakuba, further south/lower latitude, more variable) entries.
REGION_PRESERVATION_PRIOR = {     # 0-100; continental/high/cold preserve, maritime melt
    "Colorado":          90,
    "Northern Rockies":  88,
    "Alberta":           88,
    "Utah":              85,
    "Northern Europe":   82,
    "Japan":             78,
    "Southern Europe":   78,
    "British Columbia":  72,
    "South America":     72,
    "Eastern Canada":    70,
    "Tahoe & Sierra":    60,
    "Pacific Northwest": 58,
    "New Zealand":       55,
    "Northeast":         55,
    "Australia":         45,
}
# Same per-network trust idea as density: only temperature networks can MEASURE melt
# exposure; SWE/no-temp networks use the regional preservation prior outright.
PRESERVATION_SOURCE_TRUST = {
    "acis":   0.6, "eccc": 0.6, "openmeteo": 0.6,
    "snotel": 0.0, "cdec": 0.0, "bcsws": 0.0,
}
PRESERVATION_TRUST_DEFAULT = 0.0

# NOTE: "right-side-up" storm structure (denser snow first, lighter on top = flotation;
# Steenburgh's hero snow) was prototyped as a climatological intra-storm temperature
# trend but REJECTED on evidence: the daily-resolution temp-change proxy is confounded
# by frontal warming (it flagged interior-BC champagne-powder resorts as the WORST) and
# skewed systematically positive (+1.5 mean), handing temperature networks an unfair
# edge over the US-West SWE stations. Aspect and elevation are likewise out -- aspect
# isn't in the data (a resort spans all aspects) and resort lat/lon reference
# inconsistent points (valley town vs summit) so elevation-from-coordinates is noise.
# All three stay documented-but-unbuilt; the temperature-based density and preservation
# signals already capture the reliably-measurable part of "what skiers want".

# Quality multiplier on (base + powder). Weather shaves up to (1 - weather_span);
# refreeze (icy crust) and thaw (incoming rain/warmth) each apply their own
# penalty. Floored so even a raining day keeps a sortable, non-zero number.
SKI_QUALITY = {
    "weather_span": 0.25,     # weather_q=0 -> ×0.75, weather_q=100 -> ×1.0
    "refreeze_penalty": 0.35, # full refrozen crust -> ×0.65
    "thaw_penalty": 0.30,     # full incoming thaw  -> ×0.70
    "wind_penalty": 0.25,     # fully wind-hammered fresh snow -> ×0.75 (Phase 3)
    # Lowered 0.35 -> 0.22 in Phase 4: with density + wind now stacking onto crust
    # + thaw + weather, a genuinely awful day (deep base, big totals, but rained-on,
    # refrozen, and wind-scoured) SHOULD be able to grade down into D/F instead of
    # being propped up at C by a floor tuned when quality could barely move. Still
    # non-zero so off-days stay sortable. Re-tune thresholds after this (Phase 6).
    "floor": 0.22,
}

# ---------------------------------------------------------------------------
# Wind loading / scour (Phase 3) -- sustained wind strips or slabs fresh snow
# ---------------------------------------------------------------------------
# Magnitude-only for now (direction -> aspect is deferred with B7): sustained
# wind takes soft new snow and either scours it off the exposed slopes or packs
# it into wind slab, so a big storm can ski far worse than its totals suggest.
# The signal is the SUSTAINED recent wind (a high hourly quantile over the last
# 72h, not a single gust), fetched from Open-Meteo hourly for every mountain via
# the same recent-conditions path density uses.
WIND = {
    "sustained_quantile": 0.9,  # which hourly-wind quantile counts as "sustained"
    "calm_mph": 12.0,           # at/below -> no scour (0 severity)
    "gale_mph": 38.0,           # at/above -> full severity (1.0)
    # Wind mostly matters when there's loose new snow to move. With fresh snow the
    # penalty is full; with none it still applies at `no_fresh_weight` (wind can
    # still scour/harden an old surface on exposed terrain, just less dramatically).
    "fresh_gate_zero_in": 0.0,
    "fresh_gate_full_in": 6.0,
    "no_fresh_weight": 0.35,
}

# ---------------------------------------------------------------------------
# Snow Quality Score (0-100) -- explainable skiability signal (Phase 0 scaffold)
# ---------------------------------------------------------------------------
# One named, debuggable number for how good the SURFACE is (as opposed to how
# MUCH snow there is). Higher = better. Built from component sub-scores, each
# 0-100, blended over whichever are AVAILABLE -- a missing component renormalizes
# out rather than counting as zero, the same convention as score.conditions_score
# / score.overall_score. `density` and `wind` are supplied now (Phases 2/3 shipped)
# from pipeline.mountain_scorecard.
#
# LOAD-BEARING (Phase 4 shipped): this number is surfaced on the card AND fed into
# the live comparable leaderboard as its `quality` input (weight 0.1357 in
# GLOBAL_SCORE_WEIGHTS). CONFIRMED SEPARATE from the skiability headline (verified
# 2026-08-24): skiability_score computes its own quality_factor from SKI_QUALITY,
# never reads this dict or snow_quality.value. Changing these weights moves the
# live/regional RANK, not the skiability grade shown on the card.
#
# RE-WEIGHTED 2026-08-24, evidence-proportionate (scripts/backtest_live.py, the
# live board's first-ever backtest -- see that module's docstring for what can/
# can't be reconstructed from stored history; wind and thaw's forward-forecast
# component are NOT testable, so untouched by evidence, only by renormalization
# below). Point-in-time reconstruction of density+crust ALONE (6x Feb-14,
# 2021-2026) scored against realized outcome:
#   density-alone rho = -0.247 (n=136)  -- negatively correlated with real weeks
#   crust-alone   rho = -0.043 (n=221)  -- weakly negative, far milder than density
#   quality (both blended) rho = +0.024 (n=299) -- consistent with the above: noise
# This INDEPENDENTLY CONFIRMS the Trip Predictor's Phase 2B refit (a separate
# backtest, separate dataset): density collapsed 0.192->0.007 there when actually
# measured against realized conditions, while preservation (the crust/thaw family)
# was the strongest quality-type signal (0.217). Two different backtests, same
# conclusion on density.
#
# density cut to 25% of its old weight (0.28->0.07, proportionate to the -0.247
# finding); crust cut to 70% (0.20->0.14, proportionate to the much milder -0.043).
# The freed 0.27 is NOT hand-picked toward wind/thaw/warmth -- none of the three
# has direct backtest evidence here (wind: unarchived, can never be tested; thaw:
# forward-forecast-shaped, can't be reconstructed from history either; warmth:
# needs live wind/sky, no partial proxy attempted) -- so it's redistributed
# PROPORTIONALLY, preserving their existing relative weights rather than betting on
# an untested favorite. Verified: live-board backtest pooled rho +0.663 either way
# (zeroing quality entirely moves it to +0.666, doubling it to +0.640) -- this
# reweight is a bounded, principled shrink of what's shown NOT to work, not a
# rescue of `quality`'s overall contribution, which stays modest either way.
SNOW_QUALITY_WEIGHTS = {
    "density": 0.07,   # SWE:depth -- shrunk hard, backtested negative (see above)
    "wind":    0.3342, # loading / scour of fresh snow -- untested, scaled up only
    "crust":   0.14,   # refrozen melt crust -- shrunk, backtested weakly negative
    "thaw":    0.2735, # incoming rain/warmth -- untested (forward-looking), scaled up only
    "warmth":  0.1823, # live weather comfort -- untested, scaled up only
}

# ---------------------------------------------------------------------------
# New-snow density (Phase 2) -- "12 inches of blower vs. 12 inches of cement"
# ---------------------------------------------------------------------------
# The density of the RECENT storm's snow (water fraction = SWE gain / depth gain),
# the single clearest quality lever: light, dry snow skis far better than dense,
# wet snow of the same depth. Absolute, not relative -- heavy snow skis heavy at
# every mountain (user decision, 2026-07-17). Two tiers feed one ratio:
#   Tier 1 (measured): SWE-gain / depth-gain from stored obs, where BOTH SWE and
#     depth exist -- the 36 SNOTEL stations + Mammoth (verified 2026-07-17).
#   Tier 2 (derived):  a snowfall-weighted recent temperature, mapped to a ratio
#     via DENSITY_FROM_TEMP, for everyone else (ACIS/ECCC/BCSWS/Open-Meteo). Uses
#     only fields already fetched (snowfall + temperature_2m) -- no unit-ambiguous
#     precip math, no new API params.
# The ratio then maps to (a) a 0-100 quality sub-score for SNOW_QUALITY_WEIGHTS
# and (b) a gentle multiplier on recent powder inches (a dense inch counts for
# less), which is the only place density moves a GRADE in Phase 2 -- via
# score.effective_powder_in -> skiability. Density does NOT enter the comparable
# leaderboard until Phase 4. See docs/snow-quality-plan.md.

# Minimum recent new snow (inches) before a density reading is trusted; below it
# there's too little accumulation to tell light from heavy, so density -> None
# (the component drops out, neutral, rather than reading noise as a verdict).
DENSITY_MIN_SNOW_IN = 2.0

# ---------------------------------------------------------------------------
# Buried rain/melt crust persistence (Phase 5b) -- SNOTEL/pillow stations only
# ---------------------------------------------------------------------------
# The trailing refreeze index only sees the last 72h, but a mid-season rain-on-snow
# event leaves an ice layer that keeps skiing firm for WEEKS until enough snow
# buries it deeply. We can detect the event from the stored pillow record without
# any temperature: rain (or strong melt) ADDS WATER WITHOUT ADDING HEIGHT, so a day
# whose SWE jumps while depth stays flat or drops is a rain/melt pulse, not a
# snowfall (snow raises both). The crust then fades as new snow accumulates on top.
#
# LIMITATION (why it's pillow-only): needs BOTH swe and depth -- the 36 SNOTEL +
# Mammoth. ACIS/ECCC/BC-SWS/Open-Meteo lack one channel, so buried_crust_index
# returns None there (unknown, not zero) and those mountains rely on the trailing
# refreeze signal alone. No temperature means this is inferential -- deliberately
# conservative thresholds, and it only touches the skiability headline + quality +
# commentary, never the self-relative overall score.
CRUST_MEMORY = {
    "lookback_days": 40,       # how far back a buried crust still matters
    "rain_swe_in": 0.4,        # SWE rise (in) on a flat/dropping-depth day = a pulse
    "rain_swe_full_in": 1.2,   # SWE rise for a full-severity crust
    "depth_flat_in": 1.0,      # depth rose <= this on the pulse day -> not snowfall
    "bury_zero_in": 2.0,       # new snow since the pulse below this -> crust exposed
    "bury_full_in": 24.0,      # new snow since above this -> crust deeply buried
}

# Snowfall-weighted recent air temperature (F) -> new-snow water fraction (Tier 2).
# The classic snow-to-liquid relationship: very cold snow is fluffy (~5% water,
# ~20:1), snow near freezing is dense/wet (~14-20%, ~5-7:1). Clamped at both ends.
DENSITY_FROM_TEMP = [(10, 0.05), (20, 0.075), (28, 0.11), (32, 0.14), (36, 0.20)]

# New-snow water fraction -> 0-100 density QUALITY (higher = lighter = better).
# ~5-7% is blower/champagne (top marks); ~10% is a normal storm; ~13%+ is heavy;
# ~20%+ is Sierra cement / rain-tinged. Absolute cutoffs by what the number means.
DENSITY_SCORE_CURVE = [
    (0.04, 100), (0.07, 92), (0.10, 76), (0.13, 54),
    (0.17, 32), (0.22, 14), (0.30, 5),
]

# New-snow water fraction -> multiplier on RECENT powder inches (score.
# effective_powder_in). Deliberately gentle -- density shades how much a fresh
# inch is worth, it doesn't erase it: light snow gets full credit (1.0), classic
# cement (~20%) counts for ~0.7 of its depth. Floored so it never zeroes out real
# accumulation. A heavy foot still beats a dry inch.
DENSITY_POWDER_FACTOR = [
    (0.07, 1.00), (0.10, 0.96), (0.13, 0.88), (0.17, 0.78), (0.22, 0.68),
    (0.30, 0.55),   # rain-saturated slush; clamps at the floor below
]
DENSITY_POWDER_FLOOR = 0.62

# Absolute skiability value (0-100) -> letter. Unlike GRADE_THRESHOLDS (uniform
# percentiles) this scores a real inches-based quantity, so the cutoffs are
# placed by what the number MEANS, then sanity-checked against the live roster's
# distribution (see docs/tuning.md): A+ is a deep base + a real storm in good
# weather; a deep-base-no-fresh day sits ~B-; a thin or raining day falls to D/F.
SKIABILITY_GRADE_THRESHOLDS = [
    (86, "A+"),
    (76, "A"),
    (67, "A-"),
    (58, "B+"),
    (49, "B"),
    (41, "B-"),
    (33, "C+"),
    (25, "C"),
    (18, "C-"),
    (11, "D"),
    (0,  "F"),
]

# ---------------------------------------------------------------------------
# Cover gate -- skiability is multiplicative, not additive
# ---------------------------------------------------------------------------
# The overall score is scaled by a factor derived from ABSOLUTE snow cover:
#   factor = floor + (1 - floor) * depth_score(effective_depth) / 100
# A percentile blend alone lets an 8" base at its 90th percentile outrank a 50"
# base at its 50th; the gate encodes "thin cover caps the day no matter how good
# a year the hill is having". Stations without a depth sensor fall back to a
# settled-depth proxy (see pipeline.settled_cover_depth) so they can't dodge the
# gate by simply not reporting depth.
#
# The ratios are STOCK conversions -- they turn a current reading into "how much
# settled snow is on the ground right now". They were once applied to the
# season-to-date TOTAL, which is a flow that never decays: in July that told the
# gate Alta had 100" of base off 33" of accumulated water, and the gate opened
# all the way for a bare mountain. Apply them to current readings only.
COVER_GATE = {
    "floor": 0.35,                  # multiplier when there is zero cover
    "snowfall_settle_ratio": 0.30,  # trailing 30d snowfall -> settled-depth proxy
    "swe_to_depth_ratio": 3.0,      # current SWE -> settled depth (~33% density)
}

# Cumulative SEASON-TO-DATE SWE -> fresh SNOWFALL inches (NOT settled depth). The
# season component compares "how many inches have fallen this season" across the
# roster, but the two networks measure it on different scales: reported-snowfall
# stations (ACIS/ECCC/Open-Meteo) sum actual FRESH snowfall, while SWE stations
# (SNOTEL/CDEC/BC-SWS) accumulate WATER. Converting cumulative SWE with the settled
# swe_to_depth_ratio (3.0) understated SWE stations ~3-4x versus snowfall stations --
# e.g. Alta read a 53" mid-Feb season vs a true ~195" of snowfall, burying all of
# Utah/Colorado/Tahoe/the Rockies. Cumulative fresh snow falls at ~10:1, so that is
# the right ratio to put both networks on one "inches of snow that fell" scale. This
# is deliberately a single climate-neutral ratio: quantity is quantity (the Cascades
# genuinely get more inches), and the density/preservation QUALITY axes -- not this
# ratio -- are what dock heavy maritime snow. See ski.trip.climatology and
# pipeline.season_snow_equivalent_in.
SEASON_SWE_TO_SNOWFALL_RATIO = 10.0

# ---------------------------------------------------------------------------
# Station-siting calibration -- when the weather station isn't ON the mountain
# ---------------------------------------------------------------------------
# Many resorts' data stations are proxies: Jackson Hole reads Phillips Bench (a
# lower bench site), Stowe a valley COOP in Jeffersonville, Killington a station
# in Chittenden (now Rutland). A valley/bench site systematically under-catches what the ski
# terrain actually receives, so those mountains rank as if they got less snow
# than they do. Measured against each resort's published average annual snowfall
# (2026-07-22 audit): well-sited stations read ~1.0x published (Grand Targhee
# 1.00, Snowbird 1.04, Kirkwood 1.10) while proxies read far under (Jackson Hole
# 1.57x, Big Sky 1.57x, Stowe 2.27x, Killington 3.13x under).
#
# The WORKAROUND: a per-mountain calibration factor = published annual snowfall
# (SNOWFALL_NORMALS, researched independent-aggregator-first) / the station's own
# measured median annual snowfall -- the same external-reference-corrects-known-
# bias pattern as REGION_DENSITY_PRIOR. Guardrails, because resort marketing
# numbers are known to inflate:
#   trust    -- how far toward the published figure to correct (shrink toward
#               1.0, like DENSITY_SOURCE_TRUST): factor = 1 + trust*(ratio - 1).
#   clamp    -- hard bounds so neither a pathological published number nor a
#               broken station read can swing a ranking more than ~2.5x.
#   min_years -- station history needed before its measured annual mean is
#               trusted enough to calibrate against at all.
#
# Applied ONLY to the cross-mountain RANKING quantity inputs (comparable abs_
# base/fresh/season + the trip climatology's base/fresh/season) -- NEVER to the
# absolute skiability headline, cover gate, or in-season gate: those answer "is
# there actually snow at the station right now" and must stay the station's
# honest, uncalibrated read. Quality/preservation/consistency are intensive or
# scale-invariant signals and need no correction.
SITING_CALIBRATION = {
    "trust": 0.8,
    "clamp_lo": 0.75,
    "clamp_hi": 2.5,
    "min_years": 5,
}

# Published average annual snowfall (inches) per resort -- the calibration
# reference. Researched 2026-07-22, independent aggregators preferred over
# resort marketing (ZRankings/OnTheSnow/bestsnow.net first). Filled by the
# snowfall-normals research pass; a missing key -> factor 1.0 (no correction).
SNOWFALL_NORMALS: dict[str, float] = {
    "alpe_dhuez": 175,  # OnTheSnow 445cm
    "alta": 517,  # ZRankings true snow
    "alyeska": 488,  # ZRankings true snow (resort 650)
    "arapahoe_basin": 314,  # ZRankings
    "aspen": 283,  # OnTheSnow
    "bachelor": 383,  # ZRankings true snow (resort 462)
    "baker": 651,  # ZRankings true snow
    "bansko": 62,  # PowderDays 158cm at 2560m
    "baqueira_beret": 199,  # PowderDays 10yr 506cm
    "big_sky": 286,  # ZRankings true snow (resort 400+)
    "big_white": 231,  # OnTheSnow
    "yellowstone_club": 286,  # same Lone Mountain station as big_sky -> same calibration
    "blue_mountain": 91,  # OnTheSnow
    "bogus_basin": 250,  # resort figure only
    "breckenridge": 282,  # ZRankings
    "brian_head": 356,  # NWS mean 355.9
    "bridger_bowl": 303,  # ZRankings true snow
    "brighton": 504,  # ZRankings/aggregators
    "cardrona": 114,  # Wikipedia 2.9m
    "cerro_catedral": 186,  # SnowBrains 15yr mid-mtn
    "cervinia": 208,  # OnTheSnow 529cm
    "chamonix": 197,  # 500cm at altitude
    "copper": 243,  # OnTheSnow
    "coronet_peak": 78,  # OnTheSnow 197cm
    "cortina": 117,  # OnTheSnow 297cm
    "crystal_mtn": 413,  # ZRankings true snow
    "davos": 160,  # OnTheSnow 406cm
    "deer_valley": 275,  # ZRankings
    "engelberg": 224,  # OnTheSnow 569cm
    "falls_creek": 158,  # resort 4m only source
    "fernie": 345,  # Wikipedia 875cm
    "furano": 220,  # JapowDB JMA Furano stn 27yr avg (1999-2026), 5.6m; valley station, under-reads mountain
    "grand_targhee": 466,  # ZRankings true snow
    "grandvalira": 171,  # PowderDays 435cm
    "hakuba": 234,  # JapowDB JMA Hakuba stn (703m, near base) 27yr avg, 5.9m
    "heavenly": 321,  # ZRankings true snow
    "hood_meadows": 452,  # ZRankings true snow
    "hunter": 120,  # Wikipedia/resort
    "ischgl": 93,  # OnTheSnow 236cm, likely base-level
    "jackson_hole": 368,  # ZRankings true snow (resort 459)
    "jasna": 132,  # OnTheSnow 335cm
    "june_mountain": 226,  # OnTheSnow
    "kasprowy_wierch": 80,  # OnTheSnow 204cm
    "keystone": 208,  # OnTheSnow
    "kicking_horse": 253,  # ZRankings true snow
    "killington": 240,  # ZRankings/bestsnow.net
    "kirkwood": 459,  # ZRankings true snow
    "kitzbuehel": 95,  # OnTheSnow 242cm
    "la_plagne": 201,  # OnTheSnow 510cm
    "lake_louise": 171,  # ZRankings true snow
    "las_lenas": 247,  # long-term base-area avg
    "mammoth": 354,  # ZRankings true snow
    "marmot_basin": 122,  # OnTheSnow
    "mont_sainte_anne": 187,  # resort 475cm
    "mont_tremblant": 165,  # OnTheSnow
    "mt_buller": 46,  # OnTheSnow
    "mt_hotham": 118,  # resort 3m only source
    "mt_hutt": 144,  # Wikipedia 3.67m
    "mt_rose": 350,  # Wikipedia/resort
    "nakiska": 95,  # OnTheSnow
    "nevados_de_chillan": 272,  # SnowBrains 15yr mid-mtn
    "niseko": 380,  # JapowDB JMA Kutchan stn 27yr avg (1999-2026), 9.7m; valley station -- resort marketing quotes 14-15m higher up the mountain, not used (same marketing-inflation guardrail as elsewhere in this table)
    "norquay": 118,  # Wikipedia 300cm
    "palisades_tahoe": 400,  # ZRankings true snow
    "park_city": 288,  # ZRankings true snow (resort 355)
    "perisher": 73,  # OnTheSnow
    "portillo": 254,  # 1970-2007 avg
    "powder_mtn": 350,  # ZRankings-cited
    "red_mountain": 300,  # Wikipedia 750cm
    "revelstoke": 410,  # Wikipedia 10.5m
    "rusutsu": 313,  # JapowDB JMA Kimobetsu stn 27yr avg (1999-2026), 8.0m
    "saint_lary": 149,  # OnTheSnow 377cm
    "schweitzer": 284,  # ZRankings true snow
    "sestriere": 93,  # OnTheSnow 237cm
    "silver_star": 157,  # OnTheSnow
    "snowbird": 500,  # ZRankings true snow
    "soelden": 218,  # OnTheSnow 554cm
    "solitude": 437,  # ZRankings true snow
    "st_anton": 150,  # OnTheSnow 380cm
    "st_moritz": 112,  # OnTheSnow Corviglia 285cm
    "steamboat": 368,  # ZRankings
    "stevens_pass": 460,  # resort figure only
    "stowe": 305,  # ZRankings true snow
    "stratton": 189,  # ZRankings true snow
    "sugarbush": 267,  # ZRankings/bestsnow.net
    "sugarloaf": 173,  # bestsnow.net true snow
    "sun_peaks": 236,  # Wikipedia/resort 6m
    "sun_valley": 196,  # ZRankings true snow
    "sunday_river": 155,  # OnTheSnow
    "sunshine_village": 258,  # ZRankings true snow
    "taos": 254,  # ZRankings true snow
    "telluride": 276,  # ZRankings
    "the_remarkables": 144,  # OnTheSnow
    "thredbo": 160,  # OnTheSnow upper mtn, generous
    "treble_cone": 200,  # resort ~5m only source
    "vail": 359,  # ZRankings
    "val_disere": 229,  # OnTheSnow 581cm
    "val_gardena": 111,  # OnTheSnow 282cm
    "val_thorens": 253,  # OnTheSnow 643cm
    "verbier": 185,  # OnTheSnow 469cm
    "whakapapa": 68,  # OnTheSnow
    "whistler_blackcomb": 419,  # ZRankings true snow
    "whiteface": 168,  # OnTheSnow/resort midpoint
    "wildcat": 200,  # resort figure only
    "winter_park": 319,  # OnTheSnow
    "wolf_creek": 430,  # OnTheSnow/consensus
    "zermatt": 162,  # OnTheSnow 412cm
    "zugspitze": 330,  # OnTheSnow 838cm glacier plateau
}
# Deliberately ABSENT from SNOWFALL_NORMALS (factor stays 1.0 -- no correction):
# the research pass flagged these published figures as low-confidence, and
# calibrating toward an unreliable reference would ADD bias rather than fix it.
#   are                -- OnTheSnow figure likely substantial undercount
#   cairngorm          -- sparse data, 22cm/yr implausible
#   formigal           -- estimate from analogs, station figures unreliable
#   hemsedal           -- Scandinavian OnTheSnow figures low-confidence
#   kranjska_gora      -- sources vary 4-8m/season, low confidence
#   levi               -- OnTheSnow figure likely substantial undercount
#   poiana_brasov      -- sources vary widely, low confidence
#   ruka               -- OnTheSnow figure likely substantial undercount
#   trysil             -- Scandinavian OnTheSnow figures low-confidence
#   valle_nevado       -- estimate borrowed from Cerro Catedral

# ---------------------------------------------------------------------------
# In-season gate -- is there enough snow to ski AT ALL?
# ---------------------------------------------------------------------------
# The cover gate caps a score; this decides whether a score means anything.
#
# The within-region number is a PERCENTILE against regional peers, and a
# percentile cannot tell that the whole region is bottomed out. In July, Palisades
# ranked 100th in Tahoe -- an A+ -- purely because every mountain around it was
# equally bare. The rank was arithmetically correct and completely misleading.
#
# So skiability gets an ABSOLUTE test, from fields already in raw_observations:
#   cover depth : snow_depth_inches, else swe_inches * swe_to_depth_ratio, else
#                 trailing-30d new_snow_24hr * snowfall_settle_ratio
#   fresh snow  : new_snow_24hr summed over FRESH_WINDOW_DAYS
#
# A mountain is in season when EITHER holds. The OR matters: `min_depth_in` alone
# at 12" declares Killington, Stowe, Sugarbush, Sunday River, Sugarloaf and
# Bachelor closed in mid-January, because those sit on ACIS COOP *valley* stations
# that systematically under-report mountain base. 6" plus a fresh-snow escape
# hatch keeps them honest without laundering a dead week into a good one.
#
# Deliberately NOT a calendar check. Validated against the real DB, this rule
# separates the hemispheres from snow data alone -- Jan 15: 49 northern / 0
# southern in season; Jul 10: 0 northern / 9 southern. A warm, snowless January
# week grades exactly like July, which is the point.
#
# Known limitation: the gate is only as good as the station. In midwinter it still
# flags fernie, killington, sugarbush, sun_peaks and sunday_river as off-season --
# all ECCC/ACIS valley stations reading 2-5" of base. That is a station-siting
# problem to fix upstream, not a reason to loosen the threshold until it means
# nothing.
#
# `carry_forward_days` handles seasonal stations. Stratton's ACIS station has
# 24,280 depth readings since 1941 and no SWE sensor; every summer it reports
# 0.0" and then goes quiet. On Jul 10 its last reading was 0.0" on May 31 -- a
# KNOWN ZERO, 40 days stale. A hard recency cliff turned that into "unknown", the
# cover gate never engaged, and a bare mountain sat 2nd on the global leaderboard.
#
# Snow cover cannot appear without snowfall. So a stale reading that was BELOW the
# threshold, with no snowfall reported since, is carried forward as real: evidence
# of no snow, not absence of evidence. Only sub-threshold readings carry -- a
# station that went quiet holding 40" of base might have melted out, and we don't
# know. The age bound stops a station that died mid-autumn at 0" from being
# declared bare all winter (Nov 1 -> Jan 15 is 75 days, past the limit).
IN_SEASON_GATE = {
    "min_depth_in": 6.0,       # settled cover that counts as skiable
    "min_fresh_7d_in": 3.0,    # ...or this much new snow in the last week
    "recency_days": 7,         # how stale a depth/SWE reading may be and still count
    "carry_forward_days": 60,  # ...unless it was a sub-threshold reading (see above)
}

# An off-season mountain keeps a sortable number (so the leaderboard still orders
# it) but must never present as a good day. The cover gate alone isn't enough: its
# floor of 0.35 still admits an overall of ~43, which reads as a "B". Clamping at
# 12 puts the ceiling in D territory on OVERALL_GRADE_THRESHOLDS while preserving
# the ordering of everything already below it (min(), not assignment).
OFF_SEASON = {
    "overall_cap": 12.0,
}

# Pre-season grade: "how much of a head start does this mountain have", shown instead
# of a skiing grade for a mountain that has snow but can't be skied yet. Graded on an
# early-season scale, so 4" reads as a modest start rather than the F it is against
# midwinter skiing. A mountain with this grade gets no live rank.
#
# "Can't be skied yet" means before its hand-curated season_window start, however
# deep the snow, or within `grace_days` after it while still under IN_SEASON_GATE (a
# late-starting year). We have no lift-status feed, so a resort that opens ahead of
# its window reads as not open until the window starts. Measured snow comes from the
# same uncalibrated cover and fresh figures as the skiability headline.
PRESEASON = {
    "lead_days": 60,           # how long before the season start grading begins
    "grace_days": 30,          # ...and how long after, while it's still unskiable
    "min_snow_in": 2.0,        # base or 7-day snow below this is a dusting: no grade
    "weights": {"base": 0.70, "fresh": 0.20, "forecast": 0.10},
    "base_curve": [(0, 0), (3, 22), (6, 38), (12, 58), (24, 82), (36, 100)],
    "fresh_curve": [(0, 0), (3, 30), (6, 55), (12, 80), (24, 100)],
    "forecast_curve": [(0, 0), (3, 40), (6, 65), (12, 100)],
}

# Season over: past a mountain's season_window end, snow can linger long after the
# lifts stop (Portillo led the Nov 4 2026 board with 134" and its season finished).
# Such a mountain keeps its numbers but has no skiing grade or live rank, until
# PRESEASON's lead window starts. in_season itself stays purely about snow.
#
# `grace_days` allows for ordinary late closes, since a good spring runs past the
# usual date. A longer announced extension goes in SEASON_END_OVERRIDES, which is
# exact and takes no grace: without one, Valle Nevado's historic 2026 season would
# have been closed weeks early, which is why this rule needs the override at all.
POST_SEASON = {"grace_days": 14}
SEASON_END_OVERRIDES = {
    "valle_nevado": (2026, 12, 1),   # select dates, announced Oct 30 2026
}
# Glacier skiing with no fixed season (Zermatt's summer operation varies year to
# year), so snow alone decides: exempt from both PRESEASON and POST_SEASON.
NO_FIXED_SEASON = {"zermatt"}

# Open on snowmaking: big Northeast resorts open in November on man-made snow and keep
# running through thaws, but their ACIS/COOP stations sit in the valley and see only
# natural snow there. On Dec 12 2026 Stowe, Killington, Sugarbush and Stratton were all
# open (8-13 trails each) while their stations read 0-1" of base and under 1" of new
# snow, so IN_SEASON_GATE called all four off-season. For these mountains, a day inside
# the hand-curated season_window counts as in season even when the station reads bare.
# The grade itself still comes from the measured snow, so a thin natural base still
# grades low; only the "closed" verdict is overridden. A silent station doesn't block
# it: Killington's Chittenden station had sent no snow reading for 46 days on Dec 16
# 2026, and the first version of this rule left Killington off-season because of that.
# Sunday River, Sugarloaf and Whiteface were also open by Dec 15 2026 on the same bare
# station reads. Wildcat and Hunter were left out: both were closed that day inside
# their windows, so the window alone would have shown them open.
SNOWMAKING_OPEN = {"stowe", "killington", "sugarbush", "stratton",
                   "sunday_river", "sugarloaf", "whiteface"}

# ---------------------------------------------------------------------------
# Staleness -- a live grade needs a station that is still reporting
# ---------------------------------------------------------------------------
# The cover gate and the in-season gate already handle a station reporting a
# stale-but-known BARE reading (see IN_SEASON_GATE.carry_forward_days). This is
# the OTHER tail: a station that has gone entirely silent. `settled_cover_depth`
# then returns None, the cover gate disengages (factor 1.0) and `is_in_season`
# returns None (unknown) -- so nothing caps an overall that is still riding the
# season-to-date percentile with no current evidence behind it.
#
# In the current DB no mountain actually trips this (verified: 0 stale stations
# grade C+ or better on 2026-01-15 or 2026-07-14), because a frozen current-season
# total falls behind the fully-reported historical years as the winter goes on.
# `apply_stale_cap` is the guard that keeps it that way if an upstream dies mid-
# storm, and `data_age_days` / `stale` on the card surface a quiet station instead
# of letting it be silently trusted.
DATA_STALE_DAYS = 21             # no obs of ANY kind in this many days -> stale
STALE_UNKNOWN_COVER_CAP = 20.0   # cap the overall (~C) when stale AND cover unknown

# Incremental ingest: when a station already has stored history, re-fetch only
# from (its latest stored date - this many days) forward, not the whole period
# of record. The overlap re-pulls the recent tail so upstream revisions (SNOTEL
# and ERA5 both revise the last week or two) land via upsert; deep history is
# immutable and never re-fetched. An empty station still does a full-history
# pull, so first run and any cache loss self-heal.
INGEST_OVERLAP_DAYS = 14

# ---------------------------------------------------------------------------
# Own snowpack model for Open-Meteo mountains whose reanalysis depth is unusable
# ---------------------------------------------------------------------------
# WHY: Open-Meteo's `snow_depth_max` comes from the coarse model grid, not the
# resort. For NZ + Australia it read ~0 all spring 2026 (Mt Hutt 0" from Sep 15
# while the resort reported 190cm upper / 129cm lower on Sep 17; Spencers Creek
# raw peaks 8-38cm vs real 116-232cm). The point temperature IS downscaled to the
# resort's elevation, but the grid partitions precip into rain at the warmer grid
# height (Mt Hutt Aug 2026: mean Tmax -1.8C, yet 91 of 162mm logged as "rain").
#
# FIX: a mountain with a `snow_model` entry gets depth + new snow from a daily
# degree-day model instead (openmeteo.snowpack_model): re-partition
# precipitation_sum at the downscaled mean temp, accumulate SWE, melt it at
# `ddf` mm per degC-day above `t_melt_c` (+ rain-on-snow heat), settle the pack's
# bulk density toward `rho_max`, depth = SWE / density. State resets to zero at
# each water-year start, so an incremental tail fetched from that date reproduces
# a full pull exactly.
#
# CALIBRATION (2026-10-14, physics shared across regions, only the per-mountain
# precip_multiplier differs -- it absorbs the reanalysis' local precip bias, which
# swings both ways: Snowy Mountains under-catch, Southern Lakes/Ruapehu over-catch):
# Mt Hutt 2026 at 2000m/1600m vs MetService/snow-
# forecast reports -> log-RMSE 0.11 at multiplier 1.0 (172/183/155cm vs reported
# 189/190/182 upper; 136/92 vs 129/81 lower). Spencers Creek (1830m, Snowy Hydro
# snow course) peaks 2022/2023/2024/2025 = 232/131/116/220cm -> model 228/116/
# 131/230 at multiplier 1.5 (reanalysis under-catches Snowy Mountains precip).
# Known weak spot: the 2006 record-low year reads 48 vs 85cm. The other Australian
# fields share Perisher's 1.5 (same reanalysis bias, no clean per-field depth
# record). NZ fields other than Mt Hutt are fit to ONE late-Sep-2026 report each
# (see their entries) -- thin evidence; re-fit when more seasons of reports exist.
# Published annual-snowfall normals (SNOWFALL_NORMALS) were tried as an
# independent calibration and rejected: they disagree with each other (Perisher
# 73" vs neighbouring Thredbo 160") and would break both validated sites.
# `version`: bump on any change here, and every snow_model station re-pulls its
# full history on the next ingest (pipeline.ingest_mountain), so the history its
# percentiles compare against is always on the same model.
SNOW_MODEL = {
    "version": 1,
    "t_snow_c": 1.0,          # all snow at/below this daily mean temp
    "t_rain_c": 3.0,          # all rain at/above; linear mix between
    "ddf_mm_per_c_day": 3.0,  # degree-day melt factor
    "t_melt_c": 0.0,
    "rain_melt_mm_per_mm_c": 0.0125,   # rain-on-snow: mm melt per mm rain per degC
    "rho_new": 120.0,         # kg/m3, fresh snow
    "rho_max": 420.0,         # kg/m3, settled pack ceiling
    "settle_per_day": 0.03,   # fraction of the gap to rho_max closed per day
    "snow_cm_per_mm": 0.7,    # new-snow depth per mm of snow water (Open-Meteo's own ratio)
}

# ---------------------------------------------------------------------------
# Per-mountain base offset -- the valley-station under-read correction (opt-in)
# ---------------------------------------------------------------------------
# A MOUNTAINS entry may set `base_offset_in`: inches to ADD to a station's
# measured settled cover so the ABSOLUTE gates (cover_factor, is_in_season) see
# the mountain's base rather than a valley COOP station's. This is the hook the
# audit's #2 fix hangs on; it does NOT touch the RELATIVE base percentile (a
# constant offset cancels out of a same-station percentile), only the two absolute
# skiability gates that valley siting distorts (Killington/Stowe/Sugarbush/Sunday
# River/Fernie/Sun Peaks read 2-5" valley base in midwinter and get called closed).
#
# It applies ONLY to a POSITIVE reading (see settled_cover_depth): a station that
# reads 0" in July is genuinely bare and must stay bare, so the offset never
# manufactures summer cover. Default 0.0 -> inert for every mountain that doesn't
# set it. Populating real values needs station-vs-summit elevation data we don't
# store yet; left opt-in rather than guessed (this codebase does not fake signal).
DEFAULT_BASE_OFFSET_IN = 0.0

# ---------------------------------------------------------------------------
# Forecast horizon blend -- Part 2: sharper on INCOMING conditions
# ---------------------------------------------------------------------------
# The forecast sub-score used to rank a single window (whichever of 24h/72h had
# the bigger storm) against storm history. Forecast skill degrades fast past
# ~3 days, so the incoming-snow percentile that feeds score.forecast_score is now
# a WEIGHTED BLEND across three horizons, near-term weighted heaviest (see
# pipeline.weighted_incoming_percentile). Weights needn't sum to 1 -- they're
# renormalized over whichever horizons actually rank against something.
#
# This stays a single number feeding the existing overall + region-rank design
# (no separate forecast grade on the card) -- sharpening what forecast already
# contributes, not restructuring how it's shown.
FORECAST_HORIZONS_HOURS = (24, 48, 72)
FORECAST_HORIZON_WEIGHTS = {24: 0.50, 48: 0.30, 72: 0.20}

# ---------------------------------------------------------------------------
# Medium-range tier -- 4-10 days out, a RANGE not a point estimate
# ---------------------------------------------------------------------------
# The near-term blend above (24/48/72h) is skillful and reported as a single
# number. Medium-range skill is real but coarse, so it's reported as a
# low/mid/high band (see ski.sources.outlook.medium_range_band) and folded into
# the forecast sub-score at a small, confidence-tapered weight rather than
# treated as a fourth equal horizon.
#
#   horizon_hours       -- target outer edge, 10 days. A source that can't
#                          reach it (NWS gridpoints run ~7 days) just reports a
#                          narrower, more-confident band instead of padding out.
#   min_hours           -- below this much forward coverage there's no medium-
#                          range tier at all (None), not a fabricated one.
#   band_width_at_min/full -- how wide the +/- band is at the two ends of the
#                          min_hours..horizon_hours span, interpolated by how
#                          far the actual window reaches. Widens with distance:
#                          a barely-4-day window is this tier's best case, a
#                          full 10-day window its worst.
#   weight              -- this tier's BASE share of the blended forecast
#                          percentile (near-term implicitly weights 1.0), before
#                          the same distance fraction tapers it down (see
#                          pipeline.combine_forecast_percentile). A full 10-day
#                          reach carries only 40% of even this small weight.
MEDIUM_RANGE = {
    "horizon_hours": 240,
    "min_hours": 96,
    "band_width_at_min": 0.20,
    "band_width_at_full": 0.65,
    "weight": 0.12,
}

# ---------------------------------------------------------------------------
# Global / Regional Comparable Score -- cross-mountain, not self-relative
# ---------------------------------------------------------------------------
# `overall` (score.overall_score) answers "is this a good year/day FOR THIS
# MOUNTAIN": two of its four sub-scores (season, base) are percentiles against
# the mountain's OWN history, so a resort having its best season ever can
# outrank a resort having an ordinary one -- exactly backwards for "where
# should I go ski right now". ski.comparable answers that question instead,
# from FOUR ABSOLUTE (inches) inputs percentile-ranked across a POPULATION OF
# MOUNTAINS -- the whole roster for `global_score`, one region for
# `regional_score` -- recomputed fresh on every run, never against history:
#   base     -- current settled cover depth (pipeline.settled_cover_depth):
#               already the one place every data source's depth/SWE/snowfall
#               reading gets unified into a single "inches on the ground" figure.
#   fresh    -- trailing COMPARABLE_FRESH_WINDOW_DAYS of new snow -- a SHORTER,
#               more "right now" window than the 7-day figure the `conditions`
#               sub-score uses, deliberately: this score asks "did it just
#               snow", not "how was the week".
#   season   -- season-to-date total, unit-converted to snow-equivalent inches
#               when the metric is swe_gain (see pipeline.season_snow_equivalent_in)
#               so a water-inches station and a snow-inches station pool together.
#   forecast -- next-72h phase-adjusted expected snowfall (absolute inches, not
#               the self-relative forecast_sub percentile) -- "is more coming".
#
# `quality` (Phase 4) is the SnowQuality value -- density + wind + crust + thaw +
# warmth folded into one 0-100 number -- and it's what finally addresses the
# "dense maritime inch vs. dry continental inch" limitation this docstring used to
# just flag: cold, dry, calm snow now out-ranks a wind-hammered, crusty pile of the
# same depth. (The valley-siting / DEFAULT_BASE_OFFSET_IN limitation is still open.)
#
# Forecast carries more weight than a "what's on the ground" purist would give
# it: a big incoming storm is a primary reason to pick a mountain right now, so
# the RANK reflects it too (the skiability headline gets its own forecast bump
# via POWDER_SCORE_CURVE). base still leads -- coverage is the precondition.
#
# `quality` starts at a MODERATE share (~13% effective) on purpose: half of it
# rides on coarse Open-Meteo wind, so we ramp it up only after validating the
# reorderings it produces on the live roster (user decision, 2026-07-17). Weights
# needn't sum to 1 -- ski.comparable._blend renormalizes over whatever's present.
# Renormalized to sum exactly 1.0 (2026-07-22 validation Phase 0) -- proportional,
# so ratios are preserved (comparable._blend renormalizes regardless); deltas are
# 4-decimal rounding only. The raw numbers now read as true percentages.
#
# TERRAIN ALIGNED TO THE TRIP BOARD 2026-07-27 (user intent: "the live weights
# should be similar to the trip weights"). The live board already respected terrain
# (~0.164, vertical alive) so it never had the trip board's collapse -- but to keep
# the two boards consistent, its terrain block is set to the SAME 0.22 as
# TRIP_BASELINE_WEIGHTS (vertical / difficulty / acreage = 0.077 / 0.077 / 0.066; see
# that block for why 0.22 and not higher -- the regional-predictiveness cliff at
# ~0.28). The live snow signals (base / fresh / season / forecast / quality -- the
# "right now" set, vs the trip board's climatological base / season / preservation)
# keep their prior proportions exactly, scaled to 0.78. No backtest exists for the
# live board (it ranks a single live day, not a frozen outcome window), so this is a
# pure product-consistency choice, same terrain rationale as the trip board above.
#
# FORECAST 0.1613 -> 0.12 (2026-10-15, user-approved; first evidence-based change
# to this weight). scripts/backtest_forecast.py-style sweep, 30 Feb dates 2024-26,
# rank vs realised next-7-day skiability, with the 72h forecast replaced by
# (a) the snow that actually fell (perfect), (b) that plus realistic error, and
# (c) days 8-10 snow (no information about the graded week). The optimum is a
# plateau at 0.06-0.12 and >=0.20 is significantly worse; 0.12 beats 0.1613 in
# ALL THREE cases, so it wins whatever the real forecast skill turns out to be
# (the gain is noise-sized for a good forecast, clear for a bad one -- see
# docs/tuning.md for the numbers). Terrain held at exactly 0.22 (decision above);
# the freed 0.0413 went proportionally to base/fresh/season/quality only.
# Re-check against REAL logged forecasts in the Dec 15 forecast-check report.
#
# BASE UP, FRESH DOWN (2026-12-16, docs/research/deepdive-2026-12.md). Point-in-
# time backtest, 368 dates (1st + 15th of Dec-Mar, 1980-2026), rank vs realised
# next-7-day skiability: the board scored rho 0.673, base depth ALONE 0.775 and
# fresh snow alone 0.121 -- fresh snow says little about the next week. Tested
# three steps from fresh toward base (condition total held at 0.66, terrain and
# forecast untouched); chose the middle one: rho 0.673 -> 0.747 overall, 0.659 ->
# 0.746 on held-out 2022-26 seasons (31 of 32 dates better), better in every
# region (Northeast 0.27 -> 0.38, Colorado 0.36 -> 0.48, PNW 0.38 -> 0.47, Utah
# 0.41 -> 0.54) but Alberta (flat). It keeps powder visible: 25% of the board's
# top 10 are also top-10 for fresh snow (was 30%; base-only is 24%). The full
# refit (base 0.58, fresh 0.03) scored 0.78 but would stop surfacing powder, and
# the outcome itself leans on base depth, so it was not adopted.
GLOBAL_SCORE_WEIGHTS = {"base": 0.34, "fresh": 0.10, "season": 0.08,
                        "forecast": 0.1200, "quality": 0.14,
                        "vertical": 0.077, "difficulty": 0.077, "acreage": 0.066}
# Seasonal forecast weight (built 2026-10-15, OFF until real-forecast evidence).
# A storm matters more on thin early-season bases than on a settled midwinter
# pack. Season-wide backtest, 115 dates Nov 15-Apr 15 over 2023-24..2025-26,
# best forecast weight by month (good forecasts): Nov 0.16, Dec 0.12, Jan-Apr
# 0.04-0.08. Two-step 0.12 -> 0.08 at New Year beat flat 0.12 for perfect (+0.005,
# CI>0), noisy (+0.002) and no-information (+0.014) forecasts. Raising November
# was NOT adopted (12 dates; a bad forecast costs most there).
# Keyed on each mountain's OWN season_progress (its season_window), not the
# calendar, so the SH switches mid-July: 0.25 is the median NH progress on Jan 1
# (range 0.14-0.37). Applies to the live board's global/regional ranks only
# (comparable.attach_*); trip board + backtests unaffected.
# Enable after the Dec 15 forecast-check report agrees on real logged forecasts.
FORECAST_WEIGHT_SCHEDULE = {
    "enabled": False,
    "early_weight": 0.12,          # == GLOBAL_SCORE_WEIGHTS["forecast"]
    "late_weight": 0.08,
    "late_from_progress": 0.25,
}

# The pre-2026-10-15 set, kept so the forecast-check report can keep comparing.
GLOBAL_SCORE_WEIGHTS_PRE_2026_10 = {"base": 0.2033, "fresh": 0.1780, "season": 0.1017,
                                    "forecast": 0.1613, "quality": 0.1357,
                                    "vertical": 0.077, "difficulty": 0.077, "acreage": 0.066}

# ---------------------------------------------------------------------------
# Mountain character -- "is this just a better MOUNTAIN, independent of the
# weather" (user decision, 2026-07-22): a legendary big mountain (Jackson Hole)
# should outrank a smaller neighbor (Grand Targhee) getting the same storm,
# because it IS a bigger, more challenging mountain -- not because of anything
# about conditions. STATIC per-resort facts, researched once (Wikipedia/
# official-site/OnTheSnow stats, cross-checked across sources), not derived
# from anything that changes day to day -- unlike aspect/elevation-from-
# coordinates (tried and rejected earlier: resort lat/lon reference
# inconsistent points), these are the resort's own published statistics.
#
# Three components, "size + challenge blended" (user's chosen weighting):
#   vertical_drop_ft     -- summit-to-base vertical, the classic "real
#                            mountain" proxy (long sustained runs).
#   skiable_acres        -- total skiable terrain. None for a handful of
#                            European/Nordic resorts that publish only piste-km,
#                            not acreage (drops out of that mountain's blend
#                            rather than a guessed conversion).
#   pct_advanced_expert  -- % of terrain rated advanced+expert (black+double-
#                            black combined for North America; black runs for
#                            Europe's green/blue/red/black scale) -- captures
#                            "serious mountain for committed skiers" separately
#                            from raw size (a resort can be huge and mostly
#                            beginner terrain, or compact and brutally steep).
#
# Percentile-ranked across the WHOLE roster via the same ski.comparable
# machinery as base/fresh/season/quality (see comparable.COMPONENTS) -- a
# missing field for one mountain just drops out of THAT mountain's blend,
# renormalized, same convention as everywhere else. Applied to BOTH the live
# global score and the Trip Predictor baseline (config.TRIP_BASELINE_WEIGHTS):
# a mountain's character doesn't depend on today's weather OR the calendar,
# so unlike quality/preservation it should not vary by lead time or trip date.
#
# Weight ~0.18 combined (vertical+acreage+difficulty), deliberately on par with
# `quality` (0.16) -- a MEANINGFUL edge, per user's explicit choice, not a
# tiebreaker. base/fresh/season/forecast trimmed slightly to make room;
# quality's own validated weight is untouched.
# GOVERNING RULE (adopted 2026-07-22 validation Phase 1): `vertical_drop_ft` is
# LIFT-SERVED vertical only -- the drop a skier can actually ride, top lift station
# to bottom lift station. NOT summit prominence, NOT a cable-car span that lands
# below the skiable terrain, NOT a marketing "total vertical". Zugspitze was the
# case that forced the rule: it carried 4298 ft (the cable-car/massif span down to
# the valley) against a glacier ski area that actually runs 2000-2720m = 2362 ft.
# When a source quotes a vertical that implies terrain the lifts don't serve, take
# the lift-station elevations and subtract.
#
# CORRECTED 2026-08-24 (audit finding): `chamonix` carried 9186 ft, the Aiguille du
# Midi cable car down to the Vallée Blanche off-piste glacier descent -- an
# unguided, unpatrolled backcountry route, not lift-served piste, and the same
# violation class as Zugspitze above. Chamonix's actual lift-served pod is Grands
# Montets (Argentière): top station 2765m, base 1252m = 1513m (skiresort.com,
# 2026-08-24) = 4964 ft. Corrected below.
#
# NOTE: a high vertical:acreage ratio is NOT by itself evidence of an error --
# Kasprowy Wierch legitimately pairs ~3200 ft of lift-served vertical with ~41
# acres of marked piste (verified: 908m cable car, minimal groomed terrain).
TERRAIN_STATS = {
    "alpe_dhuez": {"vertical_drop_ft": 7297, "skiable_acres": None, "pct_advanced_expert": 20},  # 3-tier 20% difficult; no acreage published
    "alta": {"vertical_drop_ft": 2538, "skiable_acres": 2614, "pct_advanced_expert": 55},  # official site figures
    "alyeska": {"vertical_drop_ft": 2500, "skiable_acres": 1610, "pct_advanced_expert": 37},  # combined adv/expert tier
    "arapahoe_basin": {"vertical_drop_ft": 2530, "skiable_acres": 1428, "pct_advanced_expert": 73},  # 49%+24%
    "are": {"vertical_drop_ft": 2854, "skiable_acres": 1080, "pct_advanced_expert": 41},  # 36%+5%
    "aspen": {"vertical_drop_ft": 3267, "skiable_acres": 673, "pct_advanced_expert": 52},  # 26%+26%, Aspen Mtn only
    "bachelor": {"vertical_drop_ft": 3365, "skiable_acres": 4323, "pct_advanced_expert": 50},  # 30%+20%
    "baker": {"vertical_drop_ft": 1589, "skiable_acres": 1000, "pct_advanced_expert": 31},  # 3-tier 31% most difficult
    "bansko": {"vertical_drop_ft": 5053, "skiable_acres": 938, "pct_advanced_expert": 8},  # 1540m longest-run vertical, 75km piste
    "baqueira_beret": {"vertical_drop_ft": 3642, "skiable_acres": 5617, "pct_advanced_expert": 11},  # acres from official hectares
    "big_sky": {"vertical_drop_ft": 4350, "skiable_acres": 5850, "pct_advanced_expert": 60},  # 3-tier advanced bucket
    "big_white": {"vertical_drop_ft": 2549, "skiable_acres": 2765, "pct_advanced_expert": 28},  # 4-tier 22%+6%
    "blue_mountain": {"vertical_drop_ft": 720, "skiable_acres": 365, "pct_advanced_expert": 35},  # 16%+19%
    "bogus_basin": {"vertical_drop_ft": 1800, "skiable_acres": 2600, "pct_advanced_expert": 33},  # 3-tier 33% most difficult
    "breckenridge": {"vertical_drop_ft": 3398, "skiable_acres": 2908, "pct_advanced_expert": 55},  # 4-tier 19%+36%
    "brian_head": {"vertical_drop_ft": 1320, "skiable_acres": 650, "pct_advanced_expert": 30},  # 4-tier 35/35/20/10
    "bridger_bowl": {"vertical_drop_ft": 2600, "skiable_acres": 2000, "pct_advanced_expert": 60},  # 18%+42%
    "brighton": {"vertical_drop_ft": 1875, "skiable_acres": 1050, "pct_advanced_expert": 40},  # 4-tier 24/36/27/13
    "cairngorm": {"vertical_drop_ft": 1837, "skiable_acres": None, "pct_advanced_expert": None},  # no acreage, UK red/black not a clean equivalent
    "cardrona": {"vertical_drop_ft": 1969, "skiable_acres": 1520, "pct_advanced_expert": 55},  # 30%+25%
    "cerro_catedral": {"vertical_drop_ft": 3510, "skiable_acres": 1483, "pct_advanced_expert": 25},  # 20%+5%; trail-count ratio gives ~53%, notable variance
    "cervinia": {"vertical_drop_ft": 4692, "skiable_acres": 1300, "pct_advanced_expert": 18},  # %adv borrowed from combined Matterhorn area, low confidence
    "chamonix": {"vertical_drop_ft": 4964, "skiable_acres": None, "pct_advanced_expert": 68},  # Grands Montets lift-served (2765m-1252m); was 9186 (Vallee Blanche off-piste glacier descent, not lift-served -- see governing-rule note above); 45.7% red+22.3% black; no acreage, only piste-km
    "copper": {"vertical_drop_ft": 2738, "skiable_acres": 2507, "pct_advanced_expert": 54},  # aggregated adv+expert
    "coronet_peak": {"vertical_drop_ft": 1516, "skiable_acres": 691, "pct_advanced_expert": 43},  # 25%+18%, sources vary
    "cortina": {"vertical_drop_ft": 5627, "skiable_acres": 1500, "pct_advanced_expert": 16},  # direct published black%
    "crystal_mtn": {"vertical_drop_ft": 2872, "skiable_acres": 2600, "pct_advanced_expert": 35},  # official site stats
    "davos": {"vertical_drop_ft": 6674, "skiable_acres": 4000, "pct_advanced_expert": 35},  # whole Davos Klosters (6 sectors, 320km)
    "deer_valley": {"vertical_drop_ft": 3040, "skiable_acres": 5726, "pct_advanced_expert": 27},  # 2025-26 post-expansion acreage; pct split pre-expansion
    "engelberg": {"vertical_drop_ft": 6562, "skiable_acres": 875, "pct_advanced_expert": 15},  # 70km total, 15% black
    "falls_creek": {"vertical_drop_ft": 1247, "skiable_acres": 1112, "pct_advanced_expert": 23},  # 450ha converted
    "fernie": {"vertical_drop_ft": 3550, "skiable_acres": 2500, "pct_advanced_expert": 30},  # acreage cited as '2500+'
    "formigal": {"vertical_drop_ft": 2428, "skiable_acres": 2200, "pct_advanced_expert": 39},  # run-count based %, moderate confidence
    "furano": {"vertical_drop_ft": 3163, "skiable_acres": 470, "pct_advanced_expert": 18},  # Wikipedia infobox (964m/1.90km2); OnTheSnow 3-tier 44%/37%/18%, top bucket used
    "grand_targhee": {"vertical_drop_ft": 2270, "skiable_acres": 2602, "pct_advanced_expert": 45},  # 30%+15%
    "grandvalira": {"vertical_drop_ft": 3051, "skiable_acres": 2625, "pct_advanced_expert": 13},  # direct published black%
    "hakuba": {"vertical_drop_ft": 3514, "skiable_acres": 494, "pct_advanced_expert": 20},  # Wikipedia infobox (1071m/200ha); 3-tier 30%/50%/20%, top bucket used
    "heavenly": {"vertical_drop_ft": 3500, "skiable_acres": 4800, "pct_advanced_expert": 35},  # 4-tier 20/45/25/10
    "hemsedal": {"vertical_drop_ft": 2658, "skiable_acres": 1300, "pct_advanced_expert": 27},  # 19%+8%
    "hood_meadows": {"vertical_drop_ft": 2777, "skiable_acres": 2150, "pct_advanced_expert": 45},  # 15%+30%
    "hunter": {"vertical_drop_ft": 1600, "skiable_acres": 320, "pct_advanced_expert": 45},  # 3-tier advanced bucket
    "ischgl": {"vertical_drop_ft": 4962, "skiable_acres": 2975, "pct_advanced_expert": 2},  # Silvretta Arena incl. Samnaun; unusually low black%, mostly red
    "jackson_hole": {"vertical_drop_ft": 4139, "skiable_acres": 2500, "pct_advanced_expert": 50},  # official, inbounds acres only
    "jasna": {"vertical_drop_ft": 3481, "skiable_acres": 698, "pct_advanced_expert": 47},  # 1061m vert, 34%+13%
    "june_mountain": {"vertical_drop_ft": 2545, "skiable_acres": 1500, "pct_advanced_expert": 44},  # 610ha=1507ac; 4-tier 16/40/26/18
    "kasprowy_wierch": {"vertical_drop_ft": 3192, "skiable_acres": 41, "pct_advanced_expert": 100},  # tiny area, only 3.3km piste, all rated difficult
    "keystone": {"vertical_drop_ft": 3128, "skiable_acres": 3148, "pct_advanced_expert": 49},  # official stats
    "kicking_horse": {"vertical_drop_ft": 4314, "skiable_acres": 3486, "pct_advanced_expert": 60},  # 4-tier 45%+15%
    "killington": {"vertical_drop_ft": 3050, "skiable_acres": 1977, "pct_advanced_expert": 43},  # acres incl. Pico
    "kirkwood": {"vertical_drop_ft": 2000, "skiable_acres": 2300, "pct_advanced_expert": 58},  # 4-tier 12/30/38/20
    "kitzbuehel": {"vertical_drop_ft": 3937, "skiable_acres": 2350, "pct_advanced_expert": 11},  # KitzSki 188km
    "kranjska_gora": {"vertical_drop_ft": 2494, "skiable_acres": 250, "pct_advanced_expert": 17},  # small resort, category split looks incomplete
    "la_plagne": {"vertical_drop_ft": 6562, "skiable_acres": 2471, "pct_advanced_expert": 11},  # La Plagne sector only, not whole Paradiski
    "lake_louise": {"vertical_drop_ft": 3250, "skiable_acres": 4200, "pct_advanced_expert": 30},  # official site, advanced/expert combined figure
    "las_lenas": {"vertical_drop_ft": 3904, "skiable_acres": 43000, "pct_advanced_expert": 40},  # huge acreage incl. off-piste/backcountry bowls
    "levi": {"vertical_drop_ft": 1066, "skiable_acres": None, "pct_advanced_expert": 8},  # no acreage published, only piste-km
    "mammoth": {"vertical_drop_ft": 3100, "skiable_acres": 3500, "pct_advanced_expert": 35},  # 4-tier 25/40/20/15
    "marmot_basin": {"vertical_drop_ft": 3000, "skiable_acres": 1720, "pct_advanced_expert": 40},  # official site, advanced+expert combined 40%
    "mont_sainte_anne": {"vertical_drop_ft": 2051, "skiable_acres": 450, "pct_advanced_expert": 33},  # 18%+15%
    "mont_tremblant": {"vertical_drop_ft": 2116, "skiable_acres": 763, "pct_advanced_expert": 47},  # 3-tier difficult%
    "mt_buller": {"vertical_drop_ft": 1411, "skiable_acres": 741, "pct_advanced_expert": 55},  # 4-tier 51%+4%
    "mt_hotham": {"vertical_drop_ft": 1296, "skiable_acres": 605, "pct_advanced_expert": 40},  # 245ha 'skiable terrain' converted
    "mt_hutt": {"vertical_drop_ft": 2241, "skiable_acres": 902, "pct_advanced_expert": 30},  # 17%+13%, sources vary widely
    "mt_rose": {"vertical_drop_ft": 1800, "skiable_acres": 1200, "pct_advanced_expert": 50},  # 4-tier 20/30/40/10
    "nakiska": {"vertical_drop_ft": 2411, "skiable_acres": 1021, "pct_advanced_expert": 14},  # Wikipedia infobox, 10%+4% black+dbl-black
    "nevados_de_chillan": {"vertical_drop_ft": 2854, "skiable_acres": 2471, "pct_advanced_expert": 30},  # acreage sources vary widely (500-10000ha)
    "niseko": {"vertical_drop_ft": 3084, "skiable_acres": 803, "pct_advanced_expert": 20},  # vertical/acreage are Grand Hirafu specifically (Wikipedia infobox, 940m/325ha); %adv is OnTheSnow's combined Niseko United (all 4 pods) 3-tier 34%/46%/20%, top bucket used -- moderate confidence, mixed-source like cervinia below
    "norquay": {"vertical_drop_ft": 1650, "skiable_acres": 190, "pct_advanced_expert": 44},  # small resort; 4-tier 28%+16%
    "palisades_tahoe": {"vertical_drop_ft": 2850, "skiable_acres": 6000, "pct_advanced_expert": 30},  # 3-tier (25/45/30)
    "park_city": {"vertical_drop_ft": 3226, "skiable_acres": 7300, "pct_advanced_expert": 44},  # largest US resort, combined PCMR+Canyons
    "perisher": {"vertical_drop_ft": 1165, "skiable_acres": 3076, "pct_advanced_expert": 18},  # vertical varies 350-380m by source
    "poiana_brasov": {"vertical_drop_ft": 2763, "skiable_acres": 171, "pct_advanced_expert": 37},  # 842m vertical, 13.7km piste
    "portillo": {"vertical_drop_ft": 2500, "skiable_acres": 1235, "pct_advanced_expert": 57},  # 31%+26%
    "powder_mtn": {"vertical_drop_ft": 2519, "skiable_acres": 8464, "pct_advanced_expert": 35},  # total incl. hike-to/guided terrain
    "red_mountain": {"vertical_drop_ft": 2919, "skiable_acres": 2682, "pct_advanced_expert": 37},  # 3-tier top category is combined adv+expert
    "revelstoke": {"vertical_drop_ft": 5620, "skiable_acres": 3121, "pct_advanced_expert": 45},  # source gives combined directly
    "ruka": {"vertical_drop_ft": 659, "skiable_acres": None, "pct_advanced_expert": 16},  # no acreage published, only piste-km
    "rusutsu": {"vertical_drop_ft": 1949, "skiable_acres": 524, "pct_advanced_expert": 41},  # Wikipedia infobox (594m/2.12km2); 4-tier 10 beg/12 int/11 adv/4 v.adv trails, adv+v.adv=15/37=41%
    "saint_lary": {"vertical_drop_ft": 3011, "skiable_acres": 1730, "pct_advanced_expert": 10},  # 918m vertical, 700ha
    "schweitzer": {"vertical_drop_ft": 2400, "skiable_acres": 2900, "pct_advanced_expert": 50},  # 35%+15%
    "sestriere": {"vertical_drop_ft": 4867, "skiable_acres": 5000, "pct_advanced_expert": 9},  # acres from whole Via Lattea, as marketed
    "silver_star": {"vertical_drop_ft": 2500, "skiable_acres": 3282, "pct_advanced_expert": 45},  # 4-tier 35%+10%
    "snowbird": {"vertical_drop_ft": 3240, "skiable_acres": 2500, "pct_advanced_expert": 35},  # combined adv/expert reported directly
    "soelden": {"vertical_drop_ft": 6267, "skiable_acres": 1825, "pct_advanced_expert": 20},  # 29.2km black/146km
    "solitude": {"vertical_drop_ft": 2494, "skiable_acres": 1200, "pct_advanced_expert": 50},  # combined adv/expert reported directly
    "st_anton": {"vertical_drop_ft": 4945, "skiable_acres": 3813, "pct_advanced_expert": 16},  # St Anton proper (305km), not whole Arlberg
    "st_moritz": {"vertical_drop_ft": 4386, "skiable_acres": 1938, "pct_advanced_expert": 21},  # Corviglia sector; acres conv from 155km
    "steamboat": {"vertical_drop_ft": 3668, "skiable_acres": 3741, "pct_advanced_expert": 50},  # 41%+9%
    "stevens_pass": {"vertical_drop_ft": 1800, "skiable_acres": 1125, "pct_advanced_expert": 35},  # 3-tier 35% most difficult
    "stowe": {"vertical_drop_ft": 2360, "skiable_acres": 545, "pct_advanced_expert": 29},  # 14%+15%
    "stratton": {"vertical_drop_ft": 2003, "skiable_acres": 670, "pct_advanced_expert": 28},  # 17%+11%
    "sugarbush": {"vertical_drop_ft": 2600, "skiable_acres": 484, "pct_advanced_expert": 34},  # 27%+7%
    "sugarloaf": {"vertical_drop_ft": 2820, "skiable_acres": 1360, "pct_advanced_expert": 46},  # 25%+21%
    "sun_peaks": {"vertical_drop_ft": 2894, "skiable_acres": 4270, "pct_advanced_expert": 32},  # 3-tier top category is combined adv+expert
    "sun_valley": {"vertical_drop_ft": 3400, "skiable_acres": 2829, "pct_advanced_expert": 22},  # 20%+2%
    "sunday_river": {"vertical_drop_ft": 2340, "skiable_acres": 870, "pct_advanced_expert": 31},  # 19%+12%
    "sunshine_village": {"vertical_drop_ft": 3514, "skiable_acres": 3358, "pct_advanced_expert": 47},  # Wikipedia 4-tier, 40%+7%
    "taos": {"vertical_drop_ft": 3281, "skiable_acres": 1294, "pct_advanced_expert": 51},  # combined adv+expert
    "telluride": {"vertical_drop_ft": 4425, "skiable_acres": 2000, "pct_advanced_expert": 41},  # official combined adv/expert tier
    "the_remarkables": {"vertical_drop_ft": 1171, "skiable_acres": 540, "pct_advanced_expert": 30},  # 3-tier advanced%; vertical varies 357-468m
    "thredbo": {"vertical_drop_ft": 2205, "skiable_acres": 1186, "pct_advanced_expert": 31},  # 480ha converted
    "treble_cone": {"vertical_drop_ft": 2297, "skiable_acres": 1359, "pct_advanced_expert": 45},  # 3-tier advanced%
    "trysil": {"vertical_drop_ft": 2247, "skiable_acres": None, "pct_advanced_expert": 48},  # no acreage published, only piste-km
    "vail": {"vertical_drop_ft": 3450, "skiable_acres": 5317, "pct_advanced_expert": 53},  # Wikipedia infobox
    "val_disere": {"vertical_drop_ft": 5100, "skiable_acres": None, "pct_advanced_expert": 45},  # own-resort trail count; no acreage published
    "val_gardena": {"vertical_drop_ft": 4147, "skiable_acres": 2263, "pct_advanced_expert": 11},  # Val Gardena sector, not whole 500km Sella Ronda
    "val_thorens": {"vertical_drop_ft": 3050, "skiable_acres": None, "pct_advanced_expert": 49},  # 38% red+11% black; no acreage published
    "valle_nevado": {"vertical_drop_ft": 2657, "skiable_acres": 2224, "pct_advanced_expert": 56},  # 41%+15%
    "verbier": {"vertical_drop_ft": 6004, "skiable_acres": 5150, "pct_advanced_expert": 25},  # whole 4 Vallees, as marketed
    "whakapapa": {"vertical_drop_ft": 2198, "skiable_acres": 1360, "pct_advanced_expert": 25},  # 3-tier advanced%
    "whistler_blackcomb": {"vertical_drop_ft": 5280, "skiable_acres": 8171, "pct_advanced_expert": 23},  # combined WB stats
    "whiteface": {"vertical_drop_ft": 3430, "skiable_acres": 288, "pct_advanced_expert": 38},  # 3-tier expert bucket
    "wildcat": {"vertical_drop_ft": 2112, "skiable_acres": 225, "pct_advanced_expert": 30},  # 3-tier expert bucket
    "winter_park": {"vertical_drop_ft": 3060, "skiable_acres": 3081, "pct_advanced_expert": 55},  # 52% most-difficult+3% expert
    "wolf_creek": {"vertical_drop_ft": 1604, "skiable_acres": 1600, "pct_advanced_expert": 45},  # 25%+20%
    "zermatt": {"vertical_drop_ft": 7427, "skiable_acres": 2500, "pct_advanced_expert": 18},  # acres conv from 200km; combined Zermatt-Cervinia %
    "zugspitze": {"vertical_drop_ft": 2362, "skiable_acres": 500, "pct_advanced_expert": 25},  # CORRECTED 2026-07-22: glacier ski area 2000-2720m = 720m lift-served (zugspitze.de). Was 4298 = cable-car/massif span, not piste.
}

# Trailing window (days) for the comparable score's "fresh" input -- shorter
# than FRESH_WINDOW_DAYS (7d) on purpose (see GLOBAL_SCORE_WEIGHTS docstring).
COMPARABLE_FRESH_WINDOW_DAYS = 3

# Temperature-based precip-phase correction. A provider's forecast snowfall is
# already phase-classified at ITS OWN grid point, which can sit below a resort's
# actual elevation -- so this is a second, conservative check using the forecast
# temperature itself, regardless of what the provider's own snow/rain split said.
# Full credit as snow at/below `snow_full_f`; zero credit (all rain) at/above
# `rain_full_f`; linear between. Missing temp -> full credit (unknown != warm).
#
# 32/38 -> 34/42 (2026-12-16, docs/research/deepdive-2026-12.md). The check uses
# the WARMEST hour of the window, and snow mostly falls in the colder ones: over
# 40k logged forecasts (Jul-Dec 2026), windows forecast at 38-41F still got 75-
# 110% of the snow cold (<=32F) windows got, and 35-38F windows got as much as
# cold ones -- yet 32/38 counted them as 0-20%. Only above 41F does snow really
# stop (5% of the cold rate). NWS tapers sooner than Open-Meteo (24h, 38-41F:
# 33% vs 80% of the cold rate), so 42F is the conservative end: a 41F high now
# keeps 1/8 credit (the 2026-11-17 Snowbird 18" -> 2", still no storm alert).
PRECIP_PHASE = {
    "snow_full_f": 34,
    "rain_full_f": 42,
}

# On-disk SQLite location. Defaults to this project directory so the CLI and API
# work regardless of the current working directory (e.g. uvicorn --app-dir).
#
# SKI_DB_PATH overrides it. Deployments MUST set this to a path on a persistent
# volume: the container filesystem is ephemeral, so a redeploy would silently
# discard 1.2M observations and every cached score. See fly.toml / DEPLOY.md.
import os as _os
DB_PATH = _os.environ.get("SKI_DB_PATH") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "data", "ski.db")

# ---------------------------------------------------------------------------
# Commentary engine -- which generator writes the one-line grade explanation
# ---------------------------------------------------------------------------
# "rules" (default): ski/commentary_rules.py -- pure deterministic templates over
#   the scorecard's own numbers. No API call, no ANTHROPIC_API_KEY, no external
#   dependency. This is what runs in production today.
# "ai": ski/commentary.py -- one claude-opus-4-8 call per (mountain, day), cached
#   in SQLite. Fully built and ready, but silently yields null without an
#   ANTHROPIC_API_KEY configured in the deploy environment.
#
# Both paths go through commentary.get_or_generate and write the SAME card field
# (card["commentary"]), so flipping this is the only change needed to switch. The
# COMMENTARY_MODE env var overrides this default (e.g. set it in the GitHub Action
# once the key exists) without a code edit.
COMMENTARY_MODE = _os.environ.get("COMMENTARY_MODE", "rules")

# ---------------------------------------------------------------------------
# Grade stability -- hysteresis so the OVERALL letter doesn't flap on noise
# ---------------------------------------------------------------------------
# `letter_grade` is a stateless threshold lookup with no memory of yesterday's
# grade, so a mountain sitting on a boundary (39.4 -> B, 38.6 -> B-) can cross it
# back and forth day to day on measurement noise alone. ski/stability.py adds a
# hysteresis band: once a grade is set, the raw value must clear the boundary by
# this many points -- in the direction of the move -- before the letter actually
# flips to an ADJACENT grade. A jump big enough to skip a grade entirely (a real
# storm) is real signal and is never held back.
#
# Scope: only the OVERALL letter, only for live (non-retro) scoring -- see
# ski/stability.py's docstring for what's deliberately out of scope and why.
GRADE_HYSTERESIS_MARGIN = 2.5          # score points past the boundary to flip
GRADE_HYSTERESIS_LOOKBACK_DAYS = 5     # how stale "yesterday's" grade may be and
                                        # still anchor today's (else raw stands)
