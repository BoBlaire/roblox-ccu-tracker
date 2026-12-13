"""Daily player history for the months before we started tracking, from RoWatcher.

RoWatcher (rowatcher.com, Bleu Software LLC) publishes each game's daily average,
lowest and highest player count through a documented public API: "up to 730 days
a request. No key. Free to reuse under CC BY 4.0 with attribution", 500 requests a
day per IP (rowatcher.com/developers). Its terms allow automated use "beyond the
documented API and its rate limits" to be refused, so we stay well inside them:
one request every few minutes, at most ``requests_per_day`` a day, a full stop
until midnight UTC on any 429, and each game fetched once (our own polls cover it
from then on). The data goes in its own table, ext_daily, never mixed with our own
measurements, and the dashboard credits RoWatcher wherever it is drawn.
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import io
import logging
import threading
import time
import urllib.error
import urllib.request

from . import db

log = logging.getLogger("history")

SOURCE = "rowatcher"
API_URL = "https://rowatcher.com/api/v1/games/{uid}/history.csv?days={days}"
CREDIT_URL = "https://rowatcher.com/games/{uid}"
HEADER = ["date", "playing_avg", "playing_min", "playing_max"]
SIZE = "MAX(COALESCE(g.cur_playing, 0), COALESCE(g.peak_24h, 0))"

# How much RoWatcher's days count next to our own (1.0). Secondary by design: even
# when it matches our polls it counts 0.7, and less the more the two disagree.
SECONDARY = 0.7
UNVERIFIED_TRUST = 0.65   # fewer than MIN_OVERLAP shared days: not checked yet
MIN_OVERLAP = 3
OWN_MIN_SAMPLES = 20      # an own day counts once it has this many polls in it
GOOD_ERROR, BAD_ERROR = 0.10, 0.50   # median gap at which trust is full / lowest
LOWEST_TRUST = 0.2


# Outside daily history, by source: its table and how the dashboard credits it.
# Rolimons is used with permission (see rolimons.py) and never republished.
SOURCES = {
    "rowatcher": {"table": "ext_daily", "title": "RoWatcher", "site": "rowatcher.com",
                  "url": "https://rowatcher.com/games/{uid}", "license": "CC BY 4.0"},
    "rolimons": {"table": "roli_daily", "title": "Rolimons", "site": "rolimons.com",
                 "url": "https://www.rolimons.com/game/{place}", "license": "used with permission"},
}


def agreement(conn, uid: int, source: str = SOURCE) -> dict:
    """Compare an outside source's daily averages with our own on the days both cover
    well. trust is 1 when they're within 10% (median), falling to 0.2 at 50% apart;
    the weight that source's days get is SECONDARY x trust."""
    table = SOURCES[source]["table"]
    errs = [abs(o - e) / max(o, e, 1.0) for o, e in conn.execute(
        f"SELECT d.avg_playing, x.avg_playing FROM ccu_daily d JOIN {table} x "
        f"ON x.universe_id = d.universe_id AND x.day_ts = d.day_ts WHERE d.universe_id = ? AND d.n >= ?",
        (uid, OWN_MIN_SAMPLES))]
    if len(errs) < MIN_OVERLAP:
        trust, med = UNVERIFIED_TRUST, (sorted(errs)[len(errs) // 2] if errs else None)
    else:
        med = sorted(errs)[len(errs) // 2]
        frac = (med - GOOD_ERROR) / (BAD_ERROR - GOOD_ERROR)
        trust = 1.0 - min(1.0, max(0.0, frac)) * (1.0 - LOWEST_TRUST)
    return {"overlap_days": len(errs), "median_error": med, "trust": round(trust, 3),
            "weight": round(SECONDARY * trust, 3), "checked": len(errs) >= MIN_OVERLAP}


def external_days(conn, uid: int) -> tuple[dict[int, tuple], dict[str, dict]]:
    """Outside history for one game as ({day_ts: (avg, min, max, source)}, {source:
    agreement}). Where two sources cover the same day, the one that agrees better
    with our polls wins (RoWatcher on a tie); the other only fills its gaps."""
    found = {}
    for name, s in SOURCES.items():
        rows = conn.execute(f"SELECT day_ts, avg_playing, min_playing, max_playing FROM {s['table']} "
                            f"WHERE universe_id = ?", (uid,)).fetchall()
        if rows:
            found[name] = (rows, agreement(conn, uid, name))
    order = sorted(found, key=lambda n: -found[n][1]["weight"])   # best first, stable on ties
    days: dict[int, tuple] = {}
    for name in reversed(order):
        for r in found[name][0]:
            days[r[0]] = (r[1], r[2], r[3], name)
    return days, {n: found[n][1] for n in found}


def utc_day(ts: float) -> int:
    return int(ts) // 86400 * 86400


def parse_csv(text: str, today: int) -> list[tuple[int, float, int, int]] | None:
    """Rows as (day_ts, avg, min, max). None if the header isn't the one we know.
    Today's row is skipped: the day isn't over, so its numbers are partial."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip().lower() for c in rows[0]] != HEADER:
        return None
    out = []
    for r in rows[1:]:
        try:
            day = calendar.timegm(dt.date.fromisoformat(r[0].strip()).timetuple())
            avg, lo, hi = float(r[1]), int(float(r[2])), int(float(r[3]))
        except (ValueError, IndexError):
            continue
        if day >= today or lo < 0 or hi < lo:
            continue
        out.append((day, avg, lo, hi))
    return out


class HistoryImporter:
    def __init__(self, cfg, conn, stop: threading.Event, opener=None, clock=time.time):
        h = cfg.section("history")
        self.enabled = bool(h["enabled"])
        self.max_games = int(h["max_games"])
        self.days = int(h["days"])
        self.per_day = max(1, int(h["requests_per_day"]))
        # Re-fetching every few weeks gives days both sources cover, so they can be compared.
        self.refresh_days = int(h["refresh_days"])
        self.user_agent = cfg.get("general", "user_agent")
        self.conn, self.stop, self.clock = conn, stop, clock
        self._open = opener or urllib.request.urlopen
        self.gap = 86400 / self.per_day

    # -- bookkeeping ---------------------------------------------------------
    def _budget(self) -> dict:
        today = utc_day(self.clock())
        b = db.get_meta(self.conn, "history.budget") or {}
        if b.get("day") != today:
            b = {"day": today, "count": 0, "blocked": False}
        return b

    def _spend(self, blocked: bool = False) -> None:
        b = self._budget()
        b["count"] += 1
        b["blocked"] = b["blocked"] or blocked
        with db.tx(self.conn):
            db.set_meta(self.conn, "history.budget", b)

    def can_request(self) -> bool:
        b = self._budget()
        return not b["blocked"] and b["count"] < self.per_day

    def _record(self, uid: int, status: str, rows: list | None = None) -> None:
        with db.tx(self.conn):
            if rows:
                self.conn.executemany(
                    "INSERT OR REPLACE INTO ext_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, source) "
                    "VALUES (?,?,?,?,?,?)", [(uid, d, a, lo, hi, SOURCE) for d, a, lo, hi in rows])
            n, first, last = self.conn.execute("SELECT COUNT(*), MIN(day_ts), MAX(day_ts) FROM ext_daily "
                                               "WHERE universe_id = ?", (uid,)).fetchone()
            if n and status in ("error", "not_found"):
                status = "ok"   # a failed refresh keeps what an earlier fetch stored
            self.conn.execute(
                "INSERT OR REPLACE INTO ext_imports(universe_id, source, fetched_at, status, rows, first_day, last_day) "
                "VALUES (?,?,?,?,?,?,?)", (uid, SOURCE, int(self.clock()), status, n, first, last))

    def next_game(self) -> int | None:
        """New games first: labelled ones (the weight fit uses them), then the biggest.
        A failed fetch is tried again after a day. Once every game has been fetched,
        each is fetched again every refresh_days, oldest first."""
        new = self._next_new()
        if new is not None or self.refresh_days <= 0:
            return new
        r = self.conn.execute(
            f"SELECT e.universe_id FROM ext_imports e JOIN games g ON g.universe_id = e.universe_id "
            f"WHERE e.status IN ('ok', 'empty') AND e.fetched_at < ? "
            f"AND (e.universe_id IN (SELECT universe_id FROM research_evidence WHERE universe_id IS NOT NULL) "
            f"  OR e.universe_id IN (SELECT g.universe_id FROM games g ORDER BY {SIZE} DESC LIMIT ?)) "
            f"ORDER BY e.fetched_at LIMIT 1",
            (int(self.clock()) - self.refresh_days * 86400, self.max_games)).fetchone()
        return r[0] if r else None

    def _next_new(self) -> int | None:
        r = self.conn.execute(
            f"SELECT g.universe_id FROM games g LEFT JOIN ext_imports e ON e.universe_id = g.universe_id "
            f"WHERE (e.universe_id IS NULL OR (e.status = 'error' AND e.fetched_at < ?)) "
            f"AND (g.universe_id IN (SELECT universe_id FROM research_evidence WHERE universe_id IS NOT NULL) "
            f"  OR g.universe_id IN (SELECT g.universe_id FROM games g ORDER BY {SIZE} DESC LIMIT ?)) "
            f"ORDER BY g.universe_id IN (SELECT universe_id FROM research_evidence WHERE universe_id IS NOT NULL) DESC, "
            f"{SIZE} DESC LIMIT 1", (int(self.clock()) - 86400, self.max_games)).fetchone()
        return r[0] if r else None

    def progress(self) -> dict:
        done = self.conn.execute("SELECT COUNT(*), SUM(status = 'ok'), SUM(rows) FROM ext_imports").fetchone()
        return {"fetched": done[0] or 0, "with_history": done[1] or 0, "days": done[2] or 0}

    # -- one request -----------------------------------------------------------
    def fetch_one(self, uid: int) -> str:
        known = self.conn.execute("SELECT 1 FROM ext_imports WHERE universe_id = ? AND status IN ('ok', 'empty')",
                                  (uid,)).fetchone()
        # A refresh only needs the weeks since the last fetch.
        url = API_URL.format(uid=uid, days=min(self.days, self.refresh_days + 16) if known else self.days)
        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent, "Accept": "text/csv"})
        try:
            with self._open(req, timeout=30) as resp:
                body = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # "Over the daily limit the API answers 429 until midnight UTC."
                self._spend(blocked=True)
                log.warning("RoWatcher said 429 (daily limit); pausing history import until midnight UTC")
                return "rate_limited"
            self._spend()
            status = "not_found" if e.code == 404 else "error"
            self._record(uid, status)
            return status
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            self._spend()
            log.debug("history fetch for %s failed: %s", uid, e)
            self._record(uid, "error")
            return "error"
        self._spend()
        rows = parse_csv(body, utc_day(self.clock()))
        if rows is None:
            log.warning("RoWatcher history for %s came in an unknown format; skipped", uid)
            self._record(uid, "bad_format")
            return "bad_format"
        self._record(uid, "ok" if rows else "empty", rows)
        return "ok" if rows else "empty"

    # -- loop --------------------------------------------------------------------
    def run(self) -> None:
        if not self.enabled:
            log.info("history import is off ([history] enabled = false)")
            return
        if self.stop.wait(60):  # let the poller start first
            return
        done = 0
        while not self.stop.is_set():
            if not self.can_request():
                wait = utc_day(self.clock()) + 86400 - self.clock() + 60
                if self.stop.wait(min(wait, 1800)):
                    break
                continue
            uid = self.next_game()
            if uid is None:
                if self.stop.wait(3600):
                    break
                continue
            status = self.fetch_one(uid)
            if status in ("ok", "empty"):
                done += 1
                if done % 25 == 0:
                    p = self.progress()
                    log.info("history: %d games fetched from RoWatcher (%d with history, %d days in all)",
                             p["fetched"], p["with_history"], p["days"])
            if self.stop.wait(self.gap):
                break
