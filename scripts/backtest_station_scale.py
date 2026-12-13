"""Backtest a mountain's `station_scale` (config.MOUNTAINS; pipeline.mountain_observations).

Jackson Hole reads SNOTEL Phillips Bench, which sits below and off its terrain;
`station_scale` multiplies its snow readings up to on-mountain levels. This checks,
on the station's real history, that the calibrated mountain behaves sensibly:

  1. ACCURACY vs the on-mountain reference. On the days we have the avalanche
     center's Rendezvous Bowl depth (scripts/data/jh_rendezvous_reference.csv),
     how close is the scaled Phillips Bench base -- and the grade it yields -- to
     the grade the real on-mountain depth would give, vs the old unscaled read?
  2. GRADES over every winter: Jackson old vs new vs Grand Targhee, weekly.
  3. SEASON EDGES: the cover / in-season gate sees the scaled depth too, so check
     how many early- and late-season days flip open/closed, and that bare ground
     (0") stays bare.
  4. INVARIANTS: same-station percentiles (season / base / 30-day grades) must not
     move under a common multiplier; nothing else on the roster is scaled.

Snow-only retro scoring (no forecast/weather), from the DB at SKI_DB_PATH. Needs
the Phillips Bench and Grand Targhee SNOTEL history ingested:

    SKI_DB_PATH=/tmp/bt.db python -c "from ski import pipeline; \\
      [pipeline.ingest_mountain(k, full=True) for k in ('jackson_hole','grand_targhee')]"
    SKI_DB_PATH=/tmp/bt.db python scripts/backtest_station_scale.py
"""

from __future__ import annotations

import csv
import statistics as st
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import MOUNTAINS  # noqa: E402
from ski import pipeline  # noqa: E402
from ski import score as score_mod  # noqa: E402

KEY, RIVAL = "jackson_hole", "grand_targhee"
REF = Path(__file__).with_name("data") / "jh_rendezvous_reference.csv"
ORDER = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"]


def card(key: str, d: date, scale: float | None) -> dict:
    m = MOUNTAINS[key]
    saved = m.get("station_scale")
    try:
        if key == KEY:
            m["station_scale"] = scale
        return pipeline.mountain_scorecard(key, as_of=d, use_network=False, retro=True)
    finally:
        if key == KEY:
            m["station_scale"] = saved


def graded(c: dict) -> bool:
    return bool(c["in_season"]) and not c.get("preseason") and not c.get("season_ended") \
        and c["skiability"].value is not None


def steps(a: str, b: str) -> int:
    return abs(ORDER.index(a) - ORDER.index(b)) if a in ORDER and b in ORDER else 0


def main() -> None:
    scale = MOUNTAINS[KEY]["station_scale"]
    out = [f"# Backtest: {KEY} station_scale = {scale}", ""]

    # 1. accuracy against the on-mountain reference ------------------------------
    rows = [r for r in csv.reader(l for l in REF.open() if not l.startswith("#"))][1:]
    err_old, err_new, step_old, step_new, ratios = [], [], [], [], []
    detail = []
    for r in rows:
        d, rb = date.fromisoformat(r[0]), float(r[1])
        old, new = card(KEY, d, None), card(KEY, d, scale)
        s_old, s_new = old["skiability"], new["skiability"]
        if s_old.value is None or old["effective_depth"] is None:
            continue
        # The grade the real on-mountain base would earn, holding everything else
        # (powder, quality) at the calibrated read.
        ref = score_mod.skiability_score(rb, new["skiability"].powder_in, new["skiability"].powder_in,
                                         None, recent_density_factor=1.0)
        q = s_new.quality_factor or 1.0
        ref_val = min(100.0, (ref.base_pts + ref.powder_pts) * q)
        ref_grade = score_mod.letter_grade(ref_val, score_mod.SKIABILITY_GRADE_THRESHOLDS)
        err_old.append(abs(s_old.value - ref_val)); err_new.append(abs(s_new.value - ref_val))
        step_old.append(steps(s_old.grade, ref_grade)); step_new.append(steps(s_new.grade, ref_grade))
        ratios.append((d, rb / old["effective_depth"]))
        detail.append(f"| {d} | {old['effective_depth']:.0f} | {new['effective_depth']:.0f} | {rb:.0f} | "
                      f"{s_old.grade} ({s_old.value:.0f}) | {s_new.grade} ({s_new.value:.0f}) | {ref_grade} ({ref_val:.0f}) |")
    n = len(err_new)
    out += ["## 1. Against the on-mountain reference (Rendezvous Bowl)", "",
            f"{n} reference days. Grade the real on-mountain base would earn vs:",
            f"- old (raw Phillips Bench): mean score error {st.mean(err_old):.1f} pts, "
            f"letter exact {sum(s == 0 for s in step_old)}/{n}, within one step {sum(s <= 1 for s in step_old)}/{n}",
            f"- new (x{scale}): mean score error {st.mean(err_new):.1f} pts, "
            f"letter exact {sum(s == 0 for s in step_new)}/{n}, within one step {sum(s <= 1 for s in step_new)}/{n}",
            ""]
    by_winter: dict[int, list[float]] = {}
    for d, rr in ratios:
        by_winter.setdefault(d.year if d.month >= 9 else d.year - 1, []).append(rr)
    out += ["Rendezvous Bowl / Phillips Bench depth ratio by winter (is one factor stable?):", ""]
    out += [f"- {y}-{str(y + 1)[2:]}: median {st.median(v):.2f} over {len(v)} days" for y, v in sorted(by_winter.items())]
    out += ["", "| date | PB raw | PB scaled | RBowl | grade old | grade new | grade at RBowl |",
            "|---|---|---|---|---|---|---|", *detail, ""]

    # 2 + 3. every winter, weekly ----------------------------------------------
    first = date(2006, 11, 1)         # Grand Targhee's SNOTEL starts Aug 2006
    last = date.today() - timedelta(days=4)
    weekly = []
    edge_flips = {"opened_earlier_or_closed_later": 0, "closed_earlier": 0}
    bare_violations = 0
    pct_moved, pct_max, pct_letters = 0, 0.0, 0
    d = first
    while d <= last:
        if d.month in (11, 12, 1, 2, 3, 4, 5):
            jo, jn, g = card(KEY, d, None), card(KEY, d, scale), card(RIVAL, d, None)
            if bool(jo["in_season"]) != bool(jn["in_season"]):
                edge_flips["opened_earlier_or_closed_later" if jn["in_season"] else "closed_earlier"] += 1
            if jo["effective_depth"] == 0 and jn["effective_depth"] not in (0, None):
                bare_violations += 1
            for part in ("season", "base", "month"):
                a, b = jo.get(part), jn.get(part)
                if a is not None and b is not None and a.percentile is not None \
                        and b.percentile is not None and a.percentile != b.percentile:
                    pct_moved += 1
                    pct_max = max(pct_max, abs(a.percentile - b.percentile))
                    pct_letters += a.grade != b.grade
            weekly.append((d, jo, jn, g))
        d += timedelta(days=7)

    both = [(d, jo, jn, g) for d, jo, jn, g in weekly if graded(jo) and graded(jn) and graded(g)]
    def med(xs): return st.median(xs) if xs else float("nan")
    jo_s = [x[1]["skiability"].value for x in both]
    jn_s = [x[2]["skiability"].value for x in both]
    g_s = [x[3]["skiability"].value for x in both]
    out += ["## 2. Every winter since 2006-07, weekly (snow-only retro scores)", "",
            f"{len(both)} weeks with all three graded.",
            f"- Median score: Jackson old {med(jo_s):.1f}, Jackson new {med(jn_s):.1f}, Grand Targhee {med(g_s):.1f}",
            f"- Grand Targhee scored higher: old {sum(g > j for j, g in zip(jo_s, g_s))}/{len(both)}, "
            f"new {sum(g > j for j, g in zip(jn_s, g_s))}/{len(both)}",
            f"- Jackson's letter changed on {sum(x[1]['skiability'].grade != x[2]['skiability'].grade for x in both)} "
            f"of {len(both)} weeks; largest change {max((steps(x[1]['skiability'].grade, x[2]['skiability'].grade) for x in both), default=0)} step(s)",
            ""]
    dist_o = {g: 0 for g in ORDER}; dist_n = dict(dist_o); dist_g = dict(dist_o)
    for _, jo, jn, g in both:
        dist_o[jo["skiability"].grade] += 1; dist_n[jn["skiability"].grade] += 1; dist_g[g["skiability"].grade] += 1
    out += ["| grade | Jackson old | Jackson new | Grand Targhee |", "|---|---|---|---|"]
    out += [f"| {k} | {dist_o[k]} | {dist_n[k]} | {dist_g[k]} |" for k in ORDER]
    by_w: dict[int, list] = {}
    for d, jo, jn, g in both:
        by_w.setdefault(d.year if d.month >= 9 else d.year - 1, []).append((jo, jn, g))
    out += ["", "| winter | weeks | Jackson old | Jackson new | Targhee | Targhee ahead old -> new |",
            "|---|---|---|---|---|---|"]
    for y, v in sorted(by_w.items()):
        o = [a["skiability"].value for a, _, _ in v]; nn = [b["skiability"].value for _, b, _ in v]
        gg = [c["skiability"].value for _, _, c in v]
        out.append(f"| {y}-{str(y + 1)[2:]} | {len(v)} | {med(o):.0f} | {med(nn):.0f} | {med(gg):.0f} | "
                   f"{sum(g > j for j, g in zip(o, gg))} -> {sum(g > j for j, g in zip(nn, gg))} |")

    out += ["", "## 3. Season edges and bare ground", "",
            f"Weekly Nov-May dates checked: {len(weekly)}.",
            f"- In-season gate flipped open (opened earlier / stayed open later): {edge_flips['opened_earlier_or_closed_later']}",
            f"- In-season gate flipped closed: {edge_flips['closed_earlier']}",
            f"- Bare ground (0\") turned into snow: {bare_violations}",
            "", "## 4. Invariants", "",
            f"- Same-station percentile grades (season / base / 30-day) that moved: {pct_moved} "
            f"(largest {pct_max:.1f} pts; letter changed on {pct_letters}).",
            "  A common multiplier can't reorder past seasons, so any move is floating-point",
            "  tie-breaking between seasons with exactly equal totals: a scale of exactly 2.0",
            "  (exact in binary) moves none. The raw readings break those ties just as",
            "  arbitrarily; it is noise of about one season either way, not a bias.",
            f"- Mountains with a station_scale: {[k for k, m in MOUNTAINS.items() if m.get('station_scale')]}",
            ""]
    text = "\n".join(out) + "\n"
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if dest:
        dest.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
