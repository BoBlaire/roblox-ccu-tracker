"""CCU poller: every interval, reads the live player count of every tracked game
(50 per request) and stores one timestamped snapshot per game per slot.

Slots are aligned to the interval (e.g. :00, :15, :30, :45). A restart inside
a slot resumes that slot after the last game it finished; the primary key
(universe_id, slot_ts) makes duplicate snapshots impossible.
"""

from __future__ import annotations

import logging
import re
import threading
import time

from . import db
from .api import ApiError, RobloxClient, Stopped, chunked

log = logging.getLogger("poller")

AFK_NAME_HINTS = ("afk", "idle", "free ugc", "afk for ugc", "ugc for afk")


def slot_for(ts: float, interval_s: int) -> int:
    return int(ts // interval_s) * interval_s


def afk_by_name(name: str | None, description: str | None = None) -> int:
    text = f"{name or ''} {description or ''}".lower()
    if re.search(r"\bafk", (name or "").lower()):
        return 2  # says so in its name
    return 1 if any(re.search(r"\b" + re.escape(h) + r"\b", text) for h in AFK_NAME_HINTS) else 0


class Poller:
    def __init__(self, cfg, conn, client: RobloxClient, stop: threading.Event,
                 session_id: int | None = None, after_cycle=None):
        self.cfg = cfg
        self.p = cfg.section("poller")
        self.interval = int(self.p["interval_minutes"]) * 60
        self.conn = conn
        self.client = client
        self.stop = stop
        self.session_id = session_id
        self.after_cycle = after_cycle  # callable(slot_ts)
        self.last_cycle_seconds: float | None = None

    # -- one cycle ---------------------------------------------------------
    SIZE = "MAX(COALESCE(cur_playing, 0), COALESCE(peak_24h, 0))"

    def busy_cutoff(self, slot: int) -> int:
        """Player count at which a game is polled every slot. Three tiers share one poll:
        busy games every slot, quiet ones (some players, under the cutoff) every Nth slot,
        empty ones (no players now or in 24 h) every Mth slot; new games always. The cutoff
        starts at quiet_ccu and rises until one poll fits poll_budget games (20 requests
        a minute is ~1,000 games a minute). Fixed once per slot, so a resumed poll keeps
        the same list."""
        saved = db.get_meta(self.conn, "poller.cutoff", {}) or {}
        if saved.get("slot") == slot:
            return int(saved["value"])
        n_q, n_e = self._tiers()
        budget = int(self.p.get("poll_budget", 14000))
        floor = int(self.p.get("quiet_ccu", 20))
        new = self.conn.execute("SELECT COUNT(*) FROM games WHERE active = 1 AND cur_playing IS NULL").fetchone()[0]
        sizes = [r[0] for r in self.conn.execute(
            f"SELECT {self.SIZE} FROM games WHERE active = 1 AND cur_playing IS NOT NULL ORDER BY 1 DESC")]
        empty = sum(1 for v in sizes if v <= 0)
        nonzero = len(sizes) - empty
        fixed = new + empty / n_e
        # Busy games are the first b of the sorted sizes; the rest of the non-empty are quiet.
        # Largest b with  fixed + b + (nonzero - b) / n_q <= budget.
        room = (budget - fixed - nonzero / n_q) / (1 - 1 / n_q) if n_q > 1 else budget - fixed
        b = max(0, min(nonzero, int(room)))
        value = floor if b >= nonzero else max(floor, sizes[b] + 1 if b < len(sizes) else floor)
        if b <= 0:
            log.warning("one poll can't fit %s games even with no busy games; raise "
                        "quiet_every_n_cycles / empty_every_n_cycles or the interval", f"{len(sizes) + new:,}")
        with db.tx(self.conn):
            db.set_meta(self.conn, "poller.cutoff", {"slot": slot, "value": value})
        return value

    def _tiers(self) -> tuple[int, int]:
        return (max(1, int(self.p.get("quiet_every_n_cycles", 4))),
                max(1, int(self.p.get("empty_every_n_cycles", 16))))

    def _selection(self, slot: int) -> tuple[str, tuple]:
        """Games to poll in this slot (see busy_cutoff). Rotating tiers are staggered by ID,
        so each slot carries an even share. A skipped game's last value is carried over in
        totals and charts; an empty game's is 0 anyway."""
        n_q, n_e = self._tiers()
        cut = self.busy_cutoff(slot)
        i = slot // self.interval
        return (f"active = 1 AND (cur_playing IS NULL OR {self.SIZE} >= ? "
                f"OR ({self.SIZE} > 0 AND universe_id % ? = ?) "
                f"OR ({self.SIZE} <= 0 AND universe_id % ? = ?))", (cut, n_q, i % n_q, n_e, i % n_e))

    def _begin(self, slot: int) -> dict:
        row = self.conn.execute("SELECT * FROM poll_cycles WHERE slot_ts = ?", (slot,)).fetchone()
        if row:
            return dict(row)
        where, args = self._selection(slot)
        expected = self.conn.execute(f"SELECT COUNT(*) FROM games WHERE {where}", args).fetchone()[0]
        with db.tx(self.conn):
            self.conn.execute(
                "INSERT INTO poll_cycles(slot_ts, started_at, status, games_expected, session_id) "
                "VALUES (?, ?, 'running', ?, ?)", (slot, db.now(), expected, self.session_id))
        return dict(self.conn.execute("SELECT * FROM poll_cycles WHERE slot_ts = ?", (slot,)).fetchone())

    def close_stale_cycles(self, current_slot: int) -> None:
        """Cycles left 'running' by a stop in an earlier slot become 'partial'."""
        with db.tx(self.conn):
            for (slot,) in self.conn.execute(
                    "SELECT slot_ts FROM poll_cycles WHERE status = 'running' AND slot_ts < ?",
                    (current_slot,)).fetchall():
                self._finish(slot, "partial")

    def _finish(self, slot: int, status: str) -> None:
        total, polled = self.conn.execute(
            "SELECT COALESCE(SUM(playing), 0), COUNT(*) FROM ccu_snapshots WHERE slot_ts = ?",
            (slot,)).fetchone()
        progress = db.get_meta(self.conn, "poller.progress", {}) or {}
        n_polled = progress.get("polled", polled) if progress.get("slot") == slot else polled
        self.conn.execute(
            "UPDATE poll_cycles SET status = ?, finished_at = ?, total_counted = ?, games_polled = ? "
            "WHERE slot_ts = ?", (status, db.now(), total, n_polled, slot))

    def run_cycle(self, slot: int) -> str:
        t0 = time.monotonic()
        cycle = self._begin(slot)
        if cycle["status"] in ("complete", "partial", "failed"):
            return cycle["status"]
        progress = db.get_meta(self.conn, "poller.progress", {}) or {}
        if progress.get("slot") != slot:
            progress = {"slot": slot, "after_id": 0, "polled": 0, "failed_batches": 0, "batches": 0}
        where, args = self._selection(slot)
        ids = [r[0] for r in self.conn.execute(
            f"SELECT universe_id FROM games WHERE {where} AND universe_id > ? ORDER BY universe_id",
            (*args, progress["after_id"]))]
        prev = {r[0]: r[1] for r in self.conn.execute(
            "SELECT universe_id, cur_playing FROM games WHERE active = 1")}
        # Likes/dislikes: this slot's share of the games, interleaved with the CCU batches so
        # they add no time to the round (v7; before, all games once an hour made that round
        # run ~30 min and skip the next slot). A votes batch only runs once the CCU batches
        # have passed its ids, so this slot's snapshots exist to take the votes.
        votes_queue = list(chunked([u for u in self.vote_ids(slot) if u > progress.get("votes_after", 0)], 100))
        for batch in chunked(ids, int(self.p["batch_size"])):
            if self.stop.is_set():
                raise Stopped()
            if votes_queue and votes_queue[0][-1] <= progress["after_id"]:
                self._votes_step(slot, votes_queue.pop(0), progress)
            progress["batches"] += 1
            try:
                items = self.client.games(batch)
            except Stopped:
                raise
            except ApiError as e:
                progress["failed_batches"] += 1
                log.warning("batch of %d failed: %s", len(batch), e)
                items = None
            ts = db.now()
            with db.tx(self.conn):
                if items is not None:
                    self._store(slot, ts, batch, items, prev)
                    progress["polled"] += len(items)
                progress["after_id"] = batch[-1]
                db.set_meta(self.conn, "poller.progress", progress)

        for batch in votes_queue:   # whatever the CCU batches didn't make room for
            if self.stop.is_set():
                raise Stopped()
            self._votes_step(slot, batch, progress)
        failed = progress["batches"] and progress["failed_batches"] > progress["batches"] / 2
        status = "failed" if failed else "complete"
        with db.tx(self.conn):
            self._finish(slot, status)
            self.conn.execute("UPDATE poll_cycles SET votes_included = 1 WHERE slot_ts = ?", (slot,))
            self._update_derived(slot)
            if failed:
                db.add_alert(self.conn, "poller_failed", "critical", "Poll cycle failed",
                             f"{progress['failed_batches']} of {progress['batches']} batches failed "
                             f"in the {time.strftime('%H:%M', time.localtime(slot))} cycle.",
                             dedupe_key=f"poll_failed:{slot}")
        self.last_cycle_seconds = time.monotonic() - t0
        if self.last_cycle_seconds > self.interval:
            log.warning("poll cycle took %.0f min, longer than the %d min interval; "
                        "raise requests_per_minute or the interval", self.last_cycle_seconds / 60,
                        self.interval // 60)
        log.info("cycle %s %s: %d games (every-slot games: %d+ players), %.0fs",
                 time.strftime("%H:%M", time.localtime(slot)), status, progress["polled"],
                 self.busy_cutoff(slot), self.last_cycle_seconds)
        return status

    def vote_ids(self, slot: int) -> list[int]:
        """This slot's share of the games for likes/dislikes: universe_id mod n picks one of n
        groups, so each game is fetched once every n slots (once an hour at n = 4)."""
        n = max(1, int(self.p["votes_every_n_cycles"]))
        part = (slot // self.interval) % n
        return [r[0] for r in self.conn.execute(
            "SELECT universe_id FROM games WHERE active = 1 AND COALESCE(cur_playing, 0) > 0 "
            "AND universe_id % ? = ? ORDER BY universe_id", (n, part))]

    def _store(self, slot: int, ts: int, batch: list[int], items: list[dict], prev: dict) -> None:
        seen = set()
        for g in items:
            uid = g["universe_id"]
            seen.add(uid)
            playing = g["playing"]
            # Skip rows for games that stay at zero players (read as 0 later).
            if not (playing == 0 and (prev.get(uid) or 0) == 0):
                self.conn.execute(
                    "INSERT OR IGNORE INTO ccu_snapshots(universe_id, slot_ts, ts, playing, visits, "
                    "favorites, max_players) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (uid, slot, ts, playing, g["visits"], g["favorites"], g["max_players"]))
            self.conn.execute(
                "UPDATE games SET cur_playing = ?, cur_slot = ?, visits = ?, favorites = COALESCE(?, favorites), "
                "max_players = COALESCE(?, max_players), updated = COALESCE(?, updated), "
                "created = COALESCE(created, ?), name = COALESCE(?, name), "
                "root_place_id = COALESCE(root_place_id, ?), creator_name = COALESCE(?, creator_name), "
                "creator_type = COALESCE(?, creator_type), creator_id = COALESCE(?, creator_id), "
                "genre = COALESCE(?, genre), genre_l1 = COALESCE(?, genre_l1), genre_l2 = COALESCE(?, genre_l2), "
                "missing_count = 0 WHERE universe_id = ?",
                (playing, slot, g["visits"], g["favorites"], g["max_players"], g["updated"],
                 g["created"], g["name"], g["root_place_id"], g["creator_name"], g["creator_type"],
                 g["creator_id"], g["genre"], g["genre_l1"], g["genre_l2"], uid))
        for uid in set(batch) - seen:
            # Not returned: deleted or private. Deactivate after 5 misses in a row;
            # the daily metadata refresh re-checks inactive games.
            self.conn.execute(
                "UPDATE games SET missing_count = missing_count + 1, "
                "active = CASE WHEN missing_count + 1 >= 5 THEN 0 ELSE active END WHERE universe_id = ?",
                (uid,))

    def _votes_step(self, slot: int, batch: list[int], progress: dict) -> None:
        """One likes/dislikes batch; a failed batch is skipped (its games try again next hour)."""
        try:
            votes = self.client.votes(batch)
        except Stopped:
            raise
        except ApiError as e:
            log.warning("votes batch failed: %s", e)
            votes = []
        with db.tx(self.conn):
            for v in votes:
                self.conn.execute("UPDATE ccu_snapshots SET up_votes = ?, down_votes = ? "
                                  "WHERE universe_id = ? AND slot_ts = ?",
                                  (v["up"], v["down"], v["universe_id"], slot))
                self.conn.execute("UPDATE games SET up_votes = ?, down_votes = ? WHERE universe_id = ?",
                                  (v["up"], v["down"], v["universe_id"]))
            progress["votes_after"] = batch[-1]
            db.set_meta(self.conn, "poller.progress", progress)

    def _update_derived(self, slot: int) -> None:
        """Values the games table keeps for fast sorting: 1h ago, 24h ago, 24h peak."""
        h1, d1 = slot - 3600, slot - 86400
        have_h1 = self.conn.execute("SELECT 1 FROM poll_cycles WHERE slot_ts = ? AND status = 'complete'",
                                    (h1,)).fetchone()
        have_d1 = self.conn.execute("SELECT 1 FROM poll_cycles WHERE slot_ts = ? AND status = 'complete'",
                                    (d1,)).fetchone()
        self.conn.execute(
            "UPDATE games SET "
            "playing_1h = CASE WHEN ? THEN COALESCE((SELECT playing FROM ccu_snapshots s "
            "  WHERE s.universe_id = games.universe_id AND s.slot_ts = ?), 0) END, "
            "playing_24h = CASE WHEN ? THEN COALESCE((SELECT playing FROM ccu_snapshots s "
            "  WHERE s.universe_id = games.universe_id AND s.slot_ts = ?), 0) END, "
            "peak_24h = (SELECT MAX(playing) FROM ccu_snapshots s WHERE s.universe_id = games.universe_id "
            "  AND s.slot_ts > ? AND s.slot_ts <= ?) "
            "WHERE active = 1 AND cur_slot = ?",
            (1 if have_h1 else 0, h1, 1 if have_d1 else 0, d1, slot - 86400, slot, slot))

    # -- extras: metadata and icons ------------------------------------------------
    def refresh_metadata(self, limit: int = 500) -> int:
        cutoff = db.now() - int(self.p["metadata_refresh_hours"]) * 3600
        ids = [r[0] for r in self.conn.execute(
            "SELECT universe_id FROM games WHERE COALESCE(meta_refreshed_at, 0) < ? "
            "ORDER BY active DESC, COALESCE(cur_playing, 0) DESC LIMIT ?", (cutoff, limit))]
        done = 0
        for batch in chunked(ids, 50):
            if self.stop.is_set():
                raise Stopped()
            try:
                items = self.client.games_full(batch)
            except ApiError as e:
                log.warning("metadata batch failed: %s", e)
                continue
            ts = db.now()
            returned = {g["universe_id"] for g in items}
            with db.tx(self.conn):
                for g in items:
                    self.conn.execute(
                        "UPDATE games SET name = COALESCE(?, name), description = ?, "
                        "max_players = COALESCE(?, max_players), created = COALESCE(?, created), "
                        "updated = COALESCE(?, updated), genre = ?, genre_l1 = ?, genre_l2 = ?, "
                        "creator_name = COALESCE(?, creator_name), creator_type = COALESCE(?, creator_type), "
                        "creator_id = COALESCE(?, creator_id), afk_by_name = ?, meta_refreshed_at = ?, "
                        "active = 1, missing_count = 0 WHERE universe_id = ?",
                        (g["name"], g["description"], g["max_players"], g["created"], g["updated"],
                         g["genre"], g["genre_l1"], g["genre_l2"], g["creator_name"], g["creator_type"],
                         g["creator_id"], afk_by_name(g["name"], g["description"]), ts, g["universe_id"]))
                for uid in set(batch) - returned:
                    self.conn.execute("UPDATE games SET meta_refreshed_at = ? WHERE universe_id = ?",
                                      (ts, uid))
            done += len(items)
        return done

    def fetch_icons(self, limit: int = 500) -> int:
        recheck = db.now() - 7 * 86400
        ids = [r[0] for r in self.conn.execute(
            "SELECT universe_id FROM games WHERE active = 1 AND (icon_url IS NULL AND "
            "COALESCE(icon_checked_at, 0) < ? OR COALESCE(icon_checked_at, 0) < ?) "
            "ORDER BY COALESCE(cur_playing, 0) DESC LIMIT ?",
            (db.now() - 3600, recheck, limit))]
        got = 0
        for batch in chunked(ids, 100):
            if self.stop.is_set():
                raise Stopped()
            try:
                icons = self.client.icons(batch)
            except ApiError as e:
                log.warning("icons batch failed: %s", e)
                continue
            ts = db.now()
            with db.tx(self.conn):
                for ic in icons:
                    url = ic["url"] if ic["state"] == "Completed" else None
                    self.conn.execute("UPDATE games SET icon_url = COALESCE(?, icon_url), icon_checked_at = ? "
                                      "WHERE universe_id = ?", (url, ts, ic["universe_id"]))
                    got += url is not None
                for uid in set(batch) - {ic["universe_id"] for ic in icons}:
                    self.conn.execute("UPDATE games SET icon_checked_at = ? WHERE universe_id = ?", (ts, uid))
        return got

    # -- loop ---------------------------------------------------------------
    def run(self) -> None:
        while not self.stop.is_set():
            try:
                slot = slot_for(time.time(), self.interval)
                self.close_stale_cycles(slot)
                row = self.conn.execute("SELECT status FROM poll_cycles WHERE slot_ts = ?", (slot,)).fetchone()
                if row is None or row[0] == "running":
                    self.run_cycle(slot)
                    if self.after_cycle:
                        try:
                            self.after_cycle(slot)
                        except Exception:
                            log.exception("after-cycle hook failed")
                    # Use the rest of the slot for icons and metadata.
                    self.fetch_icons()
                    self.refresh_metadata()
                wait = slot + self.interval - time.time() + 2
                if wait > 0 and self.stop.wait(wait):
                    break
            except Stopped:
                break
            except Exception:
                log.exception("poller error; retrying in 60s")
                if self.stop.wait(60):
                    break
