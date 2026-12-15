"""Local GUI server (127.0.0.1 only): static dashboard files, JSON API, a
Server-Sent Events stream that tells the page when new data has landed, and
the start/stop/recalibrate/export controls.

Long time ranges read the hourly/daily roll-ups, and the games list is paged
server-side, so the GUI stays fast with 10k+ games and months of data.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__, db
from . import history as history_mod
from .research import published_range, sanity_check
from .runtime import running_pid
from .scoring import calibrate
from .scoring.signals import load_signals

log = logging.getLogger("gui")

WEB = Path(__file__).resolve().parent / "web"
RANGES = {"1h": 3600, "6h": 6 * 3600, "24h": 86400, "7d": 7 * 86400, "30d": 30 * 86400,
          "1y": 365 * 86400, "all": None}
SORTS = {
    "playing": "COALESCE(g.cur_playing, -1)",
    "change1h": "CASE WHEN g.playing_1h > 0 THEN (g.cur_playing - g.playing_1h) * 1.0 / g.playing_1h END",
    "change24h": "CASE WHEN g.playing_24h > 0 THEN (g.cur_playing - g.playing_24h) * 1.0 / g.playing_24h END",
    "bot": "s.bot_score",
    "afk": "s.afk_score",
    "name": "g.name COLLATE NOCASE",
    "first_seen": "g.first_seen",
    "visits": "g.visits",
    "peak": "g.peak_24h",
}

# Research notes name signals in their own words; map them to the plugin that uses them.
EVIDENCE_SIGNAL_PLUGIN = {
    "diurnal_flatness": "diurnal_flatness", "diurnal_amplitude_baseline": "diurnal_flatness",
    "long_session_zombie_hours": "diurnal_flatness",
    "visits_per_ccu_hour": "visits_rate", "playtime_cap_context": "visits_rate",
    "engagement_ratio": "engagement_ratio", "favorites_votes_ratio": "engagement_ratio",
    "synchronized_exit_cliff": "step_jumps", "chart_shape_accusation": "step_jumps",
    "server_patterns": "server_pattern",
    "spike_small_or_dormant_game": "spike_small_new", "spike_without_trigger": "spike_small_new",
    "short_spike_with_like_burst": "spike_small_new",
    "votes_delta_without_traffic": "vote_gap", "enforcement_drop": "vote_gap",
    "afk_genre_baseline": "afk_design", "afk_human_false_positive": "afk_design", "genre_baseline": "afk_design",
}

_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()


class App:
    def __init__(self, cfg, managed: bool = False):
        self.cfg = cfg
        self.managed = managed  # run by 'ccu serve' under a panel: start/stop live there
        self.interval = int(cfg.get("poller", "interval_minutes")) * 60
        self.signals = load_signals()
        self._local = threading.local()

    def conn(self):
        c = getattr(self._local, "conn", None)
        if c is None:
            c = db.connect(self.cfg.db_path)
            c.execute("PRAGMA query_only = 1")
            self._local.conn = c
        return c

    # -- helpers ---------------------------------------------------------------
    def tracker_state(self) -> dict:
        c = self.conn()
        pid = running_pid(self.cfg)
        hb = db.get_meta(c, "tracker.heartbeat", {}) or {}
        alive = bool(pid) and hb.get("ts", 0) > time.time() - 60
        sess = c.execute("SELECT * FROM run_sessions ORDER BY id DESC LIMIT 1").fetchone()
        return {"running": bool(pid), "healthy": alive, "pid": pid, "heartbeat": hb.get("ts"),
                "session_started": sess["started_at"] if sess and pid else None,
                "last_stop": sess["ended_at"] if sess and not pid else None,
                "last_stop_reason": sess["end_reason"] if sess and not pid else None,
                "stop_pending": self.cfg.stop_file.exists(), "managed": self.managed}

    def offline_spans(self, start: int, end: int) -> list[list[int]]:
        """Times inside [start, end] when the tracker wasn't running."""
        c = self.conn()
        first = c.execute("SELECT MIN(started_at) FROM run_sessions").fetchone()[0]
        if first is None:
            return []
        start = max(start, first)
        spans, cursor = [], start
        for s in c.execute("SELECT started_at, COALESCE(ended_at, ?) e FROM run_sessions "
                           "WHERE COALESCE(ended_at, ?) >= ? AND started_at <= ? ORDER BY started_at",
                           (int(time.time()), int(time.time()), start, end)):
            if s[0] > cursor + self.interval:
                spans.append([cursor, s[0]])
            cursor = max(cursor, s[1])
        if not running_pid(self.cfg) and end > cursor + self.interval:
            spans.append([cursor, end])
        return spans

    @staticmethod
    def _range(q) -> tuple[str, int | None]:
        r = q.get("range", ["24h"])[0]
        return (r, RANGES[r]) if r in RANGES else ("24h", RANGES["24h"])

    # -- endpoints ----------------------------------------------------------------
    def overview(self, q) -> dict:
        c = self.conn()
        est = c.execute("SELECT * FROM platform_estimates ORDER BY slot_ts DESC LIMIT 1").fetchone()
        out = {"tracker": self.tracker_state(), "version": __version__, "interval": self.interval, "estimate": None,
               "theme": self.cfg.get("gui", "theme")}
        if est:
            e = dict(est)
            e["details"] = json.loads(e["details"] or "{}")

            def ago(sec):
                r = c.execute("SELECT est_total, counted, bot_mid FROM platform_estimates WHERE slot_ts <= ? "
                              "ORDER BY slot_ts DESC LIMIT 1", (est["slot_ts"] - sec,)).fetchone()
                return dict(r) if r and est["slot_ts"] - sec - self.interval * 2 < (
                    c.execute("SELECT slot_ts FROM platform_estimates WHERE slot_ts <= ? ORDER BY slot_ts DESC LIMIT 1",
                              (est["slot_ts"] - sec,)).fetchone()[0]) else None
            e["h1"] = ago(3600)
            e["d1"] = ago(86400)
            tot = e["est_total"] or 1
            e["sanity"] = sanity_check(c, e["bot_mid"] / tot, e["bot_low"] / tot, e["bot_high"] / tot)
            out["estimate"] = e
        g = c.execute("SELECT COUNT(*) n, SUM(active) a, SUM(cur_playing > 0) p FROM games").fetchone()
        out["games"] = {"tracked": g["n"], "active": g["a"] or 0, "with_players": g["p"] or 0,
                        "new_24h": c.execute("SELECT COUNT(*) FROM games WHERE first_seen > ?",
                                             (time.time() - 86400,)).fetchone()[0]}
        cyc = c.execute("SELECT * FROM poll_cycles ORDER BY slot_ts DESC LIMIT 1").fetchone()
        out["last_cycle"] = dict(cyc) if cyc else None
        out["alerts"] = [dict(a) for a in c.execute("SELECT * FROM alerts ORDER BY ts DESC LIMIT 12")]
        sc = c.execute("SELECT COUNT(*) FROM game_scores WHERE bot_score >= 0.5").fetchone()[0]
        out["suspicious_count"] = sc
        out["scoring_last_run"] = db.get_meta(c, "scoring.last_run")
        return out

    def platform(self, q) -> dict:
        c = self.conn()
        rname, span = self._range(q)
        end = int(time.time())
        first = c.execute("SELECT MIN(slot_ts) FROM platform_estimates").fetchone()[0] or end
        # A range longer than our data starts where the data does, so it keeps its detail.
        start = max(end - span, first) if span else first
        width = end - start
        bucket = self.interval if width <= 8 * 86400 else 3600 if width <= 62 * 86400 else 86400
        cols = "counted, est_total, est_low, est_high, bot_low, bot_mid, bot_high, afk_mid, coverage, games_polled"
        if bucket == self.interval:
            rows = c.execute(f"SELECT slot_ts t, {cols} FROM platform_estimates WHERE slot_ts >= ? ORDER BY slot_ts",
                             (start,)).fetchall()
        else:
            avg = ", ".join(f"AVG({x}) {x}" for x in cols.split(", "))
            rows = c.execute(f"SELECT (slot_ts / ?) * ? t, {avg} FROM platform_estimates WHERE slot_ts >= ? "
                             f"GROUP BY slot_ts / ? ORDER BY t", (bucket, bucket, start, bucket)).fetchall()
        series = {k: [] for k in ["t"] + cols.split(", ")}
        prev_t = None
        for r in rows:
            if prev_t is not None and r["t"] - prev_t > bucket * 2.5:
                # Break the line across a gap (tracker offline or failed polls).
                for k in series:
                    series[k].append(prev_t + bucket if k == "t" else None)
            for k in series:
                v = r[k]
                if isinstance(v, float) and k != "coverage":
                    v = int(v)
                series[k].append(v)
            prev_t = r["t"]
        return {"range": rname, "bucket": bucket, "start": start, "end": end, "series": series,
                "offline": self.offline_spans(start, end)}

    def games(self, q) -> dict:
        c = self.conn()
        offset = max(0, int(q.get("offset", ["0"])[0]))
        limit = min(500, max(1, int(q.get("limit", ["100"])[0])))
        sort = q.get("sort", ["playing"])[0]
        sort_sql = SORTS.get(sort, SORTS["playing"])
        direction = "ASC" if q.get("dir", ["desc"])[0] == "asc" else "DESC"
        text = q.get("q", [""])[0].strip()
        flt = q.get("filter", ["all"])[0]
        where = ["g.active = 1"]
        params: list = []
        if text:
            if text.isdigit():
                where.append("(g.universe_id = ? OR g.root_place_id = ? OR g.name LIKE ?)")
                params += [int(text), int(text), f"%{text}%"]
            else:
                where.append("(g.name LIKE ? OR g.creator_name LIKE ?)")
                params += [f"%{text}%", f"%{text}%"]
        if flt == "playing":
            where.append("g.cur_playing > 0")
        elif flt == "suspicious":
            where.append("s.bot_score >= 0.5")
        elif flt == "afk":
            where.append("s.afk_score >= 0.5")
        elif flt == "evidence":
            where.append("g.universe_id IN (SELECT universe_id FROM research_evidence WHERE universe_id IS NOT NULL)")
        elif flt == "new":
            where.append("g.first_seen > ?")
            params.append(int(time.time()) - 86400)
        w = " AND ".join(where)
        # descriptions are long, so they come only when asked for: ?with=description
        extra = ", g.description" if "description" in q.get("with", [""])[0].split(",") else ""
        total = c.execute(f"SELECT COUNT(*) FROM games g LEFT JOIN game_scores s USING(universe_id) WHERE {w}",
                          params).fetchone()[0]
        rows = c.execute(
            f"SELECT g.universe_id, g.root_place_id, g.name, g.icon_url, g.creator_name, g.genre_l1, g.genre_l2, "
            f"g.cur_playing, "
            f"g.playing_1h, g.playing_24h, g.peak_24h, g.visits, g.first_seen, g.created, g.max_players, "
            f"s.bot_score, s.afk_score, s.bot_ccu_low, s.bot_ccu_high, s.evidence_label, s.confidence{extra} "
            f"FROM games g LEFT JOIN game_scores s USING(universe_id) WHERE {w} "
            f"ORDER BY {sort_sql} IS NULL, {sort_sql} {direction}, g.universe_id LIMIT ? OFFSET ?",
            params + [limit, offset]).fetchall()
        items = [dict(r) for r in rows]
        self._attach_sparklines(items)
        return {"total": total, "offset": offset, "items": items}

    def _attach_sparklines(self, items: list[dict]) -> None:
        if not items:
            return
        c = self.conn()
        since = int(time.time()) - 86400
        slots = [r[0] for r in c.execute("SELECT slot_ts FROM poll_cycles WHERE slot_ts >= ? AND status IN "
                                         "('complete','partial') ORDER BY slot_ts", (since,))]
        if not slots:
            for it in items:
                it["spark"] = []
            return
        idx = {s: i for i, s in enumerate(slots)}
        ids = [it["universe_id"] for it in items]
        data = {u: [None] * len(slots) for u in ids}
        q = ",".join("?" * len(ids))
        for u, s, p in c.execute(f"SELECT universe_id, slot_ts, playing FROM ccu_snapshots WHERE slot_ts >= ? "
                                 f"AND universe_id IN ({q})", [since] + ids):
            if s in idx:
                data[u][idx[s]] = p
        for it in items:
            vals = data[it["universe_id"]]
            # Missing = unchanged (0 -> 0 isn't stored; quiet games skip slots): carry up to 3.
            last, gap = None, 0
            for i, v in enumerate(vals):
                if v is None:
                    gap += 1
                    vals[i] = last if last is not None and gap <= 3 else 0
                else:
                    last, gap = v, 0
            it["spark"] = vals

    def game(self, uid: int, q) -> dict:
        c = self.conn()
        g = c.execute("SELECT * FROM games WHERE universe_id = ? OR root_place_id = ?", (uid, uid)).fetchone()
        if not g:
            return {"error": "not tracked"}
        uid = g["universe_id"]
        rname, span = self._range(q)
        end = int(time.time())
        ext_days, ext_agree = history_mod.external_days(c, uid)
        ext_first = min(ext_days) if ext_days else None
        first = min(g["first_seen"] or end, ext_first or end)
        start = max(end - span, first) if span else first
        width = end - start
        history = None
        if width <= 8 * 86400:
            slots = [r[0] for r in c.execute("SELECT slot_ts FROM poll_cycles WHERE slot_ts >= ? AND status IN "
                                             "('complete','partial') ORDER BY slot_ts", (start,))]
            rows = {r[0]: r for r in c.execute("SELECT slot_ts, playing, visits, favorites, up_votes, down_votes "
                                               "FROM ccu_snapshots WHERE universe_id = ? AND slot_ts >= ?", (uid, start))}
            t, p, lo, hi = [], [], [], []
            prev, gap = None, 0
            for s in slots:
                if prev is not None and s - prev > self.interval * 2.5:
                    t.append(prev + self.interval); p.append(None); lo.append(None); hi.append(None)
                if s in rows:
                    v, gap = rows[s][1], 0
                else:
                    gap += 1
                    v = (p[-1] if p and p[-1] is not None and gap <= 3 else 0)
                t.append(s); p.append(v); lo.append(v); hi.append(v)
                prev = s
            bucket = self.interval
        else:
            table, col = ("ccu_hourly", "hour_ts") if width <= 62 * 86400 else ("ccu_daily", "day_ts")
            bucket = 3600 if table == "ccu_hourly" else 86400
            t, p, lo, hi = [], [], [], []
            prev = None
            for r in c.execute(f"SELECT {col}, avg_playing, min_playing, max_playing FROM {table} "
                               f"WHERE universe_id = ? AND {col} >= ? ORDER BY {col}", (uid, start)):
                if prev is not None and r[0] - prev > bucket * 2.5:
                    t.append(prev + bucket); p.append(None); lo.append(None); hi.append(None)
                t.append(r[0]); p.append(round(r[1])); lo.append(r[2]); hi.append(r[3])
                prev = r[0]
            # Days before our own data: outside daily history (each source credited in the chart).
            own_first = t[0] if t else end
            lo_day = start // 86400 * 86400
            ext = [(d, *ext_days[d]) for d in sorted(ext_days) if d >= lo_day and d + 86400 <= own_first]
            if ext:
                et, ep, elo, ehi, eprev = [], [], [], [], None
                for r in ext:
                    if eprev is not None and r[0] - eprev > 86400 * 2.5:
                        et.append(eprev + 86400); ep.append(None); elo.append(None); ehi.append(None)
                    et.append(r[0]); ep.append(round(r[1])); elo.append(r[2]); ehi.append(r[3])
                    eprev = r[0]
                if t and own_first - eprev > 86400 * 2.5:
                    et.append(eprev + 86400); ep.append(None); elo.append(None); ehi.append(None)
                t, p, lo, hi = et + t, ep + p, elo + lo, ehi + hi
                used = sorted({r[4] for r in ext}, key=list(history_mod.SOURCES).index)
                history = {"until": own_first if len(t) > len(et) else None, "sources": [
                    {"name": name, "title": history_mod.SOURCES[name]["title"], "site": history_mod.SOURCES[name]["site"],
                     "url": history_mod.SOURCES[name]["url"].format(uid=uid, place=g["root_place_id"] or ""),
                     "license": history_mod.SOURCES[name]["license"], "days": sum(1 for r in ext if r[4] == name),
                     "agreement": ext_agree[name]} for name in used]}
        score = c.execute("SELECT * FROM game_scores WHERE universe_id = ?", (uid,)).fetchone()
        weights = calibrate.current_weights(c, self.signals)
        sigs = {r["signal"]: dict(r) for r in c.execute("SELECT * FROM signal_values WHERE universe_id = ?", (uid,))}
        signals = []
        for s in self.signals:
            v = sigs.get(s.name)
            signals.append({
                "name": s.name, "title": s.title, "label": s.label, "description": s.description,
                "evidence": s.evidence, "weight_bot": weights["bot"]["weights"].get(s.name),
                "weight_afk": weights["afk"]["weights"].get(s.name),
                "score": v["score"] if v else None, "confidence": v["confidence"] if v else None,
                "detail": v["detail"] if v else "Not enough data yet.",
                "values": json.loads(v["values_json"]) if v and v["values_json"] else {},
                "contribution_bot": (weights["bot"]["weights"].get(s.name, 0) * v["score"] * v["confidence"]) if v else None,
            })
        samples = [dict(r) for r in c.execute("SELECT * FROM server_samples WHERE universe_id = ? ORDER BY ts DESC "
                                              "LIMIT 24", (uid,))]
        evidence = [dict(r) for r in c.execute("SELECT * FROM research_evidence WHERE universe_id = ? "
                                               "ORDER BY source_date DESC", (uid,))]
        sources = [dict(r) for r in c.execute("SELECT * FROM discovery_sources WHERE universe_id = ? "
                                              "ORDER BY last_seen DESC LIMIT 30", (uid,))]
        al = [dict(r) for r in c.execute("SELECT * FROM alerts WHERE universe_id = ? ORDER BY ts DESC LIMIT 20", (uid,))]
        hist = [dict(r) for r in c.execute("SELECT computed_at, bot_score, afk_score FROM score_history "
                                           "WHERE universe_id = ? AND computed_at >= ? ORDER BY computed_at",
                                           (uid, start))]
        sd = dict(score) if score else None
        if sd:
            sd["reasons"] = json.loads(sd["reasons"] or "{}")
        return {"game": dict(g), "range": rname, "bucket": bucket, "history": history,
                "series": {"t": t, "playing": p, "min": lo, "max": hi},
                "offline": self.offline_spans(start, end), "score": sd, "signals": signals,
                "samples": samples, "evidence": evidence, "sources": sources, "alerts": al, "score_history": hist}

    def suspicious(self, q) -> dict:
        c = self.conn()
        kind = q.get("kind", ["bot"])[0]
        col = "afk_score" if kind == "afk" else "bot_score"
        limit = min(500, int(q.get("limit", ["100"])[0]))
        rows = c.execute(
            f"SELECT s.*, g.name, g.icon_url, g.cur_playing, g.playing_1h, g.genre_l1, g.created, g.root_place_id "
            f"FROM game_scores s JOIN games g USING(universe_id) WHERE s.{col} IS NOT NULL "
            f"ORDER BY s.{col} DESC, s.playing DESC LIMIT ?", (limit,)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["reasons"] = json.loads(d["reasons"] or "{}")
            items.append(d)
        self._attach_sparklines(items)
        return {"kind": kind, "items": items}

    def research(self, q) -> dict:
        c = self.conn()
        sc = self.cfg.section("scoring")
        labels = calibrate.game_labels(c, float(sc["evidence_half_life_days"]))
        lab_rows = []
        for uid, lab in labels.items():
            g = c.execute("SELECT name, icon_url, cur_playing FROM games WHERE universe_id = ?", (uid,)).fetchone()
            s = c.execute("SELECT bot_score, afk_score FROM game_scores WHERE universe_id = ?", (uid,)).fetchone()
            ev = [dict(r) for r in c.execute(
                "SELECT kind, claim, quote, source_url, source_title, source_date, source_tier, confidence, rebuttal "
                "FROM research_evidence WHERE universe_id = ? ORDER BY source_date DESC", (uid,))]
            lab_rows.append({"universe_id": uid, "name": (g["name"] if g else None) or lab["name"],
                             "icon_url": g["icon_url"] if g else None, "playing": g["cur_playing"] if g else None,
                             "label": lab["label"], "raw": lab["raw"],
                             "bot_score": s["bot_score"] if s else None, "afk_score": s["afk_score"] if s else None,
                             "evidence": ev})
        estimates = [dict(r) for r in c.execute("SELECT * FROM research_evidence WHERE kind = 'published_estimate' "
                                                "ORDER BY source_date DESC")]
        signals_ev = [dict(r) for r in c.execute("SELECT signal, claim, supports, method AS evidence_type, source_url, source_title, "
                                                 "source_date, source_tier, confidence FROM research_evidence "
                                                 "WHERE kind = 'detection_signal' ORDER BY signal")]
        for r in signals_ev:
            r["plugin"] = EVIDENCE_SIGNAL_PLUGIN.get(r["signal"])
        cal = [dict(r) for r in c.execute("SELECT * FROM calibration_runs ORDER BY ts DESC LIMIT 10")]
        for r in cal:
            r["weights"] = json.loads(r["weights"])
            m = json.loads(r["metrics"] or "{}")
            m.pop("labels", None)
            r["metrics"] = m
        est = c.execute("SELECT * FROM platform_estimates ORDER BY slot_ts DESC LIMIT 1").fetchone()
        sanity = None
        if est and est["est_total"]:
            tot = est["est_total"]
            sanity = sanity_check(c, est["bot_mid"] / tot, est["bot_low"] / tot, est["bot_high"] / tot)
        refs = [dict(r) for r in c.execute(
            "SELECT r.*, v.our_value, v.gap_pct, v.note FROM reference_points r LEFT JOIN validation_log v "
            "ON v.reference_id = r.id ORDER BY r.date")]
        prior = calibrate.prior_weights(self.signals)
        return {"labels": lab_rows, "estimates": estimates, "signals_evidence": signals_ev, "calibration": cal,
                "prior": prior, "current": calibrate.current_weights(c, self.signals),
                "sanity": sanity, "published": published_range(c), "references": refs,
                "import": db.get_meta(c, "research.last_import"),
                "signals": [{"name": s.name, "title": s.title, "label": s.label, "evidence": s.evidence}
                            for s in self.signals]}

    def health(self, q) -> dict:
        c = self.conn()
        hb = db.get_meta(c, "tracker.heartbeat", {}) or {}
        now = int(time.time())
        api = [dict(r) for r in c.execute(
            "SELECT endpoint, SUM(requests) requests, SUM(ok) ok, SUM(rate_limited) rate_limited, SUM(errors) errors, "
            "SUM(shape_errors) shape_errors, SUM(total_ms) total_ms FROM api_stats WHERE hour_ts >= ? "
            "GROUP BY endpoint ORDER BY endpoint", (now - 86400,))]
        api_hourly = [dict(r) for r in c.execute(
            "SELECT hour_ts, SUM(requests) requests, SUM(rate_limited + errors + shape_errors) problems "
            "FROM api_stats WHERE hour_ts >= ? GROUP BY hour_ts ORDER BY hour_ts", (now - 48 * 3600,))]
        discovery = [dict(r) for r in c.execute(
            "SELECT (first_seen / 3600) * 3600 h, COUNT(*) n FROM games WHERE first_seen >= ? GROUP BY h ORDER BY h",
            (now - 48 * 3600,))]
        cycles = [dict(r) for r in c.execute("SELECT * FROM poll_cycles ORDER BY slot_ts DESC LIMIT 24")]
        st = db.get_meta(c, "crawler.state", {}) or {}
        countries = db.get_meta(c, "crawler.countries") or []
        combos = max(1, len(countries) * len(self.cfg.get("crawler", "devices")))
        kw = c.execute("SELECT COUNT(*) n, SUM(last_searched IS NOT NULL) done, SUM(origin='names') names "
                       "FROM keywords").fetchone()
        recent_kw = [dict(r) for r in c.execute("SELECT keyword, last_searched, last_results, last_new FROM keywords "
                                                "WHERE last_searched IS NOT NULL ORDER BY last_searched DESC LIMIT 8")]
        src = [dict(r) for r in c.execute("SELECT source_type, COUNT(DISTINCT universe_id) games FROM discovery_sources "
                                          "GROUP BY source_type")]
        logs = [dict(r) for r in c.execute("SELECT * FROM logs ORDER BY ts DESC LIMIT 60")]
        sessions = [dict(r) for r in c.execute("SELECT * FROM run_sessions ORDER BY id DESC LIMIT 12")]
        size = db.db_size_bytes(self.cfg.db_path)
        counts = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("games", "ccu_snapshots", "ccu_hourly", "ccu_daily", "server_samples", "research_evidence")}
        return {"tracker": self.tracker_state(), "heartbeat": hb, "api": api, "api_hourly": api_hourly,
                "discovery": discovery, "cycles": cycles,
                "crawler": {"combo_index": st.get("combo_index", 0) % combos, "combos": combos,
                            "sweeps": st.get("sweeps", 0), "countries": len(countries),
                            "keywords": kw["n"], "keywords_done": kw["done"] or 0, "name_keywords": kw["names"] or 0,
                            "recent_keywords": recent_kw, "sources": src},
                "logs": logs, "sessions": sessions,
                "db": {"bytes": size, "warn_bytes": int(self.cfg.get("storage", "db_warn_mb")) * 1024 * 1024,
                       "counts": counts, "path": str(self.cfg.db_path), "disk": self._disk()},
                "sampler_last": db.get_meta(c, "sampler.last_round"),
                "rollup": {"hourly": db.get_meta(c, "rollup.hourly_done"), "daily": db.get_meta(c, "rollup.daily_done")}}

    def _disk(self) -> dict | None:
        try:
            total, _used, free = shutil.disk_usage(self.cfg.db_path.parent)
        except OSError:
            return None
        return {"free": free, "total": total, "warn": int(float(self.cfg.get("storage", "disk_warn_gb")) * 1024 ** 3)}

    def alerts(self, q) -> dict:
        c = self.conn()
        limit = min(200, int(q.get("limit", ["60"])[0]))
        return {"items": [dict(r) for r in c.execute("SELECT a.*, g.name game_name FROM alerts a LEFT JOIN games g "
                                                     "USING(universe_id) ORDER BY a.ts DESC LIMIT ?", (limit,))]}

    def fingerprint(self) -> str:
        c = self.conn()
        parts = [
            c.execute("SELECT MAX(COALESCE(finished_at, started_at)) FROM poll_cycles").fetchone()[0],
            c.execute("SELECT MAX(id) FROM alerts").fetchone()[0],
            db.get_meta(c, "scoring.last_run"),
            bool(running_pid(self.cfg)),
            c.execute("SELECT MAX(ts) FROM calibration_runs").fetchone()[0],
        ]
        return json.dumps(parts)

    # -- controls --------------------------------------------------------------------
    def control(self, action: str) -> dict:
        root = self.cfg.root
        if self.managed and action in ("start", "stop"):
            return {"ok": False, "message": "This tracker runs in PufferPanel: start and stop it there."}
        if action == "start":
            if running_pid(self.cfg):
                return {"ok": True, "message": "Already running."}
            flags = subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
            p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "ccutracker", "start"], cwd=root,
                                 creationflags=flags)
            return {"ok": True, "message": f"Tracker starting in a new console window (PID {p.pid})."}
        if action == "stop":
            if not running_pid(self.cfg):
                return {"ok": True, "message": "The tracker isn't running."}
            self.cfg.stop_file.write_text(json.dumps({"ts": int(time.time()), "from": "gui"}))
            return {"ok": True, "message": "Stop requested; the tracker finishes its current write and exits."}
        if action in ("recalibrate", "export", "backup"):
            return self._job(action)
        if action == "open_exports":
            self.cfg.export_dir.mkdir(parents=True, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(self.cfg.export_dir)  # noqa: S606 - opens our own folder
            return {"ok": True}
        return {"ok": False, "message": f"unknown action {action}"}

    def _job(self, action: str) -> dict:
        with _jobs_lock:
            j = _jobs.get(action)
            if j and j["state"] == "running":
                return {"ok": True, "message": f"{action} is already running.", "job": j}
            j = {"action": action, "state": "running", "started": time.time(), "output": ""}
            _jobs[action] = j
        args = [sys.executable, "-X", "utf8", "-m", "ccutracker", action]
        if action == "export":
            args += ["--days", "7"]

        def run():
            try:
                r = subprocess.run(args, cwd=self.cfg.root, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=1800,
                                   creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
                j["output"] = (r.stdout + r.stderr)[-6000:]
                j["state"] = "done" if r.returncode == 0 else "failed"
            except Exception as e:  # noqa: BLE001 - reported to the page
                j["output"] = str(e)
                j["state"] = "failed"
            j["finished"] = time.time()
        threading.Thread(target=run, daemon=True).start()
        return {"ok": True, "message": f"{action} started.", "job": j}

    def jobs(self, q) -> dict:
        with _jobs_lock:
            return {"jobs": {k: dict(v) for k, v in _jobs.items()}}


def make_handler(app: App):
    routes = {"overview": app.overview, "platform": app.platform, "games": app.games, "suspicious": app.suspicious,
              "research": app.research, "health": app.health, "alerts": app.alerts, "jobs": app.jobs}

    # Host names the dashboard answers to; anything else is refused (DNS rebinding).
    allowed = {"localhost", "127.0.0.1", "::1", str(app.cfg.get("gui", "host")).lower()}
    allowed |= {str(h).lower() for h in (app.cfg.get("gui", "allowed_hosts") or [])}

    class Handler(BaseHTTPRequestHandler):
        server_version = "ccu-tracker"

        def _host_ok(self) -> bool:
            h = (self.headers.get("Host") or "").strip().lower()
            if h.startswith("["):
                h = h[1:h.find("]")] if "]" in h else h
            elif h.count(":") == 1:
                h = h.rsplit(":", 1)[0]
            return h in allowed

        def log_message(self, fmt, *args):
            log.debug("%s %s", self.address_string(), fmt % args)

        def _send(self, status, body: bytes, ctype: str, cache: bool = False):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, status=200):
            self._send(status, json.dumps(obj, default=str).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            if not self._host_ok():
                return self._json({"error": "unknown host name"}, 403)
            u = urlparse(self.path)
            q = parse_qs(u.query)
            parts = [p for p in u.path.split("/") if p]
            try:
                if parts[:1] == ["api"]:
                    if len(parts) == 2 and parts[1] == "events":
                        return self._events()
                    if len(parts) == 3 and parts[1] == "game":
                        return self._json(app.game(int(parts[2]), q))
                    if len(parts) == 2 and parts[1] in routes:
                        return self._json(routes[parts[1]](q))
                    return self._json({"error": "not found"}, 404)
                return self._static(u.path)
            except (BrokenPipeError, ConnectionResetError):
                return None
            except Exception as e:  # noqa: BLE001 - the page shows the error
                log.exception("request failed: %s", self.path)
                return self._json({"error": str(e)}, 500)

        def do_POST(self):
            if not self._host_ok():
                return self._json({"error": "unknown host name"}, 403)
            parts = [p for p in urlparse(self.path).path.split("/") if p]
            if len(parts) == 3 and parts[:2] == ["api", "control"]:
                # Same-origin only: the page itself sends this header.
                if self.headers.get("X-CCU") != "1":
                    return self._json({"error": "forbidden"}, 403)
                return self._json(app.control(parts[2]))
            return self._json({"error": "not found"}, 404)

        def _static(self, path: str):
            if path in ("", "/"):
                path = "/index.html"
            target = (WEB / path.lstrip("/")).resolve()
            if WEB not in target.parents or not target.is_file():
                return self._send(404, b"not found", "text/plain")
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript",):
                ctype += "; charset=utf-8"
            return self._send(200, target.read_bytes(), ctype, cache="vendor" in target.parts)

        def _events(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            last, ticks = None, 0
            try:
                while not getattr(self.server, "closing", False):
                    fp = app.fingerprint()
                    if fp != last:
                        self.wfile.write(f"event: update\ndata: {fp}\n\n".encode())
                        self.wfile.flush()
                        last = fp
                    elif ticks % 5 == 0:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                    ticks += 1
                    time.sleep(3)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass

    return Handler


def _edge_path() -> str | None:
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(p):
            return p
    return shutil.which("msedge")


def _port_free(host: str, port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def open_window(cfg, url: str) -> subprocess.Popen | None:
    mode = cfg.get("gui", "open_in")
    if mode == "none":
        return None
    edge = _edge_path() if mode == "edge-app" else None
    if edge:
        profile = cfg.data_dir / "edge-app-profile"
        return subprocess.Popen([edge, f"--app={url}", "--window-size=1560,980", f"--user-data-dir={profile}",
                                 "--no-first-run", "--no-default-browser-check"])
    webbrowser.open(url)
    return None


def serve(cfg, open_window_flag: bool = True, port: int | None = None, open_window: bool | None = None) -> int:
    if open_window is not None:
        open_window_flag = open_window
    host = cfg.get("gui", "host")
    port = port or int(cfg.get("gui", "port"))
    url = f"http://{host}:{port}/"
    if not _port_free(host, port):
        print(f"The dashboard is already being served at {url}; opening it.")
        if open_window_flag:
            globals()["open_window"](cfg, url)
        return 0
    app = App(cfg)
    httpd = ThreadingHTTPServer((host, port), make_handler(app))
    httpd.daemon_threads = True
    print(f"Dashboard at {url}  (Ctrl+C to close)", flush=True)
    proc = globals()["open_window"](cfg, url) if open_window_flag else None
    if proc is not None:
        def watch():
            proc.wait()
            print("Dashboard window closed; shutting down the GUI server.", flush=True)
            httpd.closing = True
            httpd.shutdown()
        threading.Thread(target=watch, daemon=True).start()
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.closing = True
        httpd.server_close()
    return 0


class BackgroundDashboard:
    """The dashboard on a thread, for 'ccu serve'. If the address isn't up yet (Tailscale
    still starting after a reboot), it retries every 15 s instead of failing."""

    def __init__(self, cfg, host: str | None = None, port: int | None = None):
        self.cfg = cfg
        self.host = host or cfg.get("gui", "host")
        self.port = port or int(cfg.get("gui", "port"))
        self.httpd: ThreadingHTTPServer | None = None
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="dashboard", daemon=True)

    def _run(self) -> None:
        app = App(self.cfg, managed=True)
        warned = False
        while not self._stop.is_set():
            try:
                self.httpd = ThreadingHTTPServer((self.host, self.port), make_handler(app))
                break
            except OSError as e:
                if not warned:
                    log.warning("dashboard can't use %s:%s yet (%s); retrying every 15 s", self.host, self.port, e)
                    warned = True
                if self._stop.wait(15):
                    return
        self.httpd.daemon_threads = True
        log.info("dashboard at http://%s:%s/", self.host, self.port)
        self.httpd.serve_forever(poll_interval=0.5)

    def stop(self) -> None:
        self._stop.set()
        if self.httpd is not None:
            self.httpd.closing = True
            self.httpd.shutdown()
            self.httpd.server_close()


def start_background(cfg, host: str | None = None, port: int | None = None) -> BackgroundDashboard:
    d = BackgroundDashboard(cfg, host, port)
    d.thread.start()
    return d
