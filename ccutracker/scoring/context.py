"""Data access for signals: one context per scoring run, with cached series."""

from __future__ import annotations

from datetime import datetime

from .. import db
from .base import Series


def parse_iso(ts: str | None) -> int | None:
    if not ts:
        return None
    try:
        return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None



CARRY_SLOTS = 3  # slots a value is carried over when a game wasn't polled

class Context:
    def __init__(self, conn, cfg, now: int | None = None, history_hours: int = 72):
        self.conn = conn
        self.cfg = cfg
        self.now = now or db.now()
        self.interval = int(cfg.get("poller", "interval_minutes")) * 60
        self.min_ccu = int(cfg.get("scoring", "min_ccu"))
        self.history_hours = history_hours
        self.since = self.now - history_hours * 3600
        self.complete_slots = [r[0] for r in conn.execute(
            "SELECT slot_ts FROM poll_cycles WHERE status = 'complete' AND slot_ts >= ? ORDER BY slot_ts",
            (self.since,))]
        self._slot_set = set(self.complete_slots)
        rows = conn.execute(
            "SELECT universe_id, name, description, cur_playing, peak_24h, playing_1h, max_players, created, "
            "updated, afk_by_name, genre_l1, genre_l2, favorites, up_votes, down_votes, visits, root_place_id "
            "FROM games WHERE active = 1 AND (COALESCE(cur_playing, 0) >= ? OR COALESCE(peak_24h, 0) >= ?)",
            (self.min_ccu, self.min_ccu)).fetchall()
        self.games = {r["universe_id"]: dict(r) for r in rows}
        for g in self.games.values():
            g["created_ts"] = parse_iso(g["created"])
            g["updated_ts"] = parse_iso(g["updated"])
        self._series: dict[int, Series] = {}
        self._daily: dict[int, list] = {}
        self._trust: dict[int, dict] = {}

    def size(self, uid: int) -> float:
        g = self.games.get(uid) or {}
        return float(g.get("cur_playing") or g.get("peak_24h") or 0)

    def sizes(self) -> dict[int, float]:
        return {u: self.size(u) for u in self.games}

    def series(self, uid: int) -> Series:
        s = self._series.get(uid)
        if s is not None:
            return s
        rows = {r[0]: r for r in self.conn.execute(
            "SELECT slot_ts, playing, visits, favorites, up_votes, down_votes FROM ccu_snapshots "
            "WHERE universe_id = ? AND slot_ts >= ? ORDER BY slot_ts", (uid, self.since))}
        slots, playing, visits, favs, up, down = [], [], [], [], [], []
        # A missing snapshot means "unchanged": 0 -> 0 isn't stored, and quiet games are
        # polled every Nth slot. Carry the last value over up to CARRY_SLOTS gaps.
        last, gap = 0, 0
        for slot in self.complete_slots:
            r = rows.get(slot)
            slots.append(slot)
            if r is None:
                gap += 1
                playing.append(last if gap <= CARRY_SLOTS else 0)
                visits.append(None)
                favs.append(None)
                up.append(None)
                down.append(None)
            else:
                last, gap = r[1], 0
                playing.append(r[1])
                visits.append(r[2])
                favs.append(r[3])
                up.append(r[4])
                down.append(r[5])
        s = Series(slots, playing, visits, favs, up, down)
        self._series[uid] = s
        return s

    def history_weight(self, uid: int) -> dict:
        """How much RoWatcher's days count for this game (see history.agreement)."""
        a = self._trust.get(uid)
        if a is None:
            from ..history import agreement
            a = self._trust[uid] = agreement(self.conn, uid)
        return a

    def daily(self, uid: int) -> list[tuple]:
        """Whole UTC days as (day_ts, avg, min, max, weight), oldest first. Our own day
        (weight 1.0) wherever we polled it well; otherwise RoWatcher's day at its
        history weight; otherwise a thinly polled own day at 0.5."""
        d = self._daily.get(uid)
        if d is not None:
            return d
        from ..history import OWN_MIN_SAMPLES
        own = {r[0]: r for r in self.conn.execute(
            "SELECT day_ts, avg_playing, min_playing, max_playing, n FROM ccu_daily WHERE universe_id = ?", (uid,))}
        ext = {r[0]: r for r in self.conn.execute(
            "SELECT day_ts, avg_playing, min_playing, max_playing FROM ext_daily WHERE universe_id = ?", (uid,))}
        w_ext = self.history_weight(uid)["weight"] if ext else 0.0
        out = []
        for day in sorted(set(own) | set(ext)):
            o, e = own.get(day), ext.get(day)
            if o and o[4] >= OWN_MIN_SAMPLES:
                out.append((day, o[1], o[2], o[3], 1.0))
            elif e:
                out.append((day, e[1], e[2], e[3], w_ext))
            else:
                out.append((day, o[1], o[2], o[3], 0.5))
        self._daily[uid] = out
        return out

    def coverage(self, hours: float) -> float:
        """Share of the expected slots in the last `hours` that have complete cycles."""
        expected = hours * 3600 / self.interval
        got = sum(1 for s in self.complete_slots if s >= self.now - hours * 3600)
        return min(1.0, got / expected) if expected else 0.0
