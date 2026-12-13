/* CCU Tracker dashboard. Plain JS + uPlot, served by ccutracker/server.py.
   Every string that comes from Roblox (game names, creators) goes through esc(). */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const qs = o => Object.entries(o).filter(([, v]) => v !== "" && v != null).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
const sleep = ms => new Promise(r => setTimeout(r, ms));

const fmt = {
  int: n => n == null ? "–" : Math.round(n).toLocaleString("en-US"),
  big(n) {
    if (n == null || isNaN(n)) return "–";
    const a = Math.abs(n);
    if (a >= 1e9) return (n / 1e9).toFixed(a >= 1e11 ? 0 : a >= 1e10 ? 1 : 2) + "B";
    if (a >= 1e6) return (n / 1e6).toFixed(a >= 1e8 ? 0 : a >= 1e7 ? 1 : 2) + "M";
    if (a >= 1e5) return (n / 1e3).toFixed(0) + "k";
    if (a >= 1e3) return (n / 1e3).toFixed(1) + "k";
    return String(Math.round(n));
  },
  pct: (x, d = 0) => x == null ? "–" : (x * 100).toFixed(d) + "%",
  time: ts => new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
  date: ts => ts ? new Date(ts * 1000).toLocaleDateString([], { year: "numeric", month: "short", day: "numeric" }) : "–",
  dt: ts => ts ? new Date(ts * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "–",
  iso: s => s ? new Date(s).toLocaleDateString([], { year: "numeric", month: "short", day: "numeric" }) : "–",
  ago(ts) {
    if (!ts) return "never";
    const s = Date.now() / 1000 - ts;
    if (s < 45) return "just now";
    if (s < 3600) return Math.round(s / 60) + " min ago";
    if (s < 172800) return (s / 3600).toFixed(s < 36000 ? 1 : 0) + " h ago";
    return Math.round(s / 86400) + " days ago";
  },
  bytes: b => b >= 1073741824 ? (b / 1073741824).toFixed(2) + " GB" : (b / 1048576).toFixed(1) + " MB",
};

const ICON = {
  search: '<svg viewBox="0 0 20 20"><circle cx="9" cy="9" r="5.5"/><path d="M13.2 13.2L17 17"/></svg>',
  up: '<svg viewBox="0 0 12 12"><path d="M6 10V2M2.5 5.5L6 2l3.5 3.5"/></svg>',
  down: '<svg viewBox="0 0 12 12"><path d="M6 2v8M2.5 6.5L6 10l3.5-3.5"/></svg>',
  info: '<svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="7.5"/><path d="M10 9v5"/><circle cx="10" cy="6.4" r=".5"/></svg>',
  warn: '<svg viewBox="0 0 20 20"><path d="M10 3l7.5 13h-15z"/><path d="M10 8.5v3.5"/><circle cx="10" cy="14.2" r=".5"/></svg>',
  crit: '<svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="7.5"/><path d="M7.5 7.5l5 5M12.5 7.5l-5 5"/></svg>',
  doc: '<svg viewBox="0 0 12 12"><path d="M3 1.5h4l2 2v7H3z"/><path d="M4.5 6h3M4.5 8h3"/></svg>',
  back: '<svg viewBox="0 0 16 16" width="14" height="14"><path d="M10 3L5 8l5 5"/></svg>',
  ext: '<svg viewBox="0 0 16 16" width="12" height="12"><path d="M9 3h4v4M13 3L7 9M11 9.5V13H3V5h3.5"/></svg>',
  sortUp: '<svg class="arrow" viewBox="0 0 12 12"><path d="M3 7.5L6 4.5l3 3"/></svg>',
  sortDown: '<svg class="arrow" viewBox="0 0 12 12"><path d="M3 4.5L6 7.5l3-3"/></svg>',
};

const S = {
  range: localStorage.getItem("ccu-range") || "24h",
  charts: [],
  current: null,
  games: { q: "", filter: "all", sort: "playing", dir: "desc" },
  suspKind: "bot",
  overview: null,
  signalTitles: {},
};

// ---------------------------------------------------------------- network
async function api(path) {
  const r = await fetch("/api/" + path, { cache: "no-store" });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.error || r.statusText);
  return body;
}
async function control(action) {
  const r = await fetch("/api/control/" + action, { method: "POST", headers: { "X-CCU": "1" } });
  return r.json();
}

// ---------------------------------------------------------------- toasts + tooltip
function toast(html, ms = 4200) {
  const t = document.createElement("div");
  t.className = "toast";
  t.innerHTML = html;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 250); }, ms);
  return t;
}
const tipEl = () => $("#tooltip");
function showTip(html, x, y) {
  const t = tipEl();
  t.innerHTML = html;
  t.classList.add("show");
  const w = t.offsetWidth, h = t.offsetHeight;
  let left = x + 16, top = y - h / 2;
  if (left + w > innerWidth - 8) left = x - w - 16;
  top = Math.max(8, Math.min(innerHeight - h - 8, top));
  t.style.left = left + "px";
  t.style.top = top + "px";
}
function hideTip() { tipEl().classList.remove("show"); }

// ---------------------------------------------------------------- badges
function botLevel(s) {
  if (s == null) return null;
  if (s >= 0.7) return [3, "Strongly suspected"];
  if (s >= 0.5) return [2, "Suspected"];
  if (s >= 0.3) return [1, "Some signs"];
  return [0, "Low"];
}
function botBadge(s, long = false) {
  const l = botLevel(s);
  if (!l) return '<span class="badge lvl-0">Not scored</span>';
  return `<span class="badge lvl-${l[0]}" title="Bot suspicion score ${s.toFixed(2)} (a suspicion from public signals, not proof)"><i></i>${long ? l[1] + " " : ""}${s.toFixed(2)}</span>`;
}
function afkBadge(s) {
  if (s == null) return '<span class="muted small">–</span>';
  if (s < 0.3) return `<span class="muted small tab">${s.toFixed(2)}</span>`;
  return `<span class="badge afk" title="AFK-like score: idle players or AFK farming, not counted as bots">${s >= 0.6 ? "AFK-heavy" : "Some AFK"} ${s.toFixed(2)}</span>`;
}
const EV = {
  botted: ["ev-botted", "Reported botted"],
  real: ["ev-real", "Reported real"],
  afk: ["ev-afk", "AFK-heavy (reported)"],
  mixed: ["ev-mixed", "Mixed reports"],
};
function evBadge(label) {
  if (!label || !EV[label]) return "";
  return `<span class="badge ${EV[label][0]}" title="Research evidence: see the Research view">${ICON.doc}${EV[label][1]}</span>`;
}
function gIcon(it, cls = "") {
  if (it.icon_url) return `<img class="gicon ${cls}" loading="lazy" alt="" src="${esc(it.icon_url)}">`;
  const ch = (it.name || "?").trim().charAt(0).toUpperCase();
  return `<div class="gicon gicon-ph ${cls}">${esc(ch)}</div>`;
}
function change(cur, prev) {
  if (prev == null || cur == null || prev <= 0) return '<span class="chg flat">–</span>';
  const p = (cur - prev) / prev;
  if (Math.abs(p) < 0.005) return '<span class="chg flat">0%</span>';
  const up = p > 0;
  const txt = Math.abs(p) >= 10 ? `${Math.round(Math.abs(p))}×` : `${(Math.abs(p) * 100).toFixed(Math.abs(p) < 0.1 ? 1 : 0)}%`;
  return `<span class="chg ${up ? "up" : "down"}">${up ? ICON.up : ICON.down}${txt}</span>`;
}
function spark(vals, w = 132, h = 30) {
  if (!vals || vals.length < 2 || !vals.some(v => v > 0)) return `<svg class="spark" viewBox="0 0 ${w} ${h}"></svg>`;
  const max = Math.max(...vals), min = Math.min(...vals), span = max - min || 1;
  const step = w / (vals.length - 1);
  const pts = vals.map((v, i) => [i * step, h - 3 - ((v - min) / span) * (h - 6)]);
  const line = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("");
  const area = `${line}L${w} ${h}L0 ${h}Z`;
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><path d="${area}" style="fill:var(--accent);opacity:.12;stroke:none"/><path d="${line}" style="stroke:var(--accent);stroke-width:1.5;fill:none" vector-effect="non-scaling-stroke"/></svg>`;
}
const sevIcon = s => `<span class="sev-${esc(s)}">${s === "critical" ? ICON.crit : s === "warn" ? ICON.warn : ICON.info}</span>`;
function feedItem(a) {
  const game = a.universe_id ? ` <a href="#/game/${a.universe_id}">${esc(a.game_name || "open game")}</a>` : "";
  return `<div class="feed-item">${sevIcon(a.severity)}<div><div class="feed-title">${esc(a.title)}</div>
    ${a.detail ? `<div class="feed-detail">${esc(a.detail)}${game}</div>` : game ? `<div class="feed-detail">${game}</div>` : ""}
    <div class="feed-time">${fmt.dt(a.ts)} (${fmt.ago(a.ts)})</div></div></div>`;
}

// ---------------------------------------------------------------- charts
function hexA(hex, a) {
  const h = hex.replace("#", "");
  const n = parseInt(h.length === 3 ? h.split("").map(c => c + c).join("") : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
let hatchCache = null;
function hatch(ctx) {
  const key = css("--offline") + css("--hatch") + devicePixelRatio;
  if (hatchCache && hatchCache.key === key) return hatchCache.p;
  const s = Math.round(8 * devicePixelRatio), c = document.createElement("canvas");
  c.width = c.height = s;
  const g = c.getContext("2d");
  g.fillStyle = css("--offline"); g.fillRect(0, 0, s, s);
  g.strokeStyle = css("--hatch"); g.lineWidth = 1.2 * devicePixelRatio;
  g.beginPath(); g.moveTo(0, s); g.lineTo(s, 0); g.moveTo(-s / 2, s / 2); g.lineTo(s / 2, -s / 2); g.moveTo(s / 2, s * 1.5); g.lineTo(s * 1.5, s / 2); g.stroke();
  hatchCache = { key, p: ctx.createPattern(c, "repeat") };
  return hatchCache.p;
}
function drawOffline(u, spans) {
  if (!spans || !spans.length) return;
  const ctx = u.ctx, { left, top, width, height } = u.bbox;
  ctx.save();
  ctx.beginPath(); ctx.rect(left, top, width, height); ctx.clip();
  ctx.fillStyle = hatch(ctx);
  for (const [a, b] of spans) {
    const x0 = Math.max(left, u.valToPos(a, "x", true)), x1 = Math.min(left + width, u.valToPos(b, "x", true));
    if (x1 - x0 < 1) continue;
    ctx.fillRect(x0, top, x1 - x0, height);
    if (x1 - x0 > 110 * devicePixelRatio) {
      ctx.fillStyle = css("--ink-3");
      ctx.font = `${12 * devicePixelRatio}px "Segoe UI", system-ui`;
      ctx.textAlign = "center";
      ctx.fillText("Tracker offline", (x0 + x1) / 2, top + 18 * devicePixelRatio);
      ctx.fillStyle = hatch(ctx);
    }
  }
  ctx.restore();
}
function inOffline(spans, t) { return (spans || []).some(([a, b]) => t >= a && t <= b); }

function chart(el, cfg) {
  const font = '12px "Segoe UI", system-ui, sans-serif';
  const ink3 = css("--ink-3");
  const hidden = new Set(cfg.series.map((s, i) => (s.band ? i + 1 : -1)));
  const few = (cfg.data[0] || []).filter(v => v != null).length < 3;
  const series = [{}, ...cfg.series.map(s => s.band
    ? { label: s.label, stroke: "transparent", width: 0, points: { show: false } }
    : { label: s.label, stroke: s.color, width: s.width || 2, dash: s.dash, points: { show: few, size: 7, fill: s.color }, spanGaps: false, paths: s.paths, fill: s.fill })];
  const opts = {
    width: el.clientWidth || 640,
    height: cfg.height || 300,
    padding: [14, 8, 0, 4],
    legend: { show: false },
    cursor: {
      y: false,
      drag: { x: false, y: false, setScale: false },
      points: {
        size: (u, i) => hidden.has(i) ? 0 : 9,
        width: 2,
        fill: () => css("--panel"),
        stroke: (u, i) => u.series[i].stroke(),
      },
    },
    scales: {
      x: cfg.xRange ? { time: true, range: () => cfg.xRange } : { time: cfg.time !== false },
      y: { range: cfg.yRange || ((u, min, max) => [0, max > 0 ? max * 1.1 : 1]) },
    },
    axes: [
      { stroke: ink3, font, grid: { show: false }, ticks: { stroke: css("--axis"), width: 1, size: 5 }, space: 64 },
      { stroke: ink3, font, size: 58, gap: 8, grid: { stroke: css("--grid"), width: 1 }, ticks: { show: false },
        values: (u, v) => v.map(cfg.yFmt || fmt.big) },
    ],
    series,
    bands: cfg.bands || [],
    hooks: {
      drawAxes: [u => drawOffline(u, cfg.offline)],
      setCursor: [u => {
        const i = u.cursor.idx;
        if (i == null || u.cursor.left == null || u.cursor.left < 0) return hideTip();
        const t = u.data[0][i];
        if (t == null) return hideTip();
        const r = u.over.getBoundingClientRect();
        let body = cfg.tip(u, i);
        if (inOffline(cfg.offline, t)) body = `<div class="tt-row"><span class="tt-k">Tracker offline</span></div>`;
        const when = cfg.bucket && cfg.bucket >= 86400 ? fmt.date(t) : fmt.dt(t);
        showTip(`<div class="tt-time">${when}${cfg.bucket && cfg.bucket > 900 ? ` (${cfg.bucket >= 86400 ? "daily" : "hourly"} average)` : ""}</div>${body}`,
          r.left + u.valToPos(t, "x"), r.top + u.cursor.top);
      }],
    },
  };
  const u = new uPlot(opts, cfg.data, el);
  u.over.addEventListener("mouseleave", hideTip);
  const ro = new ResizeObserver(() => {
    const w = el.clientWidth;
    if (w && Math.abs(w - u.width) > 1) u.setSize({ width: w, height: opts.height });
  });
  ro.observe(el);
  S.charts.push({ u, ro });
  return u;
}
function destroyCharts() {
  for (const c of S.charts) { c.ro.disconnect(); c.u.destroy(); }
  S.charts = [];
  hideTip();
}
const tipRow = (color, label, value, dash) =>
  `<div class="tt-row"><span class="tt-k"><span class="key-line${dash ? " dash" : ""}" style="background:${color};color:${color}"></span>${label}</span><b>${value}</b></div>`;

// ---------------------------------------------------------------- sidebar + topbar
function setCrumbs(html) { $("#crumbs").innerHTML = html; }
function renderTracker(tr) {
  const dot = $("#tracker-dot"), text = $("#tracker-text"), sub = $("#tracker-sub"), btn = $("#tracker-btn");
  dot.className = "dot";
  btn.disabled = false;
  btn.hidden = !!tr.managed;  // run under PufferPanel: start and stop live there
  if (tr.managed && !tr.running) {
    dot.classList.add("off"); text.textContent = "Tracker stopped";
    sub.textContent = "Start it in PufferPanel";
  } else if (tr.running && tr.stop_pending) {
    dot.classList.add("warn"); text.textContent = "Stopping…"; sub.textContent = "Finishing the current write";
    btn.textContent = "Stopping…"; btn.disabled = true;
  } else if (tr.running && tr.healthy) {
    dot.classList.add("on"); text.textContent = "Tracker running";
    sub.textContent = `Since ${fmt.time(tr.session_started)}, heartbeat ${fmt.ago(tr.heartbeat)}` + (tr.managed ? " · on the server" : "");
    btn.textContent = "Stop tracker"; btn.className = "btn btn-block btn-danger"; btn.dataset.act = "stop";
  } else if (tr.running) {
    dot.classList.add("warn"); text.textContent = "Not responding";
    sub.textContent = `Last heartbeat ${fmt.ago(tr.heartbeat)}`;
    btn.textContent = "Stop tracker"; btn.className = "btn btn-block btn-danger"; btn.dataset.act = "stop";
  } else {
    dot.classList.add("off"); text.textContent = "Tracker stopped";
    sub.textContent = tr.last_stop ? `Stopped ${fmt.ago(tr.last_stop)}` : "Not started yet";
    btn.textContent = "Start tracker"; btn.className = "btn btn-block btn-primary"; btn.dataset.act = "start";
  }
}
async function refreshSidebar() {
  try {
    const o = await api("overview");
    S.overview = o;
    renderTracker(o.tracker);
    $("#nav-susp").textContent = o.suspicious_count ? o.suspicious_count : "";
    const recent = o.alerts.filter(a => a.ts > Date.now() / 1000 - 86400 && a.severity !== "info").length;
    $("#nav-alerts").textContent = recent ? recent : "";
    return o;
  } catch (e) {
    $("#tracker-text").textContent = "Dashboard server unreachable";
    return null;
  }
}

// ---------------------------------------------------------------- Overview
function heroStat({ label, key, value, range, foot, first }) {
  return `<div class="stat">
    <div class="stat-label">${key ? `<span class="stat-key" style="background:${key}"></span>` : ""}${label}</div>
    <div class="stat-value num">${value}</div>
    ${range ? `<div class="stat-range">${range}</div>` : ""}
    <div class="stat-foot">${foot || ""}</div></div>`;
}
function deltaTxt(cur, prev, label) {
  if (!prev || !prev.est_total) return "";
  const p = (cur - prev.est_total) / prev.est_total;
  return `<span><span class="delta ${p >= 0 ? "up" : "down"}">${p >= 0 ? "+" : "−"}${Math.abs(p * 100).toFixed(1)}%</span> vs ${label}</span>`;
}

async function viewOverview(root) {
  setCrumbs(`<h1>Overview</h1><span class="sub">Roblox players online, estimated from public data</span>`);
  const [o, plat, top] = await Promise.all([api("overview"), api("platform?range=" + S.range), api("games?" + qs({ limit: 300, filter: "playing" }))]);
  S.overview = o;
  const e = o.estimate;
  if (!e) {
    const c = o.last_cycle;
    root.innerHTML = `<div class="page"><div class="empty"><b>Waiting for the first complete poll</b>
      ${o.tracker.running ? `The tracker is running. ${c ? `The current poll has ${fmt.int(c.games_polled)} games so far.` : "The first poll starts within a minute."}` : (o.tracker.managed ? "Start the tracker in PufferPanel to collect data." : "Start the tracker to collect data (sidebar button, or <span class='mono'>ccu start</span> in a terminal).")}
      <br>${fmt.int(o.games.tracked)} games are tracked.</div></div>`;
    return;
  }
  const blue = css("--s-total"), orange = css("--s-bot"), aqua = css("--s-real"), gray = css("--ink-3");
  const real = e.est_total - e.bot_mid;
  const share = e.bot_mid / e.est_total;
  const san = e.sanity || {};
  root.innerHTML = `<div class="page">
    <div class="hero">
      ${heroStat({ label: "Players online, estimated", key: blue, value: fmt.big(e.est_total),
        range: `Range ${fmt.big(e.est_low)} to ${fmt.big(e.est_high)}`,
        foot: `${deltaTxt(e.est_total, e.h1, "1h ago")}${deltaTxt(e.est_total, e.d1, "24h ago")}<span>Poll at ${fmt.time(e.slot_ts)}</span>` })}
      ${heroStat({ label: "Suspected bots", key: orange, value: fmt.big(e.bot_mid),
        range: `Range ${fmt.big(e.bot_low)} to ${fmt.big(e.bot_high)}`,
        foot: `<span>${(share * 100).toFixed(1)}% of players, estimated</span>` })}
      ${heroStat({ label: "Real players, estimated", key: aqua, value: fmt.big(real),
        range: `Range ${fmt.big(e.est_total - e.bot_high)} to ${fmt.big(e.est_total - e.bot_low)}`,
        foot: `<span>About ${fmt.big(e.afk_mid)} of them look AFK</span>` })}
      ${heroStat({ label: "Coverage", value: fmt.pct(e.coverage), range: `${fmt.big(e.counted)} counted in ${fmt.int(e.games_polled)} games`,
        foot: `<span>${fmt.int(o.games.tracked)} games tracked, ${fmt.int(o.games.new_24h)} new today</span>` })}
    </div>
    <div class="grid-main">
      <div>
        <section class="panel">
          <div class="panel-head"><h2>Players online</h2>
            <div class="legend">
              <span><span class="key-line" style="background:${blue}"></span>Estimated total</span>
              <span><span class="key-line dash" style="color:${gray}"></span>Counted in tracked games</span>
              <span><span class="key-line" style="background:${aqua}"></span>Real players, est.</span>
              <span><span class="key-band" style="background:${hexA(blue, .22)}"></span>Range</span>
              <span><span class="key-off"></span>Tracker offline</span>
            </div></div>
          <div class="chart" id="c-main"></div>
          <div class="muted small" style="margin-top:8px">The total adds a fitted tail for games we don't track. Real players = total minus suspected bots; both are estimates.</div>
        </section>
        <div class="two" style="margin-top:18px">
          <section class="panel">
            <div class="panel-head"><h3>Suspected bots, estimated</h3>
              <div class="legend"><span><span class="key-line" style="background:${orange}"></span>Middle</span><span><span class="key-band" style="background:${hexA(orange, .3)}"></span>Range</span></div></div>
            <div class="chart" id="c-bots"></div>
          </section>
          <section class="panel">
            <div class="panel-head"><h3>Coverage of the estimate</h3><span class="hint">Share counted directly</span></div>
            <div class="chart" id="c-cov"></div>
          </section>
        </div>
        <section class="panel" style="margin-top:18px">
            <div class="panel-head"><h3>How this estimate is made</h3></div>
            <div class="kv" style="grid-template-columns:repeat(4,minmax(0,1fr))">
              <div><span>Counted directly</span><b>${fmt.int(e.counted)}</b></div>
              <div><span>Added by the curve fit</span><b>${fmt.int(e.est_total - e.counted)}</b></div>
              <div><span>Curve exponent</span><b>${e.tail_exponent != null ? e.tail_exponent.toFixed(2) : "–"}</b></div>
              <div><span>Ranks we see fully</span><b>${e.details && e.details.depth ? fmt.int(e.details.depth) : "–"}</b></div>
            </div>
            <p class="muted small" style="margin:14px 0 0">Every tracker sums the games it knows, so a sum is a floor. We fit a power law to the biggest games and extend it to the 20k to 60k games that have anyone in them at a time (RoWatcher: almost all of Roblox's 18M experiences are empty). The range comes from that assumption.${e.details && e.details.note ? " " + esc(e.details.note) : ""}</p>
          </section>
      </div>
      <div>
        <section class="panel">
          <div class="panel-head"><h3>Compared with published figures</h3></div>
          <div class="callout ${san.status === "within" ? "info" : "warn"}">${san.status === "within" ? ICON.info : ICON.warn}
            <div><b>${san.status === "below" ? "Below the published range" : san.status === "above" ? "Above the published range" : san.status === "within" ? "Near the published range" : "No comparison yet"}</b><br>${san.ours_pct != null ? `Ours: ${san.ours_pct.toFixed(1)}% of players online. Published: ${san.published.low}% to ${san.published.high}% of daily users, alt accounts included (Hindenburg, 2024). Different units, and Roblox has kicked bots in real time since August 2026.` : esc(san.message || "")}</div></div>
          <div style="margin-top:10px"><a href="#/research">Open the research panel</a></div>
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Alerts</h3><a class="small" href="#/alerts">All alerts</a></div>
          <div class="feed">${o.alerts.length ? o.alerts.slice(0, 5).map(feedItem).join("") : '<div class="muted small">No alerts yet.</div>'}</div>
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Biggest games now</h3><a class="small" href="#/games">All games</a></div>
          <div class="mini-list">${top.items.slice(0, 7).map(g => `<div class="mini-row" data-id="${g.universe_id}">${gIcon(g, "sm")}
            <div style="min-width:0"><div class="mini-name">${esc(g.name)}</div><div class="mini-sub">${change(g.cur_playing, g.playing_1h)} <span class="muted">in 1h</span></div></div>
            <div class="num" style="font-weight:600">${fmt.big(g.cur_playing)}</div></div>`).join("")}</div>
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Biggest moves in the last hour</h3><span class="hint">Games over 300 players</span></div>
          <div class="mini-list">${movers(top.items)}</div>
        </section>
      </div>
    </div></div>`;
  for (const r of $$(".mini-row", root)) r.onclick = () => (location.hash = "#/game/" + r.dataset.id);

  const s = plat.series;
  const realS = s.est_total.map((v, i) => v == null || s.bot_mid[i] == null ? null : v - s.bot_mid[i]);
  if (s.t.length) {
    chart($("#c-main", root), {
      height: 330, offline: plat.offline, bucket: plat.bucket,
      data: [s.t, s.est_high, s.est_low, s.est_total, s.counted, realS],
      series: [
        { band: true, label: "high" }, { band: true, label: "low" },
        { label: "Estimated total", color: blue },
        { label: "Counted", color: gray, width: 1.5, dash: [5, 4] },
        { label: "Real players, est.", color: aqua },
      ],
      bands: [{ series: [1, 2], fill: hexA(blue, 0.12) }],
      tip: (u, i) => [
        tipRow(blue, "Estimated total", fmt.int(s.est_total[i])),
        `<div class="tt-row"><span class="tt-k" style="padding-left:22px">range</span><span class="muted">${fmt.big(s.est_low[i])} to ${fmt.big(s.est_high[i])}</span></div>`,
        tipRow(gray, "Counted", fmt.int(s.counted[i]), true),
        tipRow(aqua, "Real players, est.", fmt.int(realS[i])),
        tipRow(orange, "Suspected bots, est.", fmt.int(s.bot_mid[i])),
        `<div class="tt-row"><span class="tt-k" style="padding-left:22px">range</span><span class="muted">${fmt.big(s.bot_low[i])} to ${fmt.big(s.bot_high[i])}</span></div>`,
        `<div class="tt-row"><span class="tt-k" style="padding-left:22px">coverage</span><span class="muted">${fmt.pct(s.coverage[i])}</span></div>`,
      ].join(""),
    });
    chart($("#c-bots", root), {
      height: 190, offline: plat.offline, bucket: plat.bucket,
      data: [s.t, s.bot_high, s.bot_low, s.bot_mid],
      series: [{ band: true }, { band: true }, { label: "Suspected bots", color: orange }],
      bands: [{ series: [1, 2], fill: hexA(orange, 0.22) }],
      tip: (u, i) => tipRow(orange, "Suspected bots", fmt.int(s.bot_mid[i])) +
        `<div class="tt-row"><span class="tt-k" style="padding-left:22px">range</span><span class="muted">${fmt.big(s.bot_low[i])} to ${fmt.big(s.bot_high[i])}</span></div>` +
        `<div class="tt-row"><span class="tt-k" style="padding-left:22px">share</span><span class="muted">${s.est_total[i] ? (s.bot_mid[i] / s.est_total[i] * 100).toFixed(1) + "%" : "–"}</span></div>`,
    });
    chart($("#c-cov", root), {
      height: 190, offline: plat.offline, bucket: plat.bucket, yRange: [0, 1], yFmt: v => Math.round(v * 100) + "%",
      data: [s.t, s.coverage],
      series: [{ label: "Coverage", color: blue }],
      tip: (u, i) => tipRow(blue, "Coverage", fmt.pct(s.coverage[i], 1)) + `<div class="tt-row"><span class="tt-k">Games polled</span><b>${fmt.int(s.games_polled[i])}</b></div>`,
    });
  }
}
function movers(items) {
  const m = items.filter(g => g.playing_1h >= 300 && g.cur_playing != null)
    .map(g => ({ g, p: (g.cur_playing - g.playing_1h) / g.playing_1h }))
    .sort((a, b) => Math.abs(b.p) - Math.abs(a.p)).slice(0, 6);
  if (!m.length) return '<div class="muted small">Needs at least an hour of polls.</div>';
  return m.map(({ g }) => `<div class="mini-row" data-id="${g.universe_id}">${gIcon(g, "sm")}
    <div style="min-width:0"><div class="mini-name">${esc(g.name)}</div><div class="mini-sub">${fmt.int(g.playing_1h)} to ${fmt.int(g.cur_playing)}</div></div>
    <div>${change(g.cur_playing, g.playing_1h)}</div></div>`).join("");
}

// ---------------------------------------------------------------- Games (virtual table)
const COLS = [
  { k: null, l: "" }, { k: "name", l: "Game" }, { k: "playing", l: "Players", r: 1 }, { k: "change1h", l: "1h", r: 1 },
  { k: "change24h", l: "24h", r: 1 }, { k: null, l: "Last 24 hours" }, { k: "bot", l: "Bot suspicion" },
  { k: "afk", l: "AFK-like" }, { k: null, l: "Research" },
];
const FILTERS = [["all", "All"], ["playing", "With players"], ["suspicious", "Suspected bots"], ["afk", "AFK-heavy"], ["evidence", "Research evidence"], ["new", "Found today"]];

function gameRowHtml(it) {
  return `${gIcon(it)}<div class="tname"><b>${esc(it.name || "Unknown game")}</b><span>${esc(it.creator_name || "")}${it.genre_l1 ? `<em class="genre">${esc(it.genre_l1)}</em>` : ""}</span></div>
    <div class="tnum big">${fmt.int(it.cur_playing)}</div><div class="tnum">${change(it.cur_playing, it.playing_1h)}</div>
    <div class="tnum">${change(it.cur_playing, it.playing_24h)}</div><div>${spark(it.spark)}</div>
    <div>${botBadge(it.bot_score)}</div><div>${afkBadge(it.afk_score)}</div><div>${evBadge(it.evidence_label)}</div>`;
}
const skelHtml = '<div class="gicon"></div><div><div class="skeleton" style="width:60%"></div></div><div class="skeleton"></div><div></div><div></div><div></div><div></div><div></div><div></div>';

async function viewGames(root) {
  const g = S.games;
  setCrumbs(`<h1>Games</h1><span class="sub" id="gsub"></span>`);
  root.innerHTML = `<div class="page">
    <div class="toolbar">
      <label class="search">${ICON.search}<input id="gq" placeholder="Search name, creator or ID" value="${esc(g.q)}" autocomplete="off"></label>
      <div class="chips" id="gchips">${FILTERS.map(([k, l]) => `<button class="chip${g.filter === k ? " on" : ""}" data-f="${k}">${l}</button>`).join("")}</div>
      <div class="count-note" id="gcount"></div>
    </div>
    <div class="table"><div class="trow thead" id="ghead"></div><div class="tscroll" id="gscroll"><div class="tbody" id="gbody"></div></div></div></div>`;
  const ROW = 58, PAGE = 100;
  const scroll = $("#gscroll", root), body = $("#gbody", root), head = $("#ghead", root), countEl = $("#gcount", root), chipsEl = $("#gchips", root);
  let cache = new Map(), pending = new Set(), rendered = new Map(), total = 0, gen = 0, raf = 0;

  const fit = () => { scroll.style.height = Math.max(240, innerHeight - scroll.getBoundingClientRect().top - 34) + "px"; };
  const drawHead = () => {
    head.innerHTML = COLS.map(c => {
      const on = c.k && c.k === g.sort;
      return `<div class="${c.r ? "r" : ""}${on ? " sorted" : ""}" ${c.k ? `data-k="${c.k}"` : 'style="cursor:default"'}>${c.l}${on ? (g.dir === "asc" ? ICON.sortUp : ICON.sortDown) : ""}</div>`;
    }).join("");
  };
  async function load(p) {
    if (cache.has(p) || pending.has(p)) return;
    pending.add(p);
    const my = gen;
    try {
      const d = await api("games?" + qs({ offset: p * PAGE, limit: PAGE, sort: g.sort, dir: g.dir, q: g.q, filter: g.filter }));
      if (my !== gen) return;
      total = d.total;
      cache.set(p, d.items);
      body.style.height = total * ROW + "px";
      countEl.textContent = `${fmt.int(total)} games`;
      if ($("#gsub")) $("#gsub").textContent = g.filter === "all" && !g.q ? "Every active game the crawler has found" : `${fmt.int(total)} matching`;
      paint();
    } finally { pending.delete(p); }
  }
  function paint() {
    raf = 0;
    const st = scroll.scrollTop, vh = scroll.clientHeight;
    const first = Math.max(0, Math.floor(st / ROW) - 8), last = Math.min(total || PAGE, Math.ceil((st + vh) / ROW) + 8);
    for (let p = Math.floor(first / PAGE); p <= Math.floor(Math.max(first, last - 1) / PAGE); p++) load(p);
    for (const [i, el] of rendered) if (i < first || i >= last) { el.remove(); rendered.delete(i); }
    for (let i = first; i < last; i++) {
      const it = (cache.get(Math.floor(i / PAGE)) || [])[i % PAGE];
      const have = rendered.get(i);
      if (have && (have.dataset.id || !it)) continue;
      if (!it && total && i >= total) continue;
      const el = have || document.createElement("div");
      el.className = "trow";
      el.style.top = i * ROW + "px";
      if (it) { el.dataset.id = it.universe_id; el.innerHTML = gameRowHtml(it); } else el.innerHTML = skelHtml;
      if (!have) { body.appendChild(el); rendered.set(i, el); }
    }
  }
  const schedule = () => { if (!raf) raf = requestAnimationFrame(paint); };
  function reset(keepScroll) {
    gen++; cache = new Map(); pending = new Set();
    for (const el of rendered.values()) el.remove();
    rendered = new Map();
    if (!keepScroll) scroll.scrollTop = 0;
    drawHead();
    load(Math.floor(scroll.scrollTop / ROW / PAGE));
  }
  scroll.addEventListener("scroll", schedule, { passive: true });
  body.addEventListener("click", ev => { const r = ev.target.closest(".trow[data-id]"); if (r) location.hash = "#/game/" + r.dataset.id; });
  head.addEventListener("click", ev => {
    const c = ev.target.closest("[data-k]");
    if (!c) return;
    const k = c.dataset.k;
    if (g.sort === k) g.dir = g.dir === "desc" ? "asc" : "desc"; else { g.sort = k; g.dir = k === "name" ? "asc" : "desc"; }
    reset(false);
  });
  chipsEl.addEventListener("click", ev => {
    const b = ev.target.closest("[data-f]");
    if (!b) return;
    g.filter = b.dataset.f;
    $$(".chip", chipsEl).forEach(x => x.classList.toggle("on", x === b));
    reset(false);
  });
  let deb;
  $("#gq", root).addEventListener("input", ev => { clearTimeout(deb); deb = setTimeout(() => { g.q = ev.target.value.trim(); reset(false); }, 220); });
  const onResize = () => { fit(); schedule(); };
  addEventListener("resize", onResize);
  reset(false);
  return { refresh: () => reset(true), mounted: onResize, cleanup: () => removeEventListener("resize", onResize) };
}

// ---------------------------------------------------------------- Game detail
function ring(score, color, label, sub) {
  const C = 2 * Math.PI * 40, v = score == null ? 0 : Math.max(0, Math.min(1, score));
  return `<div style="text-align:center"><svg class="ring" viewBox="0 0 96 96"><circle class="bg" cx="48" cy="48" r="40"/>
    <circle class="fg" cx="48" cy="48" r="40" style="stroke:${color};stroke-dasharray:${C.toFixed(1)};stroke-dashoffset:${(C * (1 - v)).toFixed(1)}"/>
    <text x="48" y="56" text-anchor="middle">${score == null ? "–" : score.toFixed(2)}</text></svg>
    <div style="font-weight:600;font-size:13px;margin-top:4px">${label}</div><div class="muted small">${sub}</div></div>`;
}

async function viewGame(root, id) {
  const d = await api(`game/${encodeURIComponent(id)}?range=${S.range}`);
  if (d.error) { root.innerHTML = `<div class="page empty"><b>Not tracked</b>${esc(d.error)}</div>`; return; }
  const g = d.game, sc = d.score;
  setCrumbs(`<a class="back" href="#/games">${ICON.back}Games</a><h1 style="max-width:520px;overflow:hidden;text-overflow:ellipsis">${esc(g.name)}</h1>`);
  const blue = css("--s-total"), orange = css("--s-bot");
  const lvl = botLevel(sc && sc.bot_score);
  const reasons = sc && sc.reasons ? sc.reasons : {};
  const last = d.samples[0];
  root.innerHTML = `<div class="page">
    <div class="ghead">${gIcon(g, "lg")}<div style="min-width:0">
      <h2>${esc(g.name)}</h2>
      <div class="meta"><span>by ${esc(g.creator_name || "unknown")}</span>${g.genre_l1 ? `<span>${esc(g.genre_l1)}${g.genre_l2 ? ", " + esc(g.genre_l2) : ""}</span>` : ""}
        <span>Created ${fmt.iso(g.created)}</span><span>Updated ${fmt.iso(g.updated)}</span>
        <a href="https://www.roblox.com/games/${encodeURIComponent(g.root_place_id || "")}" target="_blank" rel="noopener">Open on Roblox ${ICON.ext}</a></div>
      <div class="badges">${botBadge(sc && sc.bot_score, true)}${sc && sc.afk_score >= 0.3 ? afkBadge(sc.afk_score) : ""}${evBadge(sc && sc.evidence_label)}
        ${g.active ? "" : '<span class="badge">Not seen lately</span>'}</div></div></div>
    <section class="panel" style="margin-bottom:18px"><div class="kv">
      <div><span>Players now</span><b>${fmt.int(g.cur_playing)}</b></div>
      <div><span>1 hour ago</span><b>${fmt.int(g.playing_1h)}</b></div>
      <div><span>24 hours ago</span><b>${fmt.int(g.playing_24h)}</b></div>
      <div><span>24h peak</span><b>${fmt.int(g.peak_24h)}</b></div>
      <div><span>Visits</span><b>${fmt.big(g.visits)}</b></div>
      <div><span>Favorites</span><b>${fmt.big(g.favorites)}</b></div>
      <div><span>Likes / dislikes</span><b>${fmt.big(g.up_votes)} / ${fmt.big(g.down_votes)}</b></div>
      <div><span>Max players per server</span><b>${fmt.int(g.max_players)}</b></div>
      <div><span>Tracked since</span><b>${fmt.date(g.first_seen)}</b></div>
    </div></section>
    <div class="two">
      <div>
        <section class="panel">
          <div class="panel-head"><h2>Players</h2><div class="legend">
            <span><span class="key-line" style="background:${blue}"></span>Players${d.bucket > 900 ? " (average)" : ""}</span>
            ${d.bucket > 900 ? `<span><span class="key-band" style="background:${hexA(blue, .18)}"></span>Low to high</span>` : ""}
            <span><span class="key-off"></span>Tracker offline</span></div></div>
          <div class="chart" id="c-game"></div>
          ${d.history ? `<p class="muted small" style="margin:10px 0 0">${d.history.until ? `Before ${fmt.date(d.history.until)}: daily` : "Daily"} history from ${d.history.sources.map(h => `<a href="${esc(h.url)}" target="_blank" rel="noopener">${esc(h.title)} (${esc(h.site)})</a>, ${esc(h.license)}`).join(" and ")}${d.history.until ? "; after that, this tracker's own polls" : ""}.${d.history.sources.map(h => " " + histTrust(h.title, h.agreement)).join("")}</p>` : ""}
        </section>
        <section class="panel">
          <div class="panel-head"><h2>Signals</h2><span class="hint">Score, then how sure the signal is</span></div>
          ${d.signals.map(s => signalRow(s)).join("")}
        </section>
      </div>
      <div>
        <section class="panel">
          <div class="panel-head"><h2>Suspicion</h2><span class="hint">${sc ? "Scored " + fmt.ago(sc.computed_at) : "Not scored yet"}</span></div>
          ${sc ? `<div class="score-dial" style="justify-content:space-around">
              ${ring(sc.bot_score, orange, "Bot suspicion", lvl ? lvl[1] : "")}
              ${ring(sc.afk_score, css("--ink-3"), "AFK-like", sc.afk_score >= 0.6 ? "AFK-heavy" : sc.afk_score >= 0.3 ? "Some AFK" : "Low")}</div>
            <div class="callout info" style="margin-top:16px">${ICON.info}<div>Suspected bots in this game, estimated: <b>${fmt.int(sc.bot_ccu_low)} to ${fmt.int(sc.bot_ccu_high)}</b> of ${fmt.int(sc.playing)} players (middle ${fmt.int(sc.bot_ccu_mid)}).
              ${reasons.two_signal_cap ? "<br>Capped at 0.45: fewer than two independent bot signals agree." : ""}
              ${sc.afk_ccu_mid ? `<br>About ${fmt.int(sc.afk_ccu_mid)} look AFK (not counted as bots).` : ""}</div></div>`
            : `<div class="muted">Scoring runs hourly once the game has ${S.overview ? "" : ""}at least 50 players and a few polls of history.</div>`}
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Research evidence</h3><span class="hint">${d.evidence.length} sources</span></div>
          ${d.evidence.length ? d.evidence.map(evCard).join("") : '<div class="muted small">No published reports about this game in the evidence table.</div>'}
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Server sample</h3><span class="hint">${last ? fmt.ago(last.ts) : "Top games only"}</span></div>
          ${last ? `<div class="kv">
              <div><span>Servers seen</span><b>${fmt.int(last.servers_seen)}</b></div>
              <div><span>Players seen</span><b>${fmt.int(last.players_seen)}</b></div>
              <div><span>Full servers</span><b>${fmt.pct(last.full_share)}</b></div>
              <div><span>Most common size</span><b>${fmt.pct(last.modal_count_share)}</b></div>
              <div><span>Ping median</span><b>${last.ping_p50 != null ? Math.round(last.ping_p50) + " ms" : "–"}</b></div>
              <div><span>FPS average</span><b>${last.fps_mean != null ? last.fps_mean.toFixed(1) : "–"}</b></div></div>
              <p class="muted small" style="margin:12px 0 0">The public server list is partial (one page of up to 100 servers), so these are a sample.</p>`
            : '<div class="muted small">Server lists are sampled for the 30 biggest games every hour.</div>'}
        </section>
        <section class="panel">
          <div class="panel-head"><h3>Found through</h3></div>
          <div class="small">${d.sources.length ? d.sources.slice(0, 12).map(s => `<div style="display:flex;justify-content:space-between;gap:10px;padding:3px 0"><span>${esc(s.source_type)}: ${esc(s.source_key)}</span><span class="muted tab">${s.hits}×</span></div>`).join("") : '<span class="muted">–</span>'}</div>
        </section>
        ${d.alerts.length ? `<section class="panel"><div class="panel-head"><h3>Alerts</h3></div><div class="feed">${d.alerts.map(feedItem).join("")}</div></section>` : ""}
      </div>
    </div></div>`;

  const s = d.series;
  if (s.t.length) {
    const banded = d.bucket > 900;
    chart($("#c-game", root), {
      height: 280, offline: d.offline, bucket: d.bucket,
      data: banded ? [s.t, s.max, s.min, s.playing] : [s.t, s.playing],
      series: banded ? [{ band: true }, { band: true }, { label: "Players", color: blue }] : [{ label: "Players", color: blue }],
      bands: banded ? [{ series: [1, 2], fill: hexA(blue, 0.16) }] : [],
      tip: (u, i) => tipRow(blue, "Players", fmt.int(s.playing[i])) + (banded ? `<div class="tt-row"><span class="tt-k">Low to high</span><span class="muted">${fmt.int(s.min[i])} to ${fmt.int(s.max[i])}</span></div>` : ""),
    });
  } else $("#c-game", root).innerHTML = '<div class="chart-empty" style="height:200px">No polls in this range.</div>';
}
function histTrust(name, a) {
  if (!a) return "";
  if (!a.checked) return `${esc(name)} isn't checked against our polls yet (${a.overlap_days} shared ${a.overlap_days === 1 ? "day" : "days"}), so its days count ${a.weight.toFixed(2)}× ours in the scores.`;
  return `${esc(name)} matches our polls within ${Math.round(a.median_error * 100)}% over ${a.overlap_days} shared days, so its days count ${a.weight.toFixed(2)}× ours in the scores.`;
}
// v6: how a bot score becomes a share of a game's players, and what the fit is based on.
function shareCurveHtml(sh) {
  const head = `<h4 style="margin:16px 0 6px">Bot score to bot share</h4>`;
  if (!sh) return `${head}<p class="muted small" style="margin:0">Starting curve: a score of 1.0 means up to 60% bots (60% × score²). Press Recalibrate to check it against the labels.</p>`;
  const curve = `${fmt.pct(sh.max)} × score<sup>${(+sh.exponent).toFixed(2).replace(/\.?0+$/, "")}</sup>`;
  const pts = (sh.points || []).filter(p => p.stated);
  const list = pts.length ? `<div class="small" style="margin-top:6px">${pts.map(p => `<div>${esc(p.name || String(p.universe_id))}: stated ${fmt.pct(p.share)} bots (${esc(p.confidence || "low")} confidence, ${esc(p.as_of || "")})${p.score != null ? `, score ${(+p.score).toFixed(2)}` : ""}${p.source ? ` <span class="muted">${esc(p.source)}</span>` : ""}</div>`).join("")}</div>` : "";
  const why = sh.fitted
    ? `Fitted from ${sh.n_stated} games with a stated bot share and ${sh.n_points - sh.n_stated} games labelled real (counted as mostly human). The starting curve still counts a little, so new labels move it partway.`
    : `Using the starting curve: ${sh.n_stated} of ${sh.min_stated} games with a stated bot share so far. It is fitted once there are ${sh.min_stated}; one game alone would move every game's estimate.`;
  return `${head}<p class="small" style="margin:0"><b>${curve}</b></p><p class="muted small" style="margin:4px 0 0">${why}</p>${list}`;
}
function signalRow(s) {
  const isBot = s.label === "bot";
  const w = isBot ? s.weight_bot : s.weight_afk;
  return `<div class="signal">
    <div class="signal-name">${esc(s.title)} <span class="tag">${isBot ? "bot" : "AFK"} signal</span>${w != null ? `<span class="muted small" title="Fitted weight in the ${isBot ? "bot" : "AFK"} model">weight ${w.toFixed(1)}</span>` : ""}</div>
    <div class="bar ${isBot ? "" : "afk"}" title="Score ${s.score != null ? s.score.toFixed(2) : "–"}"><i style="width:${((s.score || 0) * 100).toFixed(0)}%"></i></div>
    <div class="val">${s.score != null ? s.score.toFixed(2) : "–"}</div>
    <div class="signal-detail">${esc(s.detail)}${s.confidence != null ? ` <span class="muted">(confidence ${s.confidence.toFixed(2)})</span>` : ""}</div>
    ${s.evidence ? `<div class="signal-ev">${esc(s.evidence)}</div>` : ""}</div>`;
}
function evCard(e) {
  return `<div class="ev-card"><div class="ev-claim"><span class="tag">${esc(e.kind.replace(/_/g, " "))}</span> ${esc(e.claim)}</div>
    ${e.quote ? `<div class="q">"${esc(e.quote)}"</div>` : ""}
    ${e.rebuttal ? `<div class="q" style="border-color:var(--warn)">Disputed: ${esc(e.rebuttal)}</div>` : ""}
    <div class="src"><a href="${esc(e.source_url)}" target="_blank" rel="noopener">${esc(e.source_title || e.publisher || "Source")} ${ICON.ext}</a>
      <span>${esc(e.source_date || "")}</span><span>Tier ${esc(e.source_tier || "?")}</span><span>${esc(e.confidence || "")} confidence</span></div></div>`;
}

// ---------------------------------------------------------------- Suspicious
async function viewSuspicious(root) {
  setCrumbs(`<h1>Suspicious games</h1><span class="sub">Ranked by score; suspicions, not proof</span>`);
  const d = await api("suspicious?kind=" + S.suspKind + "&limit=150");
  const afk = S.suspKind === "afk";
  root.innerHTML = `<div class="page">
    <div class="toolbar"><div class="seg" id="skind"><button data-k="bot" class="${afk ? "" : "on"}">Suspected bots</button><button data-k="afk" class="${afk ? "on" : ""}">AFK-heavy</button></div>
      <div class="count-note">${afk ? "AFK players are real accounts idling; they are not counted as bots." : "Scores need two independent bot signals to pass 0.45."}</div></div>
    ${d.items.length && (d.items[0][afk ? "afk_score" : "bot_score"] || 0) < 0.3 ? `<div class="callout info" style="margin-bottom:14px">${ICON.info}<div><b>No game stands out yet.</b> Most signals compare a game with its own history (daily curve, jumps, votes against traffic), so scores firm up after about a day of polls. Until then games are ranked by size.</div></div>` : ""}
    <div class="table">${d.items.length ? d.items.map((it, i) => suspRow(it, i, afk)).join("") : '<div class="empty"><b>Nothing scored yet</b>Scoring runs hourly after a few polls.</div>'}</div></div>`;
  $("#skind", root).onclick = ev => { const b = ev.target.closest("[data-k]"); if (b) { S.suspKind = b.dataset.k; route(true); } };
  for (const r of $$(".susp", root)) r.onclick = () => (location.hash = "#/game/" + r.dataset.id);
}
function suspRow(it, i, afk) {
  const rs = afk ? (it.reasons.afk || []).map(n => S.signalTitles[n] || n.replace(/_/g, " "))
    : (it.reasons.bot || []).filter(r => r.contribution > 0).slice(0, 3).map(r => `${r.title}: ${r.detail}`);
  return `<div class="susp" data-id="${it.universe_id}"><div class="rank">${i + 1}</div>${gIcon(it)}
    <div style="min-width:0"><div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(it.name)} ${evBadge(it.evidence_label)}</div>
      <div class="reasons ${afk ? "afk" : ""}">${rs.length ? rs.map(r => `<div>${esc(r)}</div>`).join("") : '<div class="muted">No strong signal</div>'}</div></div>
    <div class="tnum"><div style="font-weight:600">${fmt.int(it.cur_playing)} players</div>
      <div class="muted small">${afk ? `about ${fmt.int(it.afk_ccu_mid)} AFK` : `${fmt.int(it.bot_ccu_low)} to ${fmt.int(it.bot_ccu_high)} bots, est.`}</div></div>
    <div>${afk ? afkBadge(it.afk_score) : botBadge(it.bot_score, true)}</div>
    <div>${spark(it.spark)}</div></div>`;
}

// ---------------------------------------------------------------- Research
async function viewResearch(root) {
  setCrumbs(`<h1>Research</h1><span class="sub">Evidence behind the labels and weights</span>`);
  const d = await api("research");
  for (const s of d.signals) S.signalTitles[s.name] = s.title;
  const san = d.sanity || {}, pub = d.published || {};
  const max = Math.max(40, (pub.high || 0) * 1.3, (san.ours_high_pct || 0) * 1.2);
  const X = v => `${Math.max(0, Math.min(100, (v / max) * 100)).toFixed(2)}%`;
  const groups = { botted: [], real: [], afk: [], mixed: [] };
  for (const l of d.labels) (groups[l.label] || groups.mixed).push(l);
  const sigTitle = n => S.signalTitles[n] || n;
  const cur = d.current, pri = d.prior;
  const calib = d.calibration[0];
  root.innerHTML = `<div class="page">
    <section class="panel">
      <div class="panel-head"><h2>Our bot share compared with published figures</h2><span class="hint">Percent of players</span></div>
      ${san.ours_pct != null && pub.low != null ? `<div class="rangebar">
        <div class="track"></div>
        <div class="pub" style="left:${X(pub.low)};width:calc(${X(pub.high)} - ${X(pub.low)})"></div>
        <div class="ours" style="left:${X(san.ours_low_pct)};width:max(4px, calc(${X(san.ours_high_pct)} - ${X(san.ours_low_pct)}))"></div>
        <div class="mark" style="left:${X(san.ours_pct)}"></div>
        <div class="lbl" style="left:${X(san.ours_pct)};top:-2px">Ours ${san.ours_pct.toFixed(1)}% (${san.ours_low_pct.toFixed(1)} to ${san.ours_high_pct.toFixed(1)})</div>
        <div class="lbl" style="left:calc((${X(pub.low)} + ${X(pub.high)}) / 2);top:-2px">Published ${pub.low}% to ${pub.high}%</div>
        <div class="ticks"><span>0%</span><span>${Math.round(max / 4)}%</span><span>${Math.round(max / 2)}%</span><span>${Math.round(max * 3 / 4)}%</span><span>${Math.round(max)}%</span></div>
      </div>` : ""}
      <div class="callout ${san.status === "within" ? "info" : "warn"}" style="margin-top:14px">${san.status === "within" ? ICON.info : ICON.warn}<div>${esc(san.message || "No estimate yet.")}</div></div>
    </section>

    <h2 class="section-title">Labelled games</h2>
    <p class="muted small" style="margin:-6px 0 14px">Labels come from the research evidence, weighted by source tier, confidence, age (half-life one year) and rebuttals. They train the signal weights. Our current scores sit beside them so you can see where the model agrees.</p>
    <div class="label-cols">${[["botted", "Reported botted"], ["real", "Reported real"], ["afk", "AFK-heavy"], ["mixed", "Mixed reports"]].map(([k, t]) => `
      <section class="panel label-col"><h4>${evBadge(k)}<span class="muted small">${groups[k].length}</span></h4>
        ${groups[k].length ? groups[k].map(l => `<div class="mini-row" data-id="${l.universe_id}">${gIcon(l, "sm")}<div style="min-width:0"><div class="mini-name">${esc(l.name)}</div>
          <div class="mini-sub">${l.playing != null ? fmt.big(l.playing) + " players" : "not polled yet"}</div></div>
          <div style="text-align:right">${botBadge(l.bot_score)}${l.afk_score >= 0.3 ? `<div style="margin-top:3px">${afkBadge(l.afk_score)}</div>` : ""}</div></div>`).join("") : '<div class="muted small">None</div>'}
      </section>`).join("")}</div>

    <div class="two" style="margin-top:18px">
      <section class="panel">
        <div class="panel-head"><h2>Signal weights</h2><span class="hint">${calib ? `Fitted ${fmt.ago(calib.ts)} from ${calib.n_labels} labels (${esc(calib.trigger)})` : "Prior weights (not fitted yet)"}</span></div>
        <table class="plain weights"><thead><tr><th>Signal</th><th class="n">Bot prior</th><th class="n">Bot now</th><th class="n">AFK prior</th><th class="n">AFK now</th><th>Documented cases</th></tr></thead><tbody>
        ${d.signals.map(s => `<tr><td>${esc(s.title)}</td><td class="n">${(pri.bot.weights[s.name] ?? 0).toFixed(1)}</td><td class="n"><b>${(cur.bot.weights[s.name] ?? 0).toFixed(2)}</b></td>
          <td class="n">${(pri.afk.weights[s.name] ?? 0).toFixed(1)}</td><td class="n"><b>${(cur.afk.weights[s.name] ?? 0).toFixed(2)}</b></td>
          <td class="small muted">${d.signals_evidence.filter(x => x.plugin === s.name).length} sources</td></tr>`).join("")}
        </tbody></table>
        ${calib && calib.notes ? `<p class="muted small" style="margin:12px 0 0">${esc(calib.notes)}</p>` : ""}
        <p class="muted small" style="margin:8px 0 0">Weights are pulled toward the priors (strength 4) so a handful of labels can't swing them far. Run <span class="mono">ccu recalibrate</span> or the Recalibrate button after adding evidence.</p>
        ${shareCurveHtml(cur.share)}
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Published estimates</h2></div>
        ${d.estimates.map(e => `<div class="ev-card"><div class="ev-claim"><b>${esc(e.publisher || "")}</b>${e.publisher_stake ? ` <span class="tag">${esc(e.publisher_stake)}</span>` : ""}
          ${e.bot_pct_low != null ? ` <span class="num">${e.bot_pct_low}${e.bot_pct_high != null ? " to " + e.bot_pct_high : "+"}% of ${esc(e.metric || "")}</span>` : ""}</div>
          <div class="q">${esc(e.claim)}</div>
          <div class="src"><a href="${esc(e.source_url)}" target="_blank" rel="noopener">${esc(e.source_title || "Source")} ${ICON.ext}</a><span>${esc(e.source_date || "")}</span><span>${esc(e.confidence || "")} confidence</span></div></div>`).join("")}
      </section>
    </div>

    <section class="panel" style="margin-top:18px">
      <div class="panel-head"><h2>Totals compared with reference points</h2><span class="hint">Our counted and estimated totals near each date</span></div>
      <table class="plain"><thead><tr><th>Date</th><th>Scope</th><th class="n">Reference</th><th class="n">Ours</th><th class="n">Gap</th><th>Source</th></tr></thead><tbody>
      ${d.references.map(r => `<tr><td class="tab">${esc(r.date)}</td><td>${esc(r.scope || r.metric || "")}</td><td class="n">${fmt.big(r.value)}</td>
        <td class="n">${r.our_value != null ? fmt.big(r.our_value) : '<span class="muted">before tracking</span>'}</td>
        <td class="n">${r.gap_pct != null ? (r.gap_pct > 0 ? "+" : "") + r.gap_pct.toFixed(1) + "%" : "–"}</td>
        <td><a href="${esc(r.source_url || "#")}" target="_blank" rel="noopener">${esc(r.source || "")}</a>${r.notes ? `<div class="muted small">${esc(r.notes)}</div>` : ""}</td></tr>`).join("")}
      </tbody></table>
    </section>

    <section class="panel" style="margin-top:18px">
      <div class="panel-head"><h2>Detection signal evidence</h2><span class="hint">${d.signals_evidence.length} sources</span></div>
      <table class="plain"><thead><tr><th>Signal</th><th>Claim</th><th>Type</th><th>Source</th></tr></thead><tbody>
      ${d.signals_evidence.map(s => `<tr><td>${s.plugin ? esc(sigTitle(s.plugin)) : `<span class="muted">${esc(s.signal.replace(/_/g, " "))}</span>`}</td><td>${esc(s.claim)}</td><td class="small muted">${esc(s.evidence_type || "")}</td>
        <td class="small"><a href="${esc(s.source_url)}" target="_blank" rel="noopener">${esc(s.source_title || "Source")}</a><div class="muted">${esc(s.source_date || "")}, tier ${esc(s.source_tier || "?")}</div></td></tr>`).join("")}
      </tbody></table>
    </section></div>`;
  for (const r of $$(".mini-row", root)) r.onclick = () => (location.hash = "#/game/" + r.dataset.id);
}

// ---------------------------------------------------------------- Health
async function viewHealth(root) {
  setCrumbs(`<h1>Crawler and health</h1><span class="sub">Discovery, API limits, polls and storage</span>`);
  const d = await api("health");
  const hb = d.heartbeat || {}, cr = d.crawler, dbi = d.db;
  const lim = hb.limiters || {};
  const dbPct = Math.min(1, dbi.bytes / dbi.warn_bytes);
  const disk = dbi.disk, diskUsed = disk ? 1 - disk.free / disk.total : 0, diskLow = disk && disk.free < disk.warn;
  root.innerHTML = `<div class="page">
    <div class="hero" style="grid-template-columns:repeat(${disk ? 5 : 4},1fr)">
      ${heroStat({ label: "Tracker", value: `<span class="status-pill"><span class="dot ${d.tracker.running ? (d.tracker.healthy ? "on" : "warn") : "off"}"></span>${d.tracker.running ? (d.tracker.healthy ? "Running" : "Not responding") : "Stopped"}</span>`,
        foot: d.tracker.running ? `<span>Heartbeat ${fmt.ago(d.tracker.heartbeat)}</span>` : `<span>${d.tracker.last_stop ? "Stopped " + fmt.ago(d.tracker.last_stop) + (d.tracker.last_stop_reason ? ` (${esc(d.tracker.last_stop_reason)})` : "") : ""}</span>` })}
      ${heroStat({ label: "Games tracked", value: fmt.int(dbi.counts.games), foot: `<span>${fmt.int(d.discovery.reduce((a, b) => a + b.n, 0))} found in 48 hours</span>` })}
      ${heroStat({ label: "Explore sweep", value: fmt.pct(cr.combo_index / cr.combos), range: `${fmt.int(cr.combo_index)} of ${fmt.int(cr.combos)} country and device pairs`, foot: `<span>Sweep ${cr.sweeps + 1}, ${cr.countries} countries</span>` })}
      ${heroStat({ label: "Database", value: fmt.bytes(dbi.bytes), range: `<div class="meter ${dbPct > 0.8 ? "warnlvl" : ""}"><i style="width:${(dbPct * 100).toFixed(1)}%"></i></div>`, foot: `<span>Warning at ${fmt.bytes(dbi.warn_bytes)}</span>` })}
      ${disk ? heroStat({ label: "Free disk", value: fmt.bytes(disk.free), range: `<div class="meter ${diskLow ? "warnlvl" : ""}"><i style="width:${(diskUsed * 100).toFixed(1)}%"></i></div>`, foot: `<span${diskLow ? ' class="lv-WARNING"' : ""}>${diskLow ? "Low: below " : "of " + fmt.bytes(disk.total) + ", warning below "}${fmt.bytes(disk.warn)}</span>` }) : ""}
    </div>
    <div class="two">
      <section class="panel">
        <div class="panel-head"><h2>Games found per hour</h2><span class="hint">Last 48 hours</span></div>
        <div class="chart" id="c-disc"></div>
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Keyword search</h2><span class="hint">${fmt.int(cr.keywords_done)} of ${fmt.int(cr.keywords)} searched, ${fmt.int(cr.name_keywords)} taken from game names</span></div>
        <table class="plain"><thead><tr><th>Keyword</th><th class="n">Results</th><th class="n">New games</th><th>When</th></tr></thead><tbody>
        ${cr.recent_keywords.map(k => `<tr><td>${esc(k.keyword)}</td><td class="n">${fmt.int(k.last_results)}</td><td class="n">${fmt.int(k.last_new)}</td><td class="muted">${fmt.ago(k.last_searched)}</td></tr>`).join("")}
        </tbody></table>
        <div class="small muted" style="margin-top:10px">Found through: ${cr.sources.map(s => `${esc(s.source_type)} ${fmt.int(s.games)}`).join(", ")}</div>
      </section>
    </div>
    <div class="two" style="margin-top:18px">
      <section class="panel">
        <div class="panel-head"><h2>Rate limits</h2><span class="hint">Live from the tracker; Roblox's headers win</span></div>
        <table class="plain"><thead><tr><th>Endpoint</th><th class="n">Our pace</th><th>Roblox limit</th><th class="n">Left</th><th class="n">Backoff</th></tr></thead><tbody>
        ${Object.entries(lim).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n">${v.per_minute}/min</td><td class="small">${esc(v.limit || "–")}</td><td class="n">${v.remaining ?? "–"}</td>
          <td class="n">${v.blocked_for > 0 ? `<span class="lv-WARNING">waiting ${v.blocked_for}s</span>` : v.backoff_level ? "level " + v.backoff_level : "none"}</td></tr>`).join("") || '<tr><td colspan="5" class="muted">Shown while the tracker runs.</td></tr>'}
        </tbody></table>
        <h3 style="font-size:14px;margin:18px 0 6px">Requests in the last 24 hours</h3>
        <table class="plain"><thead><tr><th>Endpoint</th><th class="n">Requests</th><th class="n">OK</th><th class="n">429s</th><th class="n">Errors</th><th class="n">Shape</th><th class="n">Avg ms</th></tr></thead><tbody>
        ${d.api.map(a => `<tr><td>${esc(a.endpoint)}</td><td class="n">${fmt.int(a.requests)}</td><td class="n">${fmt.int(a.ok)}</td><td class="n">${a.rate_limited ? `<span class="lv-WARNING">${a.rate_limited}</span>` : 0}</td>
          <td class="n">${a.errors ? `<span class="lv-ERROR">${a.errors}</span>` : 0}</td><td class="n">${a.shape_errors ? `<span class="lv-ERROR">${a.shape_errors}</span>` : 0}</td><td class="n">${a.requests ? Math.round(a.total_ms / a.requests) : "–"}</td></tr>`).join("")}
        </tbody></table>
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Poll cycles</h2><span class="hint">Every 15 minutes</span></div>
        <table class="plain"><thead><tr><th>Slot</th><th>Status</th><th class="n">Games</th><th class="n">Counted</th><th class="n">Took</th></tr></thead><tbody>
        ${d.cycles.map(c => `<tr><td class="tab">${fmt.dt(c.slot_ts)}</td><td>${c.status === "complete" ? "Complete" : `<span class="${c.status === "failed" ? "lv-ERROR" : "lv-WARNING"}">${esc(c.status)}</span>`}</td>
          <td class="n">${fmt.int(c.games_polled)}${c.games_expected ? `<span class="muted"> / ${fmt.int(c.games_expected)}</span>` : ""}</td><td class="n">${fmt.big(c.total_counted)}</td>
          <td class="n">${c.finished_at ? Math.round(c.finished_at - c.started_at) + "s" : "–"}</td></tr>`).join("")}
        </tbody></table>
      </section>
    </div>
    <div class="two" style="margin-top:18px">
      <section class="panel">
        <div class="panel-head"><h2>Warnings and errors</h2><span class="hint">Full logs in data/logs</span></div>
        ${d.logs.length ? d.logs.map(l => `<div class="logline"><span class="muted tab">${fmt.dt(l.ts)}</span><span class="lv-${esc(l.level)}">${esc(l.level)}</span><span>${esc(l.logger)}: ${esc(l.message)}</span></div>`).join("") : '<div class="muted small">Nothing logged above INFO.</div>'}
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Sessions and storage</h2></div>
        <table class="plain"><thead><tr><th>Started</th><th>Ended</th><th>How</th></tr></thead><tbody>
        ${d.sessions.map(s => `<tr><td class="tab">${fmt.dt(s.started_at)}</td><td class="tab">${s.ended_at ? fmt.dt(s.ended_at) : '<span class="lv-WARNING">running</span>'}</td><td>${esc(s.end_reason || "")}</td></tr>`).join("")}
        </tbody></table>
        <div class="kv" style="margin-top:16px">${Object.entries(dbi.counts).map(([k, v]) => `<div><span>${esc(k.replace(/_/g, " "))}</span><b>${fmt.int(v)}</b></div>`).join("")}</div>
        <p class="muted small" style="margin:12px 0 0">Raw snapshots are kept 30 days, hourly roll-ups a year, daily ones for good. Server sampler last ran ${fmt.ago(d.sampler_last)}.</p>
      </section>
    </div></div>`;
  if (d.discovery.length) {
    const t = d.discovery.map(x => x.h + 1800), n = d.discovery.map(x => x.n);
    const blue = css("--s-total");
    chart($("#c-disc", root), {
      height: 220, bucket: 3600, data: [t, n], xRange: [Math.floor(Date.now() / 1000) - 48 * 3600, Math.floor(Date.now() / 1000) + 1800],
      series: [{ label: "Games found", color: blue, width: 0, fill: hexA(blue, 0.85), paths: uPlot.paths.bars({ size: [0.7, 22], radius: 0.2 }) }],
      tip: (u, i) => tipRow(blue, "New games", fmt.int(n[i])),
    });
  } else $("#c-disc", root).innerHTML = '<div class="chart-empty" style="height:200px">No discoveries in 48 hours.</div>';
}

// ---------------------------------------------------------------- Alerts
async function viewAlerts(root) {
  setCrumbs(`<h1>Alerts</h1><span class="sub">Spikes, drops, enforcement, API changes</span>`);
  const d = await api("alerts?limit=200");
  root.innerHTML = `<div class="page"><section class="panel" style="max-width:920px"><div class="feed">${d.items.length ? d.items.map(feedItem).join("") : '<div class="empty"><b>No alerts yet</b>Alerts appear when a game jumps 10× or more, the platform total drops, Roblox rolls back votes, or a response changes shape.</div>'}</div></section></div>`;
}

// ---------------------------------------------------------------- router
const VIEWS = { overview: viewOverview, games: viewGames, game: viewGame, suspicious: viewSuspicious, research: viewResearch, health: viewHealth, alerts: viewAlerts };
function parseHash() {
  const [name, arg] = location.hash.replace(/^#\/?/, "").split("/");
  return VIEWS[name] ? { name, arg } : { name: "overview" };
}
let routing = 0;
async function route(soft = false) {
  const { name, arg } = parseHash();
  const my = ++routing;
  const view = $("#view");
  const keep = soft ? view.scrollTop : 0;
  $$("#nav a").forEach(a => a.classList.toggle("active", a.dataset.view === (name === "game" ? "games" : name)));
  $("#range").style.display = name === "overview" || name === "game" ? "" : "none";
  // Render into a detached holder, then swap, so a refresh never flashes empty.
  const oldCharts = S.charts;
  S.charts = [];
  const holder = document.createElement("div");
  let ctl = null;
  try {
    ctl = await VIEWS[name](holder, arg);
  } catch (e) {
    holder.innerHTML = `<div class="page empty"><b>Couldn't load this view</b>${esc(e.message)}</div>`;
  }
  if (my !== routing) {
    for (const c of S.charts) { c.ro.disconnect(); c.u.destroy(); }
    S.charts = oldCharts;
    if (ctl && ctl.cleanup) ctl.cleanup();
    return;
  }
  if (S.current && S.current.cleanup) S.current.cleanup();
  for (const c of oldCharts) { c.ro.disconnect(); c.u.destroy(); }
  hideTip();
  if (soft && holder.firstElementChild) holder.firstElementChild.classList.remove("page");
  view.replaceChildren(...holder.childNodes);
  view.scrollTop = keep;
  S.current = { name, arg, ...(ctl || {}) };
  if (ctl && ctl.mounted) ctl.mounted();
}

// ---------------------------------------------------------------- live updates
let refreshTimer = 0;
function scheduleRefresh() {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(async () => {
    await refreshSidebar();
    if (document.querySelector(".tooltip.show")) return; // don't yank the chart from under the cursor
    if (S.current && S.current.refresh) S.current.refresh(); else route(true);
  }, 600);
}
function connectEvents() {
  let first = true;
  const es = new EventSource("/api/events");
  es.addEventListener("update", () => { if (first) { first = false; return; } scheduleRefresh(); });
}

// ---------------------------------------------------------------- controls
async function runJob(action, label) {
  const r = await control(action);
  toast(esc(r.message || label + " started."));
  if (!r.job) return;
  for (let n = 0; n < 900; n++) {
    await sleep(1500);
    const j = (await api("jobs")).jobs[action];
    if (!j || j.state === "running") continue;
    const out = (j.output || "").trim().split("\n").filter(Boolean);
    if (j.state === "done") {
      const t = toast(`<b>${label} finished.</b><br><span class="muted">${esc(out.slice(-2).join(" "))}</span>` +
        (action === "export" ? `<div style="margin-top:8px"><button class="btn" data-open>Open the exports folder</button></div>` : ""), 9000);
      const b = t.querySelector("[data-open]");
      if (b) b.onclick = () => control("open_exports");
      scheduleRefresh();
    } else toast(`<b>${label} failed.</b><br><span class="mono">${esc(out.slice(-3).join("\n"))}</span>`, 12000);
    return;
  }
}
function applyTheme(t, save = true) {
  document.documentElement.dataset.theme = t;
  if (save) localStorage.setItem("ccu-theme", t);
  $("#theme-label").textContent = t === "dark" ? "Light theme" : "Dark theme";
  hatchCache = null;
}
function init() {
  applyTheme(document.documentElement.dataset.theme || "dark", false);
  $("#theme-toggle").onclick = () => { applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"); route(true); };
  $$("#range button").forEach(b => b.classList.toggle("on", b.dataset.r === S.range));
  $("#range").onclick = ev => {
    const b = ev.target.closest("[data-r]");
    if (!b) return;
    S.range = b.dataset.r;
    localStorage.setItem("ccu-range", S.range);
    $$("#range button").forEach(x => x.classList.toggle("on", x === b));
    route(true);
  };
  $("#tracker-btn").onclick = async ev => {
    const act = ev.currentTarget.dataset.act;
    if (!act) return;
    ev.currentTarget.disabled = true;
    const r = await control(act);
    toast(esc(r.message || ""));
    for (let i = 0; i < 20; i++) { await sleep(1500); const o = await refreshSidebar(); if (o && o.tracker.running === (act === "start") && !o.tracker.stop_pending) break; }
  };
  $("#btn-recal").onclick = () => runJob("recalibrate", "Recalibration");
  $("#btn-export").onclick = () => runJob("export", "Export");
  addEventListener("hashchange", () => route(false));
  addEventListener("keydown", ev => {
    if (ev.key === "/" && document.activeElement.tagName !== "INPUT") { const q = $("#gq"); if (q) { ev.preventDefault(); q.focus(); } }
  });
  refreshSidebar().then(o => { if (o && !localStorage.getItem("ccu-theme") && o.theme && o.theme !== document.documentElement.dataset.theme) { applyTheme(o.theme, false); route(true); } });
  api("research").then(d => d.signals.forEach(s => (S.signalTitles[s.name] = s.title))).catch(() => {});
  route(false);
  connectEvents();
  setInterval(refreshSidebar, 30000);
}
init();
