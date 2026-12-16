"""Research deep dive (2026-12): how predictive is the live board, and the forecast?

Runs in CI against the cached observation DB (.github/workflows/research-deepdive.yml,
temporary) and writes docs/research/deepdive-2026-12.{md,json}. Read-only: changes
nothing the site uses.

PART A -- the live board vs simple baselines, many dates
  Outcome: backtest_trip.outcome_quality_aware (realised skiability over the next
  7 days), the frozen outcome every earlier backtest scored against. Prediction:
  backtest_live.predict (point-in-time, leak-checked; forecast/wind/thaw/warmth
  unavailable historically, as there). Dates: the 1st and 15th of Dec-Mar, every
  season the DB covers (the existing backtest uses 6: Feb 14 x 6 years).
  Predictors, each ranked on the SAME in-season mountains per date:
    model        current GLOBAL_SCORE_WEIGHTS
    base_only    effective base depth (siting-scaled), nothing else
    fresh_only   last-72h snow
    persistence  the outcome metric over the PAST 7 days (knowable today)
    model+persistence  rank-average of the two (would "recent realised
                 conditions" be worth adding as a component?)
    refit        condition weights (base/fresh/season/quality) chosen by random
                 search on TRAIN seasons only, terrain weights held fixed (a
                 product decision, not a fit), scored on TEST seasons.
  Statistics: mean per-date Spearman rho; paired per-date deltas vs the model with
  a bootstrap 95% CI. Train = seasons starting <= 2021, test = 2022-2025.

PART B -- the forecast, from forecast_log (live since mid-2026)
  Actual snow = station new snow in (as_of, as_of + horizon]. Windows with
  missing station days are SKIPPED, not counted as 0" (pipeline.forecast_accuracy
  counts them as 0", which reads as over-forecasting).
    1. Calibration by provider (NWS vs Open-Meteo) x horizon: totals ratio, MAE vs
       predicting zero, rank correlation.
    2. Storm alerts: the push rule (24h/72h prediction >= the mountain's storm
       floor, percentile >= 90) -- how often did a storm of that size follow?
       Stricter variants alongside.
    3. Rain/snow cutoff: the logged prediction is already temperature-adjusted
       (zero at a 38F+ high). Snow that actually fell, by forecast high bucket,
       shows whether the cutoff is discarding real snow.
    4. Bias correction, out of sample: multiplier per provider x horizon fitted
       on the first half of dates, scored on the second.

Run:  python scripts/research_deepdive.py [--quick]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import DB_PATH, GLOBAL_SCORE_WEIGHTS, MOUNTAINS  # noqa: E402
from ski import comparable, forecast_log, pipeline  # noqa: E402
from ski.regions import region_for  # noqa: E402

import backtest_live as live_bt  # noqa: E402
import backtest_trip as trip_bt  # noqa: E402

OUT = Path("docs/research")
TRAIN_LAST_SEASON = 2021          # season starting in this year or earlier -> train
CONDITION = ("base", "fresh", "season", "quality")
RNG = np.random.default_rng(20261216)

# Round-2 candidates: move condition weight from fresh toward base in steps,
# terrain + forecast untouched. Same condition total as today (0.66).
CANDIDATES = {
    "cand_small (b.28 f.14 s.10 q.14)": {"base": 0.28, "fresh": 0.14, "season": 0.10, "quality": 0.14},
    "cand_mid (b.34 f.10 s.08 q.14)": {"base": 0.34, "fresh": 0.10, "season": 0.08, "quality": 0.14},
    "cand_big (b.40 f.08 s.06 q.12)": {"base": 0.40, "fresh": 0.08, "season": 0.06, "quality": 0.12},
}


def spearman(a: dict, b: dict, keys) -> float | None:
    keys = [k for k in keys if a.get(k) is not None and b.get(k) is not None]
    if len(keys) < trip_bt.MIN_POOL:
        return None
    x = pd.Series([a[k] for k in keys]).rank()
    y = pd.Series([b[k] for k in keys]).rank()
    return float(x.corr(y))


def boot_ci(deltas: list[float], n: int = 2000) -> tuple[float, float]:
    d = np.asarray(deltas)
    if len(d) < 3:
        return (float("nan"), float("nan"))
    means = RNG.choice(d, size=(n, len(d)), replace=True).mean(axis=1)
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))


def rank_avg(a: dict, b: dict, keys, wa: float = 0.5) -> dict:
    keys = [k for k in keys if a.get(k) is not None and b.get(k) is not None]
    ra = pd.Series({k: a[k] for k in keys}).rank(pct=True)
    rb = pd.Series({k: b[k] for k in keys}).rank(pct=True)
    return dict(wa * ra + (1 - wa) * rb)


# --- PART A --------------------------------------------------------------------

def target_dates(first_season: int, last_season: int, quick: bool) -> list[date]:
    out = []
    for y in range(first_season, last_season + 1):
        for m, d in ((12, 1), (12, 15), (1, 1), (1, 15), (2, 1), (2, 15), (3, 1), (3, 15)):
            out.append(date(y if m == 12 else y + 1, m, d))
    return out[::4] if quick else out


def season_of(d: date) -> int:
    return d.year if d.month >= 7 else d.year - 1


def part_a(quick: bool) -> dict:
    # Which seasons does the DB cover? Start where at least MIN_POOL mountains have data.
    firsts = []
    for k in MOUNTAINS:
        o = live_bt._obs(k)
        if o is not None and not o.empty:
            firsts.append(o["date"].min().date())
    firsts.sort()
    start = firsts[min(len(firsts) - 1, trip_bt.MIN_POOL * 2)]
    first_season = season_of(start) + 1
    last_obs = max(live_bt._obs(k)["date"].max().date() for k in MOUNTAINS
                   if live_bt._obs(k) is not None and not live_bt._obs(k).empty)
    dates = [d for d in target_dates(first_season, 2025, quick)
             if d + timedelta(days=trip_bt.OUTCOME_WINDOW_DAYS) <= last_obs]
    print(f"[A] {len(dates)} dates, seasons {first_season}-{season_of(dates[-1])}", flush=True)

    cache = []
    t0 = time.time()
    for i, D in enumerate(dates):
        rows = list(live_bt.predict(D).values())
        model = {k: v for k, v in comparable.score_population(rows, GLOBAL_SCORE_WEIGHTS).items()
                 if v is not None}
        if len(model) < trip_bt.MIN_POOL:
            continue
        outcome = trip_bt.outcome_quality_aware(D)
        persist = trip_bt.outcome_quality_aware(D - timedelta(days=trip_bt.OUTCOME_WINDOW_DAYS))
        keys = sorted(k for k in model if k in outcome)
        if len(keys) < trip_bt.MIN_POOL:
            continue
        cache.append({"date": D, "rows": rows, "model": model, "outcome": outcome,
                      "persist": persist, "keys": keys})
        if i % 10 == 0:
            print(f"  {D}  pool={len(keys)}  {time.time() - t0:.0f}s", flush=True)
    print(f"[A] {len(cache)} usable dates in {time.time() - t0:.0f}s", flush=True)

    def score_with(weights):
        return [{k: v for k, v in comparable.score_population(c["rows"], weights).items()
                 if v is not None} for c in cache]

    single = {c: {**{x: 0.0 for x in GLOBAL_SCORE_WEIGHTS}, c: 1.0} for c in ("base", "fresh")}
    preds = {
        "model": [c["model"] for c in cache],
        "base_only": score_with(single["base"]),
        "fresh_only": score_with(single["fresh"]),
        "persistence": [c["persist"] for c in cache],
    }
    preds["model+persistence"] = [rank_avg(m, c["persist"], c["keys"])
                                  for m, c in zip(preds["model"], cache)]

    def rhos(pred_list):
        return [spearman(p, c["outcome"], c["keys"]) for p, c in zip(pred_list, cache)]

    is_train = [season_of(c["date"]) <= TRAIN_LAST_SEASON for c in cache]

    # Refit the condition weights on train dates only; terrain + forecast fixed.
    cond_total = sum(GLOBAL_SCORE_WEIGHTS[c] for c in CONDITION)
    train_idx = [i for i, t in enumerate(is_train) if t]

    def mean_rho_on(weights, idx):
        vals = []
        for i in idx:
            p = {k: v for k, v in comparable.score_population(cache[i]["rows"], weights).items()
                 if v is not None}
            r = spearman(p, cache[i]["outcome"], cache[i]["keys"])
            if r is not None:
                vals.append(r)
        return float(np.mean(vals)) if vals else float("nan")

    best_w, best_r = dict(GLOBAL_SCORE_WEIGHTS), mean_rho_on(GLOBAL_SCORE_WEIGHTS, train_idx)
    n_trials = 40 if quick else 250
    for _ in range(n_trials):
        draw = RNG.dirichlet(np.ones(len(CONDITION))) * cond_total
        w = dict(GLOBAL_SCORE_WEIGHTS)
        w.update({c: float(v) for c, v in zip(CONDITION, draw)})
        r = mean_rho_on(w, train_idx)
        if r > best_r:
            best_w, best_r = w, r
    preds["refit"] = score_with(best_w)
    print(f"[A] refit train rho {best_r:+.3f}: " +
          ", ".join(f"{c}={best_w[c]:.3f}" for c in CONDITION), flush=True)

    for name, cw in CANDIDATES.items():
        preds[name] = score_with({**GLOBAL_SCORE_WEIGHTS, **cw})

    # Cost of leaning on base: how many of the board's top 10 are also among
    # the top 10 for fresh snow that day (does the board still surface powder?).
    def top(d, n=10):
        return set(sorted(d, key=lambda k: -d[k])[:n])
    fresh_leaders = [top(p) for p in preds["fresh_only"]]
    powder_overlap = {}
    for name in ["model", "base_only", *CANDIDATES, "refit"]:
        vals = [len(top(p) & f) / 10 for p, f in zip(preds[name], fresh_leaders) if len(p) >= 10]
        powder_overlap[name] = round(float(np.mean(vals)), 3) if vals else None

    all_rhos = {name: rhos(p) for name, p in preds.items()}

    def summarize(sel):
        out = {}
        base = all_rhos["model"]
        for name, rs in all_rhos.items():
            pairs = [(r, b) for r, b, s in zip(rs, base, sel) if s and r is not None and b is not None]
            if not pairs:
                continue
            vals = [p[0] for p in pairs]
            deltas = [p[0] - p[1] for p in pairs]
            lo, hi = boot_ci(deltas)
            out[name] = {"mean_rho": round(float(np.mean(vals)), 3), "n_dates": len(vals),
                         "delta_vs_model": round(float(np.mean(deltas)), 3),
                         "ci95": [round(lo, 3), round(hi, 3)],
                         "dates_better": int(sum(d > 0 for d in deltas)),
                         "dates_worse": int(sum(d < 0 for d in deltas))}
        return out

    every = [True] * len(cache)
    # By month (does skill differ early vs mid vs late season?)
    by_month = {}
    for mth in (12, 1, 2, 3):
        sel = [c["date"].month == mth for c in cache]
        by_month[mth] = {n: s["mean_rho"] for n, s in summarize(sel).items()}
    # By region: pooled within-region rho for model vs base_only vs persistence
    regional = {}
    for name in ("model", "base_only", "persistence", *CANDIDATES):
        acc: dict[str, dict] = {}
        for p, c in zip(preds[name], cache):
            for k in c["keys"]:
                if p.get(k) is None:
                    continue
                reg = region_for(MOUNTAINS[k])
                acc.setdefault(reg, {"p": [], "a": []})
                acc[reg]["p"].append(p[k]); acc[reg]["a"].append(c["outcome"][k])
        for reg, d in acc.items():
            if len(d["p"]) >= 30:
                regional.setdefault(reg, {"n": len(d["p"])})[name] = round(float(
                    pd.Series(d["p"]).rank().corr(pd.Series(d["a"]).rank())), 3)

    return {
        "dates": [str(c["date"]) for c in cache],
        "train_seasons": f"<= {TRAIN_LAST_SEASON}", "test_seasons": f"> {TRAIN_LAST_SEASON}",
        "all": summarize(every),
        "train": summarize(is_train),
        "test": summarize([not t for t in is_train]),
        "by_month": by_month,
        "regional": regional,
        "refit_weights": {c: round(best_w[c], 4) for c in CONDITION},
        "current_weights": {c: GLOBAL_SCORE_WEIGHTS[c] for c in CONDITION},
        "refit_train_rho": round(best_r, 3),
        "powder_overlap_top10": powder_overlap,
    }


# --- PART B --------------------------------------------------------------------

def provider(key: str) -> str:
    return "NWS" if MOUNTAINS[key].get("nws_office") else "Open-Meteo"


def storm_floor(key: str, hours: int) -> float:
    from config import STORM_THRESHOLDS
    floors = {**STORM_THRESHOLDS["min_inches"], **(MOUNTAINS[key].get("storm_floor_inches") or {})}
    return float(floors[min(floors, key=lambda h: abs(h - hours))])


def forecast_frame(db_path: str) -> pd.DataFrame:
    log = forecast_log.read_log(db_path)
    if log.empty:
        return log
    log = (log.sort_values("fetched_at")
              .drop_duplicates(["mountain_key", "as_of", "horizon_hours"], keep="last"))
    rows = []
    for key, g in log.groupby("mountain_key"):
        if key not in MOUNTAINS:
            continue
        obs = pipeline.mountain_observations(MOUNTAINS[key], db_path)
        if obs.empty:
            continue
        snow = obs.set_index("date")["new_snow_24hr"]
        last = obs["date"].max()
        for r in g.itertuples(index=False):
            start = pd.Timestamp(r.as_of)
            days = max(1, math.ceil(r.horizon_hours / 24))
            end = start + pd.Timedelta(days=days)
            if end > last:
                continue
            win = snow[(snow.index > start) & (snow.index <= end)]
            if win.notna().sum() < days:          # a missing day -> can't score it
                continue
            rows.append({"key": key, "as_of": start, "h": int(r.horizon_hours),
                         "pred": float(r.predicted_inches or 0.0),
                         "pct": r.predicted_percentile, "tmax": r.tmax_f,
                         "actual": float(win.sum()), "provider": provider(key),
                         "region": region_for(MOUNTAINS[key])})
    df = pd.DataFrame(rows)
    if not df.empty:
        df["bucket"] = df["h"].map(lambda h: f"{h}h" if h <= 72 else "4-10d")
    return df


def calib(g: pd.DataFrame) -> dict:
    p, a = g["pred"], g["actual"]
    return {"n": int(len(g)), "mtns": int(g["key"].nunique()),
            "sum_pred": round(float(p.sum()), 1), "sum_actual": round(float(a.sum()), 1),
            "actual_over_pred": None if p.sum() == 0 else round(float(a.sum() / p.sum()), 2),
            "mae": round(float((a - p).abs().mean()), 3),
            "mae_zero": round(float(a.abs().mean()), 3),
            "rank_corr": None if p.nunique() < 2 or a.nunique() < 2
            else round(float(p.rank().corr(a.rank())), 3)}


def part_b(db_path: str) -> dict:
    df = forecast_frame(db_path)
    if df.empty:
        return {"note": "no scorable forecast rows"}
    print(f"[B] {len(df)} scorable forecast rows, {df['key'].nunique()} mountains, "
          f"{df['as_of'].min().date()}..{df['as_of'].max().date()}", flush=True)
    out = {"rows": int(len(df)), "span": [str(df['as_of'].min().date()), str(df['as_of'].max().date())]}

    out["calibration"] = {f"{prov} {b}": calib(g) for (prov, b), g in
                          df.groupby(["provider", "bucket"]) if len(g) >= 30}
    out["calibration_by_region_72h"] = {reg: calib(g) for reg, g in
                                        df[df["h"] == 72].groupby("region") if len(g) >= 30}

    # 2. Storm alert rule and stricter variants
    storms = {}
    for h in (24, 72):
        g = df[df["h"] == h].copy()
        g["floor"] = g["key"].map(lambda k: storm_floor(k, h))
        rules = {
            "current (>= floor, pct >= 90)": (g["pred"] >= g["floor"]) & (g["pct"].fillna(0) >= 90),
            ">= 1.25x floor, pct >= 90": (g["pred"] >= 1.25 * g["floor"]) & (g["pct"].fillna(0) >= 90),
            ">= 1.5x floor, pct >= 90": (g["pred"] >= 1.5 * g["floor"]) & (g["pct"].fillna(0) >= 90),
            ">= floor, pct >= 95": (g["pred"] >= g["floor"]) & (g["pct"].fillna(0) >= 95),
        }
        real = g["actual"] >= g["floor"]
        half = g["actual"] >= 0.5 * g["floor"]
        storms[f"{h}h"] = {"real_storms": int(real.sum()), "rows": int(len(g))}
        for name, alert in rules.items():
            n = int(alert.sum())
            storms[f"{h}h"][name] = {
                "alerts": n,
                "storm_followed": None if n == 0 else round(float((alert & real).sum() / n), 2),
                "at_least_half_floor": None if n == 0 else round(float((alert & half).sum() / n), 2),
                "storms_caught": None if real.sum() == 0 else round(float((alert & real).sum() / real.sum()), 2),
            }
    out["storm_alerts"] = storms

    # 3. Rain/snow cutoff: what fell, by forecast high
    cut = {}
    bins = [-100, 32, 35, 38, 41, 200]
    labels = ["<=32F", "32-35F", "35-38F", "38-41F", ">41F"]
    for h in (24, 72):
        g = df[(df["h"] == h) & df["tmax"].notna()].copy()
        g["tb"] = pd.cut(g["tmax"], bins=bins, labels=labels)
        cut[f"{h}h"] = {str(b): {"n": int(len(x)), "mean_pred": round(float(x["pred"].mean()), 2),
                                 "mean_actual": round(float(x["actual"].mean()), 2),
                                 "share_actual_ge_2in": round(float((x["actual"] >= 2).mean()), 3),
                                 "share_actual_ge_6in": round(float((x["actual"] >= 6).mean()), 3)}
                        for b, x in g.groupby("tb", observed=True) if len(x) >= 20}
    out["rain_snow_cutoff"] = cut
    cut_p = {}
    for h in (24, 72):
        for prov, gp in df[(df["h"] == h) & df["tmax"].notna()].groupby("provider"):
            g = gp.copy()
            g["tb"] = pd.cut(g["tmax"], bins=bins, labels=labels)
            cut_p[f"{prov} {h}h"] = {str(b): {"n": int(len(x)), "mean_pred": round(float(x["pred"].mean()), 2),
                                              "mean_actual": round(float(x["actual"].mean()), 2),
                                              "share_actual_ge_2in": round(float((x["actual"] >= 2).mean()), 3),
                                              "share_actual_ge_6in": round(float((x["actual"] >= 6).mean()), 3)}
                                     for b, x in g.groupby("tb", observed=True) if len(x) >= 20}
    out["rain_snow_cutoff_by_provider"] = cut_p

    # 4. Out-of-sample bias correction per provider x bucket
    dates = sorted(df["as_of"].unique())
    split = dates[len(dates) // 2]
    train, test = df[df["as_of"] < split], df[df["as_of"] >= split]
    bc = {}
    for (prov, b), g in test.groupby(["provider", "bucket"]):
        tr = train[(train["provider"] == prov) & (train["bucket"] == b)]
        if len(tr) < 30 or tr["pred"].sum() == 0 or len(g) < 30:
            continue
        mult = float(tr["actual"].sum() / tr["pred"].sum())
        adj = g["pred"] * mult
        bc[f"{prov} {b}"] = {"multiplier": round(mult, 2),
                             "test_mae_raw": round(float((g["actual"] - g["pred"]).abs().mean()), 3),
                             "test_mae_corrected": round(float((g["actual"] - adj).abs().mean()), 3),
                             "test_sum_ratio_raw": None if g["pred"].sum() == 0 else
                             round(float(g["actual"].sum() / g["pred"].sum()), 2),
                             "test_sum_ratio_corrected": None if adj.sum() == 0 else
                             round(float(g["actual"].sum() / adj.sum()), 2)}
    out["bias_correction_oos"] = {"split_date": str(pd.Timestamp(split).date()), "by_group": bc}
    return out


# --- report ----------------------------------------------------------------------

def md_table(d: dict, cols: list[str]) -> str:
    lines = ["| | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for name, row in d.items():
        lines.append(f"| {name} | " + " | ".join(str(row.get(c, "")) for c in cols) + " |")
    return "\n".join(lines)


def report(res: dict) -> str:
    a, b = res.get("A", {}), res.get("B", {})
    out = ["# Research deep dive: predictive skill (generated)", "",
           f"Generated {res['generated']}. Script: `scripts/research_deepdive.py`.", ""]
    if a:
        cols = ["mean_rho", "delta_vs_model", "ci95", "dates_better", "dates_worse", "n_dates"]
        out += ["## A. Live board vs baselines (outcome: realised next-7-day skiability)", "",
                f"{len(a['dates'])} dates ({a['dates'][0]} .. {a['dates'][-1]}).", "",
                "### All dates", md_table(a["all"], cols), "",
                f"### Train seasons ({a['train_seasons']})", md_table(a["train"], cols), "",
                f"### Test seasons ({a['test_seasons']})", md_table(a["test"], cols), "",
                "### Mean rho by month", md_table({str(k): v for k, v in a["by_month"].items()},
                                                   list(next(iter(a["by_month"].values())).keys())), "",
                "### Pooled within-region rho", md_table(a["regional"], ["n", "model", "base_only", "persistence",
                                                                        *CANDIDATES]), "",
                "### Board top-10 that are also top-10 for fresh snow (share)",
                md_table({k: {"overlap": v} for k, v in a.get("powder_overlap_top10", {}).items()}, ["overlap"]), "",
                f"Refit condition weights (train rho {a['refit_train_rho']}): `{a['refit_weights']}`  ",
                f"Current: `{a['current_weights']}`", ""]
    if b and "calibration" in b:
        out += ["## B. Forecast", "", f"{b['rows']} scorable rows, {b['span'][0]} .. {b['span'][1]}.", "",
                "### Calibration by provider x horizon",
                md_table(b["calibration"], ["n", "mtns", "sum_pred", "sum_actual", "actual_over_pred",
                                            "mae", "mae_zero", "rank_corr"]), "",
                "### 72h calibration by region",
                md_table(b["calibration_by_region_72h"], ["n", "sum_pred", "sum_actual",
                                                          "actual_over_pred", "rank_corr"]), ""]
        for h, s in b["storm_alerts"].items():
            rules = {k: v for k, v in s.items() if isinstance(v, dict)}
            out += [f"### Storm alert rules, {h} ({s['real_storms']} real storms in {s['rows']} rows)",
                    md_table(rules, ["alerts", "storm_followed", "at_least_half_floor", "storms_caught"]), ""]
        for h, c in b["rain_snow_cutoff"].items():
            out += [f"### What fell, by forecast high, {h}",
                    md_table(c, ["n", "mean_pred", "mean_actual", "share_actual_ge_2in", "share_actual_ge_6in"]), ""]
        for h, c in b.get("rain_snow_cutoff_by_provider", {}).items():
            out += [f"### What fell, by forecast high, {h}",
                    md_table(c, ["n", "mean_pred", "mean_actual", "share_actual_ge_2in", "share_actual_ge_6in"]), ""]
        bc = b["bias_correction_oos"]
        out += [f"### Bias correction, fit before {bc['split_date']}, scored after",
                md_table(bc["by_group"], ["multiplier", "test_mae_raw", "test_mae_corrected",
                                          "test_sum_ratio_raw", "test_sum_ratio_corrected"]), ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--skip-a", action="store_true")
    args = ap.parse_args(argv)
    res = {"generated": str(date.today())}
    res["B"] = part_b(DB_PATH)
    if not args.skip_a:
        res["A"] = part_a(args.quick)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "deepdive-2026-12.json").write_text(json.dumps(res, indent=2, default=str))
    (OUT / "deepdive-2026-12.md").write_text(report(res))
    print(report(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
