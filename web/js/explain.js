// Plain-language reading of a scorecard, for the detail card.
//
// The scorecard is a pile of percentiles, sub-scores and 0..1 indices that only
// make sense once you know how the scorer works. This module turns each of them
// into a short sentence a first-time visitor understands without a legend:
// "42-inch base: solid cover, most of the mountain should be open." Every
// sentence states only numbers that are on the card and skips any that are null,
// the same rule the server-side commentary follows (ski/commentary_rules.py).
//
// Each factor carries a `tone` (good / ok / bad / info) that the card shows as a
// colored dot. The words always say the same thing, so color is never the only cue.

// Letter -> the word a newcomer reads next to it.
export function gradeWord(grade) {
  const l = (grade || "")[0];
  return { A: "Excellent", B: "Good", C: "Fair", D: "Poor", F: "Bad" }[l] || null;
}

// Some reanalysis grids over glaciers report tens of feet of ice as "snow depth".
// Above this, don't quote the number as a base (same guard as the commentary).
const MAX_PLAUSIBLE_BASE_IN = 250;

const inches = n => {
  const r = Math.round(n);
  return `${r} inch${r === 1 ? "" : "es"}`;
};
const inch = n => `${Math.round(n)}"`;

// Percentile (0-100, vs this mountain's own past seasons) -> plain phrase.
function seasonPhrase(p) {
  if (p >= 85) return ["Way above normal", "good"];
  if (p >= 65) return ["Above normal", "good"];
  if (p >= 40) return ["About normal", "ok"];
  if (p >= 20) return ["Below normal", "ok"];
  return ["Way below normal", "bad"];
}

// "better than 72% of past seasons" reads cleaner than "72nd percentile".
function vsPast(p) {
  const n = Math.round(p);
  if (n >= 99) return "more snow than any past season on record here at this date";
  if (n <= 1) return "less snow than any past season on record here at this date";
  return `more snow than ${n}% of past seasons here by this date`;
}

function baseFactor(depth) {
  if (depth == null) return null;
  if (depth > MAX_PLAUSIBLE_BASE_IN)
    return { k: "Snow on the ground", tone: "good", v: "Very deep",
             t: "This station sits on glacier terrain, so the reading is mostly year-round ice and snow. Coverage isn't a concern." };
  if (depth < 1)
    return { k: "Snow on the ground", tone: "bad", v: "None",
             t: "No measurable snow on the ground at the station." };
  if (depth < 12)
    return { k: "Snow on the ground", tone: "bad", v: `${inch(depth)} base`,
             t: "That's thin. Expect limited runs, mostly groomed and man-made snow, and rocks off the trail." };
  if (depth < 24)
    return { k: "Snow on the ground", tone: "ok", v: `${inch(depth)} base`,
             t: "Enough for groomed runs, but steeper and off-trail terrain may still be thin." };
  if (depth < 48)
    return { k: "Snow on the ground", tone: "good", v: `${inch(depth)} base`,
             t: "Solid cover. Most of the mountain should be skiable." };
  return { k: "Snow on the ground", tone: "good", v: `${inch(depth)} base`,
           t: "A deep base, with good coverage nearly everywhere." };
}

function freshFactor(c) {
  const wk = c.fresh_7d, d3 = c.fresh_72h;
  if (wk == null) return null;
  const recent = d3 != null && d3 >= 1 && d3 < wk - 0.5
    ? ` ${inches(d3)} of it fell in the last 3 days.`
    : d3 != null && d3 >= 1 ? " Nearly all of it fell in the last 3 days." : "";
  if (wk < 1)
    return { k: "New snow", tone: "bad", v: "None this week",
             t: "No new snow in the past week, so expect packed, groomed or skied-out snow rather than powder." };
  if (wk < 4)
    return { k: "New snow", tone: "ok", v: `${inch(wk)} this week`,
             t: `A freshen-up, not a powder day.${recent}` };
  if (wk < 10)
    return { k: "New snow", tone: "good", v: `${inch(wk)} this week`,
             t: `A decent refresh of the surface.${recent}` };
  if (wk < 20)
    return { k: "New snow", tone: "good", v: `${inch(wk)} this week`,
             t: `A good dump of fresh snow.${recent}` };
  return { k: "New snow", tone: "good", v: `${inch(wk)} this week`,
           t: `A big week of snow.${recent}` };
}

// The surface: is the snow that's there actually nice to ski? Worst problem wins,
// in the same order the scorer and commentary rank them.
function surfaceFactor(card) {
  const ski = card.skiability || {}, ol = card.outlook || {}, c = card.conditions || {};
  const fresh = c.fresh_7d || 0;
  if ((ol.refreeze_index || 0) >= 0.5 || (ski.buried_crust || 0) >= 0.5)
    return { k: "Snow surface", tone: "bad", v: "Firm, crusty",
             t: (ski.buried_crust || 0) >= 0.5 && (ol.refreeze_index || 0) < 0.5
               ? "An old rain or melt crust sits under the newer snow, so it can feel firm and grabby underneath."
               : "A recent warm spell melted the surface and it froze again. Expect hard, crusty snow until new snow covers it." };
  if ((ski.wind_scour || 0) >= 0.4)
    return { k: "Snow surface", tone: "bad", v: "Wind-blown",
             t: `Strong wind${ski.wind_sustained_mph ? ` (around ${ski.wind_sustained_mph} mph)` : ""} has blown the fresh snow around: scraped-off in exposed spots, packed into drifts in others.` };
  if ((ol.thaw_index || 0) >= 0.5)
    return { k: "Snow surface", tone: "bad", v: "Warming up",
             t: "Warm weather or rain is on the way, which will turn the snow heavy and wet." };
  const d = ski.new_snow_density;
  if (d != null && d >= 0.15 && fresh >= 1)
    return { k: "Snow surface", tone: "ok", v: "Heavy, wet",
             t: "The new snow fell heavy and wet rather than light and fluffy. Skiable, but harder work than powder." };
  if (d != null && d <= 0.09 && fresh >= 3)
    return { k: "Snow surface", tone: "good", v: "Light, dry",
             t: "The new snow fell cold, light and dry: the good, fluffy kind." };
  const q = ski.quality_factor;
  if (q != null && q < 0.85)
    return { k: "Snow surface", tone: "ok", v: "Some issues",
             t: "The surface isn't in top shape, which pulls the grade down a bit from what the snow totals alone would earn." };
  if (q != null && q >= 0.95 && fresh >= 1)
    return { k: "Snow surface", tone: "good", v: "In good shape",
             t: "No crust, wind damage or warm spell to worry about: the snow should ski the way the numbers suggest." };
  return null;
}

function seasonFactor(card) {
  const g = (card.grades || {}).season;
  if (!g || g.percentile == null) return null;
  const [phrase, tone] = seasonPhrase(g.percentile);
  return { k: "This season", tone, v: phrase,
           t: `${vsPast(g.percentile)[0].toUpperCase()}${vsPast(g.percentile).slice(1)}.${g.low_confidence ? " This station's record is short, so treat that loosely." : ""}` };
}

function comingFactor(card) {
  const hs = card.forecast_horizons || [];
  const f = card.forecast;
  // The biggest near-term window is the headline; fall back to the pinned storm.
  let best = null;
  hs.forEach(h => { if (h.inches != null && (!best || h.inches > best.inches)) best = { inches: h.inches, hours: h.horizon_hours, pct: h.percentile }; });
  if (!best && f && f.inches != null) best = { inches: f.inches, hours: f.window_hours, pct: f.percentile };
  if (!best) return null;
  const when = best.hours <= 24 ? "in the next day" : `over the next ${Math.round(best.hours / 24)} days`;
  if (best.inches < 1)
    return { k: "Coming up", tone: "info", v: "Dry spell",
             t: "Little to no snow in the forecast for the next few days." };
  const big = best.pct != null && best.pct >= 90 ? " That's a big storm by this mountain's standards." : "";
  return { k: "Coming up", tone: best.inches >= 6 ? "good" : "info",
           v: `${inch(best.inches)} on the way`,
           t: `Expected ${when}.${big}` };
}

// The ordered "why" list for an in-season card.
export function factors(card) {
  const c = card.conditions || {};
  const depth = c.base_depth != null ? c.base_depth : card.cover_depth;
  return [baseFactor(depth), freshFactor(c), surfaceFactor(card), seasonFactor(card), comingFactor(card)]
    .filter(Boolean);
}

// Pre-season: what matters is how much snow has built up, and what's coming.
export function preseasonFactors(card) {
  const c = card.conditions || {};
  const depth = card.cover_depth != null ? card.cover_depth : c.base_depth;
  const out = [];
  if (depth != null)
    out.push({ k: "Snow so far", tone: depth >= 24 ? "good" : depth >= 8 ? "ok" : "bad",
               v: `${inch(depth)} on the ground`,
               t: depth >= 24 ? "A strong head start before opening."
                : depth >= 8 ? "A start, but more is needed before opening."
                : "The season still needs a lot more snow." });
  const f = freshFactor(c);
  if (f) out.push(f);
  const n = comingFactor(card);
  if (n) out.push(n);
  return out;
}

// Current weather as a short readable line.
export function weatherLine(wx) {
  if (!wx) return null;
  const bits = [];
  if (wx.temperature_f != null) bits.push(`${wx.temperature_f}°F`);
  if (wx.wind_mph != null) {
    const w = wx.wind_mph;
    bits.push(w < 10 ? "light wind" : w < 20 ? `breezy (${w} mph)` : w < 30 ? `windy (${w} mph)` : `very windy (${w} mph), some lifts may close`);
  }
  if (wx.sky_cover_pct != null) {
    const s = wx.sky_cover_pct;
    bits.push(s < 25 ? "sunny" : s < 60 ? "partly cloudy" : s < 85 ? "mostly cloudy" : "overcast");
  }
  return bits.length ? bits.join(" · ") : null;
}

// A percentile vs the other open mountains -> words.
export function standing(p) {
  if (p >= 90) return "Top 10%";
  if (p >= 75) return "Top 25%";
  if (p >= 55) return "Above average";
  if (p >= 45) return "Average";
  if (p >= 25) return "Below average";
  return "Bottom 25%";
}

// Same, for a mountain vs its own past seasons (grade cells in "Behind the numbers").
export function vsOwnHistory(p) {
  if (p == null) return "";
  const n = Math.round(p);
  return `better than ${n}% of past years here`;
}

// -- why it ranks below a neighbour --------------------------------------------
// The regional rank blends absolute inputs, each percentile-ranked across every
// mountain open right now, with these weights (mirrors config.GLOBAL_SCORE_WEIGHTS;
// keep in step). Explaining a rank gap = which inputs the higher mountain wins,
// weighted by how much each counts.
const RANK_INPUTS = [
  // [row field, weight, what more of it means, unit formatter]
  ["abs_base_in",             0.2168, "a deeper base",                v => `${Math.round(v)}"`],
  ["abs_fresh_in",            0.1899, "more fresh snow lately",       v => `${Math.round(v)}"`],
  ["abs_quality",             0.1448, "better snow quality",          v => `${Math.round(v)}/100`],
  ["abs_forecast_in",         0.1200, "more snow on the way",         v => `${Math.round(v)}"`],
  ["abs_season_in",           0.1085, "more snow this season",        v => `${Math.round(v)}"`],
  ["abs_vertical_ft",         0.077,  "more vertical drop",           v => `${Math.round(v).toLocaleString()} ft`],
  ["abs_pct_advanced_expert", 0.077,  "more expert terrain",          v => `${Math.round(v)}% expert`],
  ["abs_acres",               0.066,  "more skiable terrain",         v => `${Math.round(v).toLocaleString()} acres`],
];
const SIZE_FIELDS = new Set(["abs_vertical_ft", "abs_pct_advanced_expert", "abs_acres"]);
const INCH_FIELDS = new Set(["abs_base_in", "abs_fresh_in", "abs_forecast_in", "abs_season_in"]);

function pctIn(v, pool, field) {
  const xs = pool.map(m => m[field]).filter(x => x != null);
  return xs.length ? 100 * xs.filter(x => x < v).length / xs.length : null;
}

const short = name => String(name).split(",")[0].trim();
const list = xs => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;

// `row` ranks below `above` in its region. `pool`: every mountain open now (the
// population the ranking percentiles are taken over). Returns a factor entry for
// the card's "why" list, or null when there's nothing honest to say.
export function rankGap(row, above, leader, pool, regionName) {
  if (!row || !above || row.regional_score == null || above.regional_score == null) return null;
  const me = short(row.name), them = short(above.name);
  const theirs = [], mine = [];
  for (const [field, w, phrase, fmt] of RANK_INPUTS) {
    const a = row[field], b = above[field];
    if (a == null || b == null || a === b) continue;
    const pa = pctIn(a, pool, field), pb = pctIn(b, pool, field);
    if (pa == null || pb == null) continue;
    const gap = w * (pb - pa);                       // >0: counts in their favour
    // A couple of inches either way is a real input to the ranking, but say so
    // honestly rather than make 1" vs 0" sound like a dump.
    const slight = INCH_FIELDS.has(field) && Math.abs(b - a) < 2 ? "slightly " : "";
    const item = { field, gap, phrase: slight + phrase, them: fmt(b), me: fmt(a) };
    if (gap >= 1) theirs.push(item);
    else if (gap <= -1) mine.push(item);
  }
  theirs.sort((x, y) => y.gap - x.gap);
  mine.sort((x, y) => x.gap - y.gap);

  const sentences = [];
  if (theirs.length) {
    const top = theirs.slice(0, 2).map(t => `${t.phrase} (${t.them} vs ${t.me})`);
    sentences.push(`${them} ranks higher because it has ${list(top)}.`);
  } else {
    sentences.push(`${them} edges it out on a mix of small differences; the two are close.`);
  }
  if (mine.length) {
    const best = mine[0];
    const snowWins = theirs.length && !SIZE_FIELDS.has(theirs[0].field);
    sentences.push(`${me} has ${best.phrase} (${best.me} vs ${best.them})`
      + (snowWins && SIZE_FIELDS.has(best.field)
        ? ", but today's snow counts for more of the ranking than mountain size."
        : ", but not by enough to make up the difference."));
  }
  // Rank and letter grade measure different things: the letter is today's skiing
  // alone, the rank also weighs the season, the forecast and the mountain itself.
  const order = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"];
  const gi = order.indexOf(row.grade), ga = order.indexOf(above.grade);
  if (gi >= 0 && ga >= 0 && gi < ga)
    sentences.push(`${me} has the better grade today (${row.grade} vs ${above.grade}), `
      + "but the ranking also weighs the season so far, the forecast and the mountain itself.");
  if (leader && leader.key !== above.key)
    sentences.push(`${short(leader.name)} leads ${regionName}.`);
  const v = above._miles != null
    ? `#${above._rank}, ${above._miles} mi away` : `${them} is #${above._rank}`;
  return { k: `Ranked below ${them}`, tone: "info", v,
           t: sentences.join(" ") };
}
