// The detail card: a mountain's scorecard, shown in a dialog over the map.
// Written for a first-time visitor: the grade with a plain word beside it, where
// it ranks, a factor-by-factor "why" in sentences (see explain.js), the forecast,
// how it compares with other open mountains, and the raw scoring detail tucked
// into a closed "Behind the numbers" section.

import { loadCard, loadTripPattern } from "./api.js";
import { colorFor, badgeSVG, naColor, letterFor } from "./grades.js";
import { state, skiableNow } from "./state.js";
import { announce, focusSilently } from "./a11y.js";
import { gradeWord, factors, preseasonFactors, weatherLine, standing, vsOwnHistory, rankGap } from "./explain.js";
import { makeSheet, safeInsets } from "./sheet.js";
import { followButton } from "./alerts.js";

let panel = null;         // the card itself: shown, hidden and resized
let el = null;            // its contents, replaced on each render
let sheet = null;
let lastFocus = null;      // element to restore focus to on close
let reqToken = 0;          // guards against a slow load overwriting a newer one

export function initCard() {
  panel = document.getElementById("detail");
  el = document.getElementById("detail-body");
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && !panel.hidden) close();
  });
  // On a phone the card opens partway, so the pin stays in view above it.
  sheet = makeSheet(panel, [document.getElementById("detail-grip")], {
    snapHeights: () => {
      const vh = window.innerHeight;
      return [Math.round(vh * 0.55), vh - safeInsets().top - 12];
    },
    onClose: close,
  });
}

export async function openCard(key, { network = false } = {}) {
  lastFocus = document.activeElement;
  panel.hidden = false;
  sheet.snapTo(0);
  const row = state.byKey[key];
  const token = ++reqToken;
  // Future (trip) and historical dates both render a compact card straight from the
  // roster row -- no per-date card files. The row carries the trip breakdown. The
  // token still guards trip cards: Part 1 of the commentary loads asynchronously
  // (static mode fetches a per-mountain file), and a fast subsequent click must not
  // let a stale fetch overwrite the card that's now showing.
  if (state.tripDate) { el.dataset.key = key; renderTripCard(row, key, token); return; }
  // Historical dates have no per-date card file (that'd be 79 x N files); render a
  // compact card straight from the roster row, which already carries the grades.
  if (state.histDate) { el.dataset.key = key; renderHistCard(row, key); return; }
  if (el.dataset.key !== key) {
    el.innerHTML = `<div class="placeholder">Loading ${row ? escapeHTML(row.name) : key}…</div>`;
  }
  el.dataset.key = key;
  try {
    const card = await loadCard(key, { network });
    if (token !== reqToken || state.selected !== key) return;   // superseded
    render(card, key);
  } catch {
    if (token === reqToken) el.innerHTML = '<div class="placeholder">Failed to load.</div>';
  }
}

export function close() {
  if (!panel || panel.hidden) return;
  panel.hidden = true;
  el.dataset.key = "";
  state.selected = null;
  document.querySelectorAll('.item[aria-selected="true"]')
    .forEach(li => li.setAttribute("aria-selected", "false"));
  if (lastFocus) focusSilently(lastFocus);
}

// The region block. Live cards carry `card.region`; static cards don't (region
// rank is cohort-derived), so we build it from the current roster row -- which
// also guarantees the card always agrees with the pin, per profile.
function regionBlock(card, key) {
  if (card.region) return card.region;
  const row = state.byKey[key];
  if (!row) return { name: "region", score: null, grade: null, cohort_size: 1 };
  const cohort = state.scores.filter(m => m.region === row.region && m.score != null).length;
  return { name: row.region, score: row.region_score, grade: row.region_grade,
           cohort_size: cohort || 1 };
}

function scoreTile(label, sublabel, grade, value, valueSuffix, size = 34) {
  return `<div class="side">
    <div class="lbl">${label}</div>
    <div class="score-row">
      <span class="badge">${badgeSVG(grade || "—", grade || "—", { size })}</span>
      <span class="num">${value != null ? value : "—"}<span>${value != null ? valueSuffix : ""}</span></span>
    </div>
    <div class="of">${sublabel}</div>
  </div>`;
}

// Rank of `row` within `pool` by `field` (higher value = better, #1 = best).
// Ranks only rows that have a value; returns null when this row has none.
function rankBy(row, pool, field) {
  if (!row || row[field] == null) return null;
  const vals = pool.filter(m => m[field] != null);
  if (!vals.length) return null;
  const better = vals.filter(m => m[field] > row[field]).length;
  return { rank: better + 1, total: vals.length };
}

// -- the today card ----------------------------------------------------------
// Laid out for someone who has never seen the app: one big grade with a word
// next to it ("B+ · Good skiing"), where it ranks, then a plain-language "Why"
// section that explains the grade factor by factor. Everything the old card
// showed as percentiles and sub-score bars is still here, but phrased in words,
// and the deepest numbers sit in a closed "Behind the numbers" section at the end.

const TONE_LABEL = { good: "good", ok: "so-so", bad: "a drag on the grade", info: "" };
// Tone dots borrow the grade palette so "good" here is the same green as an A pin.
function toneColor(tone) {
  return { good: colorFor("A"), ok: colorFor("C"), bad: colorFor("F") }[tone] || "var(--text-faint)";
}

// The hero: grade badge, what it means in a word, and where it ranks.
function hero(card, key) {
  const ski = card.skiability || {};
  const row = state.byKey[key];
  const r = regionBlock(card, key);
  const pre = card.preseason, over = card.season_over;

  if (over) {
    return `<div class="hero-card">
      <span class="badge">${badgeSVG("—", "—", { size: 52 })}</span>
      <div class="hero-txt">
        <div class="verdict">Season over</div>
        <div class="hero-sub">${card.cover_depth != null ? `${card.cover_depth}" of snow left, ` : ""}but the season usually ends around ${over.ended}. Check with the resort in case it's running late.</div>
      </div></div>`;
  }
  if (pre) {
    return `<div class="hero-card">
      <span class="badge is-preseason" style="--grade-color:${colorFor(pre.grade)}">${badgeSVG(pre.grade, pre.grade, { size: 52 })}</span>
      <div class="hero-txt">
        <div class="verdict">Not open yet</div>
        <div class="hero-sub">Usually opens around ${pre.opens}. The ${pre.grade} grades the early snow, not the skiing.</div>
      </div></div>`;
  }
  if (card.in_season === false || ski.grade == null) {
    return `<div class="hero-card">
      <span class="badge">${badgeSVG("—", "—", { size: 52 })}</span>
      <div class="hero-txt">
        <div class="verdict">${card.in_season === false ? "Off-season" : "Not graded"}</div>
        <div class="hero-sub">${card.in_season === false ? "Not enough snow to ski right now." : "Not enough recent data to grade today."}</div>
      </div></div>`;
  }

  const gRegion = row ? rankBy(row, state.scores.filter(m => m.region === row.region), "regional_score") : null;
  const gGlobal = rankBy(row, state.scores, "global_score");
  const ranks = [];
  if (gRegion) ranks.push(`<b>#${gRegion.rank}</b> of ${gRegion.total} in ${escapeHTML(r.name)}`);
  if (gGlobal) ranks.push(`#${gGlobal.rank} of ${gGlobal.total} worldwide`);
  const word = gradeWord(ski.grade);
  return `<div class="hero-card">
    <span class="badge">${badgeSVG(ski.grade, ski.grade, { size: 52 })}</span>
    <div class="hero-txt">
      <div class="verdict">${word ? `${word} skiing` : ski.grade}</div>
      <div class="hero-sub">${ski.score != null ? `Scores ${Math.round(ski.score)} out of 100 today` : ""}</div>
      ${card.open_on_snowmaking ? `<div class="hero-sub">Open on man-made snow. The weather station is in the valley, so this grade counts natural snow only.</div>` : ""}
      ${ranks.length ? `<div class="hero-rank">${ranks.join(" · ")}</div>` : ""}
    </div></div>`;
}

function factorList(list) {
  if (!list.length) return "";
  return `<ul class="factors">${list.map(f => `
    <li class="factor">
      <span class="dot" style="background:${toneColor(f.tone)}" aria-hidden="true"></span>
      <div>
        <div class="f-head"><span class="f-k">${f.k}</span><span class="f-v">${escapeHTML(f.v)}</span>${TONE_LABEL[f.tone] ? `<span class="sr-only"> (${TONE_LABEL[f.tone]})</span>` : ""}</div>
        <p class="f-t">${escapeHTML(f.t)}</p>
      </div>
    </li>`).join("")}</ul>`;
}

// The forecast as a small plain table: "Next 3 days · 8 inches".
function forecastBlock(card) {
  const hs = (card.forecast_horizons || []).filter(h => h.inches != null);
  const ol = card.outlook || {};
  const mr = ol.medium_range;
  const f = card.forecast;
  const rows = [];
  const span = h => h <= 24 ? "Next 24 hours" : `Next ${Math.round(h / 24)} days`;
  if (hs.length) hs.forEach(h => rows.push([span(h.horizon_hours), `${h.inches}"`]));
  else if (f && f.inches != null) rows.push([span(f.window_hours), `${f.inches}"`]);
  if (mr) rows.push([`Days 4–${Math.round(mr.horizon_hours / 24)}`,
    `${mr.low_in}–${mr.high_in}"${mr.mid_in != null ? ` <small>likely ~${mr.mid_in}"</small>` : ""}`]);
  if (!rows.length) return "";
  return `<div class="sec">Snow forecast</div>
    <div class="fc-table${f && f.alert ? " is-alert" : ""}">
      ${rows.map(([k, v]) => `<div class="fc-row"><span>${k}</span><span>${v}</span></div>`).join("")}
    </div>
    ${f && f.alert ? `<p class="fc-note">⚠ A storm alert is on: that's a lot of snow for this mountain.</p>` : ""}`;
}

// Warnings that change what the day will feel like, phrased as advice.
function warnings(card) {
  const ol = card.outlook || {};
  let html = "";
  if (ol.thaw_index != null && ol.thaw_index >= 0.15) {
    const bits = [];
    if (ol.rain_72h_in >= 0.1) bits.push(`${ol.rain_72h_in}" of rain`);
    if (ol.tmax_72h_f > 40) bits.push(`highs up to ${ol.tmax_72h_f}°F`);
    html += `<div class="note warn"><b>Warm spell coming.</b> ${bits.length ? `Expect ${bits.join(" and ")} in the next 3 days, which` : "Warmer weather in the next 3 days"} will make the snow heavy and wet.</div>`;
  }
  if (ol.refreeze_index != null && ol.refreeze_index >= 0.15 && ol.refreeze_index < 0.5)
    html += `<div class="note warn"><b>Possible crust.</b> Snow that melted recently has refrozen and no new snow has covered it yet, so some slopes may be hard and icy.</div>`;
  if (card.stale)
    html += `<div class="note warn"><b>Data may be out of date.</b> The snow station here hasn't reported${card.data_age_days != null ? ` in ${card.data_age_days} days` : " recently"}.</div>`;
  return html;
}

// -- how it compares ----------------------------------------------------------
// WHY this mountain sits where it does on the leaderboard. The ranking blends two
// things: Snow conditions (most of the weight) and Mountain character (size and
// steepness, a smaller vote). Each driver is ranked against every mountain that's
// open right now, the same population the scorer uses, and shown as a bar plus a
// word ("Top 10%") instead of a raw percentile. Drivers with no value drop out.
const RANK_DRIVERS = [
  ["Snow", "counts the most", [
    ["Snow depth", "abs_base_in"],
    ["Fresh snow", "abs_fresh_in"],
    ["Season snowfall", "abs_season_in"],
    ["Snow quality", "abs_quality"],
    ["Holds up between storms", "abs_preservation"],
  ]],
  ["The mountain itself", "counts a little", [
    ["Vertical drop", "abs_vertical_ft"],
    ["Expert terrain", "abs_pct_advanced_expert"],
    ["Size", "abs_acres"],
  ]],
];

// Mirror grading.percentile_rank: percent of the in-season field STRICTLY below.
function _pctRank(v, others) {
  const xs = others.filter(x => x != null && !Number.isNaN(x));
  if (!xs.length) return null;
  return Math.round(100 * xs.filter(x => x < v).length / xs.length);
}

function rankBreakdown(key) {
  const row = state.byKey[key];
  if (!row) return "";
  const pool = state.scores.filter(m => skiableNow(m) && m.key !== key);
  if (pool.length < 3) return "";
  const groups = RANK_DRIVERS.map(([title, sub, defs]) => {
    const bars = defs.map(([label, field]) => {
      if (row[field] == null) return "";
      const p = _pctRank(row[field], pool.map(m => m[field]));
      if (p == null) return "";
      return `<div class="rb-row"><span class="rb-k">${label}</span>
        <div class="bar" role="img" aria-label="${standing(p)}"><i style="width:${Math.max(3, p)}%"></i></div>
        <span class="rb-v">${standing(p)}</span></div>`;
    }).filter(Boolean).join("");
    return bars
      ? `<div class="rb-group"><div class="rb-hd">${title} <small>${sub}</small></div>${bars}</div>`
      : "";
  }).filter(Boolean).join("");
  if (!groups) return "";
  return `<div class="sec">Compared with other open mountains</div>
    <div class="rank-break">${groups}</div>`;
}

// -- behind the numbers --------------------------------------------------------
// The raw scoring detail, closed by default. Everything is labelled in words so
// it still reads to a newcomer who opens it out of curiosity.
function detailLine(label, value, explain) {
  return `<div class="dl-row"><div class="dl-top"><span>${label}</span><b>${value}</b></div>
    ${explain ? `<div class="dl-ex">${explain}</div>` : ""}</div>`;
}

function behindTheNumbers(card, key) {
  const prof = state.profile || card.default_profile;
  const rel = card.overall[prof] || card.overall[card.default_profile] || {};
  const g = card.grades || {}, sub = card.subscores || {}, ski = card.skiability || {};
  const lines = [];
  if (rel.grade)
    lines.push(detailLine("Compared with its own normal", `${rel.grade}${rel.score != null ? ` · ${Math.round(rel.score)}/100` : ""}`,
      "How today stacks up against this mountain's own history for the date, rather than against an absolute scale."));
  if (g.season && g.season.grade)
    lines.push(detailLine("Season snowfall so far", g.season.grade, vsOwnHistory(g.season.percentile)));
  if (g.in_season && g.in_season.grade)
    lines.push(detailLine("Snowfall in the last 30 days", g.in_season.grade, vsOwnHistory(g.in_season.percentile)));
  if (g.base && g.base.grade)
    lines.push(detailLine("Snow depth for the date", g.base.grade, vsOwnHistory(g.base.percentile)));
  if (ski.quality_factor != null && ski.quality_factor < 1)
    lines.push(detailLine("Surface penalty", `${Math.round((1 - ski.quality_factor) * 100)}% off`,
      "How much crust, wind, warmth or heavy snow took off today's score."));

  const parts = [["Season so far", sub.season], ["Last 30 days", sub.in_season],
                 ["Today's conditions", sub.conditions], ["Incoming snow", sub.forecast]]
    .filter(([, v]) => v != null);
  const bars = parts.length ? `<div class="dl-sub">Score parts <small>out of 100, each vs this mountain's own past</small></div>
    ${parts.map(([k, v]) => `<div class="rb-row"><span class="rb-k">${k}</span>
      <div class="bar"><i style="width:${Math.max(2, Math.min(100, v))}%"></i></div>
      <span class="rb-v">${Math.round(v)}</span></div>`).join("")}` : "";

  const s = card.sources || {};
  const src = [s.history ? `snow history from ${s.history.toUpperCase()}` : null,
               s.forecast ? `forecast from ${s.forecast}` : "no live forecast"].filter(Boolean).join(", ");
  const foot = `<p class="dl-foot">${card.mountain.verified ? "Measured at a verified snow station" : "Snow station not yet verified for this mountain"}; ${src}. Scoring mode: ${escapeHTML(prof)}.</p>`;

  if (!lines.length && !bars) return "";
  return `<details class="more">
    <summary>Behind the numbers<span class="chev" aria-hidden="true">▾</span></summary>
    <div class="more-body">${lines.join("")}${bars}${foot}</div>
  </details>`;
}

// When another mountain in the region ranks above this one, say why: which of the
// ranking's inputs it wins (explain.rankGap). Compares with the mountain directly
// above, so "#3" explains the gap to #2, and names the region leader if different.
// Mountains this close count as next-door neighbours for the "ranked below" note.
const NEIGHBOUR_MILES = 60;

function milesBetween(a, b) {
  if ([a.latitude, a.longitude, b.latitude, b.longitude].some(v => v == null)) return null;
  const r = x => x * Math.PI / 180;
  const dLat = r(b.latitude - a.latitude), dLon = r(b.longitude - a.longitude);
  const h = Math.sin(dLat / 2) ** 2
    + Math.cos(r(a.latitude)) * Math.cos(r(b.latitude)) * Math.sin(dLon / 2) ** 2;
  return 3958.8 * 2 * Math.asin(Math.sqrt(h));
}

function regionGap(key) {
  const row = state.byKey[key];
  if (!row || row.regional_score == null) return null;
  const region = state.scores
    .filter(m => m.region === row.region && m.regional_score != null)
    .sort((a, b) => b.regional_score - a.regional_score);
  const i = region.findIndex(m => m.key === key);
  if (i <= 0) return null;
  // Compare with a higher-ranked neighbour next door when there is one (Jackson
  // Hole with Grand Targhee, 15 mi apart), since that's the choice a skier is
  // actually making; otherwise with the mountain directly above in the region.
  let j = i - 1, miles = null;
  region.slice(0, i).forEach((m, n) => {
    const d = milesBetween(row, m);
    if (d != null && d <= NEIGHBOUR_MILES && (miles == null || d < miles)) { j = n; miles = d; }
  });
  const above = { ...region[j], _rank: j + 1, _miles: miles == null ? null : Math.round(miles) };
  const pool = state.scores.filter(skiableNow);
  return rankGap(row, above, region[0], pool, regionBlock({}, key).name);
}

// A one-line explainer of the letter scale, under the "Why" heading.
const SCALE_NOTE = `Grades run from A+ (best) to F (worst). They're mostly about today's snow: how deep it is, how much is fresh, and what shape the surface is in.`;

function render(card, key) {
  const ski = card.skiability || {};
  const wx = card.conditions && card.conditions.weather;
  const pre = card.preseason, over = card.season_over;
  const grade = pre ? pre.grade : ski.grade;

  let html = `<button class="close" type="button" aria-label="Close details">✕</button>
    <h2 id="detail-title">${escapeHTML(card.mountain.name)}</h2>
    ${followButton(key)}`;
  const wl = weatherLine(wx);
  html += `<div class="sub">${wl ? `Right now: ${wl}` : "No live weather for this mountain"}</div>`;

  html += hero(card, key);

  // The "Why" section: the written summary first (longer prose built server-side
  // with the scoring job, see ski/commentary_rules.py), then factor by factor.
  const list = over ? [] : pre ? preseasonFactors(card) : card.in_season === false ? [] : factors(card);
  if (!pre && !over && card.in_season !== false) {
    const gap = regionGap(key);
    if (gap) list.push(gap);
  }
  if (card.commentary || list.length) {
    const title = over || card.in_season === false || !grade ? "Conditions"
      : pre ? `Why the early snow gets ${/^[AF]/.test(grade) ? "an" : "a"} ${grade}`
      : `Why it's ${/^[AF]/.test(grade) ? "an" : "a"} ${grade}`;
    html += `<div class="sec">${title}</div>`;
    if (card.commentary) html += `<p class="summary">${escapeHTML(card.commentary)}</p>`;
    html += factorList(list);
    if (!pre && !over && ski.grade) html += `<p class="scale-note">${SCALE_NOTE}</p>`;
  }

  html += warnings(card);
  html += forecastBlock(card);
  if (!pre && !over) html += rankBreakdown(key);
  html += behindTheNumbers(card, key);

  el.innerHTML = html;
  el.querySelector(".close").addEventListener("click", close);
  focusSilently(el.querySelector(".close"));
  announce(over
    ? `${card.mountain.name}. Season over.`
    : pre
    ? `${card.mountain.name}. Not open yet, early-season snow ${pre.grade}.`
    : `${card.mountain.name}. ${ski.grade ? `${ski.grade}, ${gradeWord(ski.grade) || ""} skiing` : "Not graded"}.`);
}

// A compact card for a historical date, built from the roster row (no per-date
// card files). Snow-based: no live weather/thaw, and the "incoming" is the snow
// the station actually recorded in the forward window.
function renderHistCard(row, key) {
  if (!row) { el.innerHTML = '<div class="placeholder">No data.</div>'; return; }
  const oc = row.grade && row.grade !== "N/A" ? colorFor(row.grade) : naColor();
  const rTile = row.region_score == null
    ? `<div class="side"><div class="lbl">Within ${row.region}</div>
         <div class="score-row"><span class="badge">${badgeSVG("—", "—", { size: 34 })}</span>
         <span class="num">—</span></div>
         <div class="of">${row.in_season === false ? "off-season" : row.in_season == null ? "no recent data" : "not enough data"}</div></div>`
    : `<div class="side"><div class="lbl">Within ${row.region}</div>
         <div class="score-row"><span class="badge">${badgeSVG(row.region_grade, row.region_grade, { size: 34 })}</span>
         <span class="num">${Math.round(row.region_score)}<span>th pct</span></span></div>
         <div class="of">ranked in ${row.region}</div></div>`;

  el.innerHTML = `<button class="close" type="button" aria-label="Close details">✕</button>
    <h2 id="detail-title">${escapeHTML(row.name)}</h2>
    ${followButton(key)}
    <div class="sub">as of ${state.histDate} · historical (snow-based)</div>
    <div class="duo">
      ${row.season_over_since ? `<div class="side hero">
        <div class="lbl">Season over</div>
        <div class="score-row"><span class="badge">${badgeSVG("—", "—", { size: 34 })}</span>
          <span class="num">${row.cover_depth != null ? `${row.cover_depth}"<span> left</span>` : "—"}</span></div>
        <div class="of">usually ends ~${row.season_over_since}</div>
      </div>` : row.preseason_grade ? `<div class="side hero">
        <div class="lbl">Early-season snow</div>
        <div class="score-row"><span class="badge is-preseason" style="--grade-color:${colorFor(row.preseason_grade)}">${badgeSVG(row.preseason_grade, row.preseason_grade, { size: 34 })}</span>
          <span class="num">${row.cover_depth}"<span> base</span></span></div>
        <div class="of">not open yet · usually opens ~${row.preseason_opens}</div>
      </div>` : `<div class="side hero">
        <div class="lbl">Skiing that day</div>
        <div class="score-row"><span class="badge">${badgeSVG(row.grade || "—", row.grade || "—", { size: 34 })}</span>
          <span class="num">${row.score != null ? Math.round(row.score) : "—"}<span> / 100</span></span></div>
        <div class="of">absolute conditions</div>
      </div>`}
      ${rTile}
    </div>
    <div class="grid2">
      <div class="cell"><div class="k">Season</div><div class="v">${row.season_grade || "—"}</div></div>
      <div class="cell"><div class="k">Base</div><div class="v">${row.base_depth != null ? row.base_depth + '"' : "—"}
        ${row.base_grade && row.base_grade !== "N/A" ? `<small>${row.base_grade}</small>` : ""}</div></div>
      <div class="cell"><div class="k">Fresh (7d)</div><div class="v">${row.fresh_7d != null ? row.fresh_7d + '"' : "—"}</div></div>
      <div class="cell"><div class="k">Snow next 3d</div><div class="v">${row.incoming_inches != null ? row.incoming_inches + '"' : "—"}</div></div>
    </div>
    <div class="note">Retrospective score: history up to ${state.histDate} plus the snow that
      actually fell over the next 3 days. Thaw/weather aren't part of historical scores.</div>`;
  el.querySelector(".close").addEventListener("click", close);
  focusSilently(el.querySelector(".close"));
  announce(`${row.name}. As of ${state.histDate}, overall ${row.grade || "not scored"}.`);
}

// -- Trip Predictor commentary (Parts 2+3) ----------------------------------
// Part 1 (seasonal pattern) is written once, in Python, over the whole 366-day
// climatology (ski.trip_commentary) -- see loadTripPattern. Parts 2 (how this
// year is tracking vs. that pattern) and 3 (the takeaway) depend on TODAY's
// live score and the picked date's lead time, which change daily and are
// already sitting on every trip row in both modes -- writing them a second
// time in Python would just be a second engine to keep in sync for numbers
// Python doesn't need to look up again. Same combinatorial-variety trick as
// the live commentary (ski/commentary_rules.py): a few phrasing choices per
// slot, chosen by a seed stable per (mountain, trip date) so the SAME pick
// always reads the same way, ported to JS since there's no seeded RNG built in.
function _seededRng(seed) {
  let h = 1779033703 ^ seed.length;
  for (let i = 0; i < seed.length; i++) {
    h = Math.imul(h ^ seed.charCodeAt(i), 3432918353);
    h = (h << 13) | (h >>> 19);
  }
  return () => {
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    h ^= h >>> 16;
    return (h >>> 0) / 4294967296;
  };
}
const _pick = (rng, arr) => arr[Math.floor(rng() * arr.length)];

// Beyond this many days out, there's no live forecast signal left to talk
// about at all -- matches config.MEDIUM_RANGE['horizon_hours'] (240h = 10
// days), the real outer edge of forecast skill the scoring engine itself
// uses (see pipeline.medium_range_percentile). A reader planning a trip this
// far out isn't asking "what's the forecast" -- they're asking "how does this
// mountain usually ski this time of year", so Part 2 (today-vs-baseline
// tracking, "no live read" caveats) has nothing useful to add and is skipped
// entirely; the takeaway (Part 3) carries the "so what" alone, grade-driven.
const _NEAR_TERM_LEAD_DAYS = 10;

const _TRACKING_BAND = [
  [20, "running well ahead of"], [8, "running a bit ahead of"],
  [-8, "tracking about in line with"], [-20, "running a bit behind"],
  [-Infinity, "running well behind"],
];
function _trackingBand(delta) {
  return _TRACKING_BAND.find(([floor]) => delta >= floor)[1];
}

// The takeaway's tier, from the BLENDED trip grade (row.grade -- the same
// letter the hero badge shows), not the raw historical baseline alone: this
// is what makes an A+ read positively regardless of why it's an A+ (strong
// current conditions near-term, or a strong historical pattern far out).
// Same A/B/C/other-is-poor collapse as commentary_rules._tier, independently
// implemented in JS since it's a two-line lookup, not worth importing a
// whole module for.
function _tier(grade) {
  const l = (grade || "")[0];
  return { A: "great", B: "good", C: "fair" }[l] || "poor";
}
const _TAKEAWAY = {
  great: ["This is shaping up as a strong window for the trip.",
          "Worth planning around -- this reads as one of the better bets."],
  good: ["A solid, reasonable choice for the trip.",
         "This should be a decent bet overall."],
  fair: ["A middling read -- not a standout, but not a bad option either.",
         "Nothing special expected here, but nothing alarming either."],
  poor: ["Worth tempering expectations for this window.",
         "This isn't shaping up as a strong pick right now."],
};
const _LOW_CONF_SUFFIX = [
  " With a shorter station record here, hold this loosely.",
  " The record here is thin, so treat this as a rough guide.",
];

// Part 2: how today compares to the historical pattern, explicit about how
// much today's conditions actually count at this lead time. Returns null
// beyond _NEAR_TERM_LEAD_DAYS -- there's no live forecast signal left to
// weigh in on at that range, so there's nothing honest to say about "today"
// at all (see _NEAR_TERM_LEAD_DAYS); the takeaway alone carries Part 3.
function _trackingText(row, info, rng) {
  const lead = info.lead_days;
  if (lead > _NEAR_TERM_LEAD_DAYS) return null;

  const short = row.name.split(",")[0].trim();
  const pct = Math.round((row.current_weight ?? info.current_weight ?? 0) * 100);
  const weightClause = pct >= 50
    ? _pick(rng, [`with the trip only ${lead} days out, today's conditions are doing most of the talking here`,
                  `today's conditions carry real weight here (${pct}%) with the trip this close`])
    : _pick(rng, [`with the trip ${lead} days out, today's conditions still carry real weight (about ${pct}%) in this call`,
                  `at ${pct}% weight, today's conditions still meaningfully shape this call ${lead} days out`]);

  if (row.current_score != null && row.historical_baseline != null) {
    const band = _trackingBand(row.current_score - row.historical_baseline);
    return _pick(rng, [
      `Right now, ${short} is ${band} its usual pace for this date, and ${weightClause}.`,
      `Today's conditions at ${short} are ${band} the historical norm for this date -- ${weightClause}.`,
    ]);
  }
  if (row.current_score != null) {
    // No baseline (thin/no historical record for this window), but a live
    // read exists and the trip is close enough for it to matter.
    return `There's no deep historical record for this exact window at ${short}, so ${weightClause}.`;
  }
  // No live read even though the trip is within the forecast-relevant
  // window (e.g. the mountain is between seasons right now) -- worth saying
  // here, unlike the far-out case, since the reader might expect one.
  return `There's no live conditions read for ${short} right now, so this call leans on its historical pattern for the date.`;
}

// Part 3: the plain-language takeaway, driven by the BLENDED grade -- close
// in, that's mostly today's conditions; far out, it's almost entirely the
// historical baseline. Either way, an A+ reads positively here: the tier
// comes from row.grade, the same letter already blended for exactly this
// lead time, not a second, disconnected judgment call.
function _takeawayText(row, rng) {
  let text = _pick(rng, _TAKEAWAY[_tier(row.grade)]);
  if (row.low_confidence) text += _pick(rng, _LOW_CONF_SUFFIX);
  return text;
}

// The Trip Predictor card: a blended prediction for a FUTURE date, built from the
// roster row (no per-date card files). Shows the blend so it's explainable -- the
// historical baseline, today's conditions, and how much each counts at this lead --
// plus the three-part commentary (seasonal pattern / tracking / takeaway).
async function renderTripCard(row, key, token) {
  if (!row) { el.innerHTML = '<div class="placeholder">No data.</div>'; return; }
  const info = state.tripInfo || {};
  const grd = v => (v == null ? "—" : (letterFor(v) || "—"));
  const wpct = Math.round((row.current_weight ?? info.current_weight ?? 0) * 100);
  const g = row.grade && row.grade !== "N/A" && row.grade !== "—" ? row.grade : "—";
  const base = row.historical_baseline, cur = row.current_score;
  const heroNum = row.trip_score != null ? Math.round(row.trip_score) : "—";
  const offseason = row.trip_score == null;

  const rng = _seededRng(`${key}|${state.tripDate}`);
  const commentaryParts = [row.pattern || ""];   // live mode: already on the row
  if (row.trip_score != null) {
    const tracking = _trackingText(row, info, rng);   // null beyond the forecast-relevant window
    if (tracking) commentaryParts.push(tracking);
    commentaryParts.push(_takeawayText(row, rng));
  }

  el.innerHTML = `<button class="close" type="button" aria-label="Close details">✕</button>
    <h2 id="detail-title">${escapeHTML(row.name)}</h2>
    ${followButton(key)}
    <div class="sub">trip prediction · ${state.tripDate} · ${info.lead_days} days out</div>
    <div class="duo">
      <div class="side hero">
        <div class="lbl">Predicted for your trip</div>
        <div class="score-row"><span class="badge">${badgeSVG(g, g, { size: 46 })}</span>
          <span class="num">${heroNum}<span>${row.trip_score != null ? " / 100" : ""}</span></span></div>
        <div class="of">${wpct}% today · ${100 - wpct}% history</div>
      </div>
      ${scoreTile("Historical baseline", "typical for this week of the year",
                  grd(base), base != null ? Math.round(base) : null, " / 100")}
    </div>
    ${offseason
      ? `<div class="rank-hero muted">no prediction — ${row.n_years ? "historically off-season this week" : "no historical record here"}</div>`
      : ""}
    <div class="grid2">
      <div class="cell"><div class="k">Today's conditions</div>
        <div class="v">${cur != null ? Math.round(cur) : "—"}${cur != null ? " <small>/100</small>" : ""}</div></div>
      <div class="cell"><div class="k">Weight on today</div><div class="v">${wpct}<small>%</small></div></div>
      <div class="cell"><div class="k">Lead time</div><div class="v">${info.lead_days}<small>days</small></div></div>
      <div class="cell"><div class="k">History</div>
        <div class="v">${row.n_years || 0}<small>yrs${row.low_confidence ? " · low conf" : ""}</small></div></div>
    </div>
    <div class="signals" hidden></div>
    <div class="note commentary trip-commentary">
      <p class="trip-pattern">${row.pattern ? escapeHTML(_patternText(row.pattern)) : "Loading seasonal pattern…"}</p>
      ${commentaryParts.slice(1).map(p => `<p>${escapeHTML(p)}</p>`).join("")}
    </div>`;
  // Signals may already ride on the row in live mode; otherwise the lazy fetch
  // below fills them in. Either way, render from whatever we have now.
  _renderSignals(el.querySelector(".signals"), _patternSignals(row.pattern));
  el.querySelector(".close").addEventListener("click", close);
  focusSilently(el.querySelector(".close"));
  announce(`${row.name}. Trip prediction ${g}.`);

  // Live mode already embedded `pattern` on the row -- nothing more to fetch.
  // Static mode fetches it lazily (per-mountain file); fill it in once it
  // lands, guarded so a fast subsequent click can't have this overwrite a
  // card that's since moved on to a different mountain or date.
  if (!row.pattern) {
    let mmdd = state.tripDate.slice(5);
    if (mmdd === "02-29") mmdd = "02-28";
    const entry = await loadTripPattern(key, mmdd);
    if (token !== reqToken || state.tripDate == null) return;
    const slot = el.querySelector(".trip-pattern");
    if (slot) slot.textContent = _patternText(entry) || "No seasonal pattern available for this mountain.";
    _renderSignals(el.querySelector(".signals"), _patternSignals(entry));
  }
}

// A trip pattern entry is either a bare prose string (live mode embeds it on the
// row) or {t: prose, d/p/c: 0-100 signals} (static per-mountain file). These two
// helpers read either shape so the card doesn't care which it got.
function _patternText(entry) {
  if (entry == null) return "";
  return typeof entry === "string" ? entry : (entry.t || "");
}
function _patternSignals(entry) {
  if (!entry || typeof entry === "string") return null;
  const sig = [];
  if (entry.d != null) sig.push(["Snow quality", entry.d, "light, dry snow"]);
  if (entry.p != null) sig.push(["Preservation", entry.p, "holds between storms"]);
  if (entry.c != null) sig.push(["Consistency", entry.c, "reliable year to year"]);
  return sig.length ? sig : null;
}
function _renderSignals(host, sig) {
  if (!host) return;
  if (!sig) { host.hidden = true; host.innerHTML = ""; return; }
  host.hidden = false;
  host.innerHTML = `<div class="sig-hd">Quality signals <small>climatological, 0–100</small></div>`
    + sig.map(([label, v, hint]) => `
      <div class="sig" title="${escapeHTML(hint)}">
        <span class="sig-k">${label}</span>
        <div class="bar"><i style="width:${Math.max(0, Math.min(100, v))}%"></i></div>
        <span class="sig-v">${v}</span>
      </div>`).join("");
}

function escapeHTML(s) {
  return String(s).replace(/[&<>"']/g, c =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
