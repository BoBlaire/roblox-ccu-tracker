"""Player history from Rolimons' game pages, used with Rolimons' permission.

Rolimons' terms forbid scraping, so the owner asked first. Rolimons replied by
email (2026-12-13) that this tracker may use some of their data and, as there is
no API for it, read the player-count history from their game pages, slowly. The
owner had asked for some games, once, about the last 6 months, for a personal
non-commercial tracker, with nothing republished. So this stays inside that: the labelled games plus the biggest
``max_games``, each page fetched once, one page every ``gap_seconds``, only the last
``days`` days kept, and nothing else from the page stored. A refusal (403/429)
stops the import for a day, and a page in a format we don't know stops it for the
run. The data goes in its own tables (roli_daily), counts as secondary like
RoWatcher's (history.agreement), and must never be published: data/ is not in git.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import urllib.error
import urllib.request

from . import db
from .history import SIZE, utc_day

log = logging.getLogger("rolimons")

PAGE_URL = "https://www.rolimons.com/game/{place}"
HISTORY_RE = re.compile(r'<script[^>]*\bid="game_history_json"[^>]*>(.*?)</script>', re.S)
MIN_POINTS_PER_DAY = 3      # older days are 6-hourly (4 points); fewer than 3 is too thin
ERRORS_BEFORE_PAUSE = 3
BAD_FORMATS_BEFORE_STOP = 3
LABELLED = "SELECT universe_id FROM research_evidence WHERE universe_id IS NOT NULL"


def parse_page(html: str) -> tuple[list[int], list[int | None]] | None:
    """(timestamps, players) from the page's game_history_json block, or None if the
    block is missing or not in the shape we know."""
    m = HISTORY_RE.search(html)
    if not m:
        return None
    try:
        d = json.loads(m.group(1))
        ts, players = d["timestamps"], d["players"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(ts, list) or not isinstance(players, list) or len(ts) != len(players):
        return None
    return ts, players


def daily_rows(ts: list, players: list, today: int, days: int) -> list[tuple[int, float, int, int, int]]:
    """Whole UTC days as (day_ts, avg, min, max, n), from `days` days ago up to
    yesterday. Today is skipped (not over yet), so is anything older than the window."""
    start = today - days * 86400
    by_day: dict[int, list[int]] = {}
    for t, p in zip(ts, players):
        if not isinstance(t, (int, float)) or not isinstance(p, (int, float)) or isinstance(p, bool) or p < 0:
            continue
        day = utc_day(t)
        if start <= day < today:
            by_day.setdefault(day, []).append(int(p))
    return [(day, sum(v) / len(v), min(v), max(v), len(v))
            for day, v in sorted(by_day.items()) if len(v) >= MIN_POINTS_PER_DAY]


class RolimonsImporter:
    def __init__(self, cfg, conn, stop: threading.Event, opener=None, clock=time.time):
        r = cfg.section("rolimons")
        self.enabled = bool(r["enabled"])
        self.max_games = int(r["max_games"])
        self.days = int(r["days"])
        self.gap = max(10.0, float(r["gap_seconds"]))
        self.user_agent = cfg.get("general", "user_agent")
        self.conn, self.stop, self.clock = conn, stop, clock
        self._open = opener or urllib.request.urlopen
        self.errors = self.bad_formats = 0

    # -- which games ---------------------------------------------------------
    def limit(self) -> int:
        """How many games the import covers in all: the labelled ones plus max_games.
        Fixed, so games drifting into the top list later don't stretch it."""
        n = self.conn.execute(f"SELECT COUNT(DISTINCT universe_id) FROM ({LABELLED})").fetchone()[0]
        return n + self.max_games

    def done(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM roli_imports WHERE status IN "
                                 "('ok', 'empty', 'not_found', 'bad_format')").fetchone()[0]

    def next_game(self) -> tuple[int, int | None] | None:
        """(universe_id, root_place_id): labelled games first, then the biggest. Each
        once; a failed fetch (or a game whose place id we don't know yet) is tried
        again after a day."""
        if self.done() >= self.limit():
            return None
        r = self.conn.execute(
            f"SELECT g.universe_id, g.root_place_id FROM games g "
            f"LEFT JOIN roli_imports r ON r.universe_id = g.universe_id "
            f"WHERE (r.universe_id IS NULL OR (r.status IN ('error', 'no_place') AND r.fetched_at < ?)) "
            f"AND (g.universe_id IN ({LABELLED}) "
            f"  OR g.universe_id IN (SELECT g.universe_id FROM games g ORDER BY {SIZE} DESC LIMIT ?)) "
            f"ORDER BY g.universe_id IN ({LABELLED}) DESC, {SIZE} DESC LIMIT 1",
            (int(self.clock()) - 86400, self.max_games)).fetchone()
        return (r[0], r[1]) if r else None

    def blocked(self) -> bool:
        return (db.get_meta(self.conn, "rolimons.blocked_until") or 0) > self.clock()

    def progress(self) -> dict:
        n, ok, rows = self.conn.execute("SELECT COUNT(*), SUM(status = 'ok'), SUM(rows) FROM roli_imports").fetchone()
        return {"fetched": n or 0, "with_history": ok or 0, "days": rows or 0, "limit": self.limit()}

    # -- one page --------------------------------------------------------------
    def _record(self, uid: int, status: str, rows: list | None = None) -> None:
        with db.tx(self.conn):
            if rows:
                self.conn.executemany(
                    "INSERT OR REPLACE INTO roli_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, n) "
                    "VALUES (?,?,?,?,?,?)", [(uid, *r) for r in rows])
            n, first, last = self.conn.execute("SELECT COUNT(*), MIN(day_ts), MAX(day_ts) FROM roli_daily "
                                               "WHERE universe_id = ?", (uid,)).fetchone()
            self.conn.execute(
                "INSERT OR REPLACE INTO roli_imports(universe_id, fetched_at, status, rows, first_day, last_day) "
                "VALUES (?,?,?,?,?,?)", (uid, int(self.clock()), status, n, first, last))

    def fetch_one(self, uid: int, place: int | None) -> str:
        if not place:
            self._record(uid, "no_place")
            return "no_place"
        req = urllib.request.Request(PAGE_URL.format(place=int(place)),
                                     headers={"User-Agent": self.user_agent, "Accept": "text/html"})
        try:
            with self._open(req, timeout=60) as resp:
                html = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                with db.tx(self.conn):
                    db.set_meta(self.conn, "rolimons.blocked_until", int(self.clock()) + 86400)
                log.warning("Rolimons answered %s; stopping the Rolimons import for a day", e.code)
                return "refused"
            status = "not_found" if e.code == 404 else "error"
            self._record(uid, status)
            return status
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            log.debug("Rolimons page for %s failed: %s", uid, e)
            self._record(uid, "error")
            return "error"
        parsed = parse_page(html)
        if parsed is None:
            log.warning("Rolimons page for %s (place %s) had no history in the format we know", uid, place)
            self._record(uid, "bad_format")
            return "bad_format"
        rows = daily_rows(*parsed, utc_day(self.clock()), self.days)
        self._record(uid, "ok" if rows else "empty", rows)
        return "ok" if rows else "empty"

    # -- loop --------------------------------------------------------------------
    def run(self) -> None:
        if not self.enabled:
            log.info("Rolimons import is off ([rolimons] enabled = false)")
            return
        if self.stop.wait(90):  # let the poller start first
            return
        finished_logged = False
        while not self.stop.is_set():
            if self.blocked():
                if self.stop.wait(1800):
                    break
                continue
            nxt = self.next_game()
            if nxt is None:
                if not finished_logged and self.done() >= self.limit():
                    p = self.progress()
                    log.info("Rolimons import finished: %d games, %d with history, %d days",
                             p["fetched"], p["with_history"], p["days"])
                    finished_logged = True
                if self.stop.wait(3600):
                    break
                continue
            status = self.fetch_one(*nxt)
            if status == "no_place":
                continue        # no request was made
            self.errors = self.errors + 1 if status == "error" else 0
            self.bad_formats = self.bad_formats + 1 if status == "bad_format" else 0
            if self.bad_formats >= BAD_FORMATS_BEFORE_STOP:
                log.warning("Rolimons pages came back in a format we don't know %d times in a row; "
                            "stopping the Rolimons import until the tracker restarts", self.bad_formats)
                return
            if status in ("ok", "empty"):
                p = self.progress()
                if p["fetched"] % 25 == 0:
                    log.info("Rolimons: %d of %d games fetched (%d with history, %d days in all)",
                             p["fetched"], p["limit"], p["with_history"], p["days"])
            wait = 3600 if self.errors >= ERRORS_BEFORE_PAUSE else self.gap
            if self.errors >= ERRORS_BEFORE_PAUSE:
                log.warning("Rolimons: %d failed fetches in a row; pausing an hour", self.errors)
                self.errors = 0
            if self.stop.wait(wait):
                break
