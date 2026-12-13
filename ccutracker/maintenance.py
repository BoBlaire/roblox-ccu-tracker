"""Roll-ups, retention, backups and database size checks.

Retention: full-resolution snapshots for ``raw_days`` (30), hourly averages
for ``hourly_days`` (365), daily averages forever. Data is only deleted after
the roll-up that replaces it exists.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import time
from pathlib import Path

from . import db

log = logging.getLogger("maint")


def rollup_hourly(conn, interval_s: int, upto: int | None = None) -> int:
    """Roll every finished hour after the last rolled one into ccu_hourly."""
    upto = (upto or db.now()) // 3600 * 3600  # hours strictly before this are finished
    done = db.get_meta(conn, "rollup.hourly_done")
    if done is None:
        first = conn.execute("SELECT MIN(slot_ts) FROM ccu_snapshots").fetchone()[0]
        if first is None:
            return 0
        done = first // 3600 * 3600 - 3600
    hours = 0
    h = done + 3600
    while h < upto:
        cycles = conn.execute("SELECT COUNT(*) FROM poll_cycles WHERE slot_ts >= ? AND slot_ts < ? AND "
                              "status IN ('complete', 'partial')", (h, h + 3600)).fetchone()[0]
        with db.tx(conn):
            if cycles:
                # Average over the hour's cycles; skipped zero rows count as 0.
                conn.execute(
                    "INSERT OR REPLACE INTO ccu_hourly(universe_id, hour_ts, avg_playing, min_playing, max_playing, n, "
                    "visits_last, favorites_last, up_last, down_last) "
                    "SELECT a.universe_id, ?, a.s * 1.0 / ?, CASE WHEN a.n < ? THEN 0 ELSE a.mn END, a.mx, a.n, "
                    "l.visits, l.favorites, "
                    "(SELECT up_votes FROM ccu_snapshots u WHERE u.universe_id = a.universe_id AND u.slot_ts >= ? "
                    "  AND u.slot_ts < ? AND u.up_votes IS NOT NULL ORDER BY u.slot_ts DESC LIMIT 1), "
                    "(SELECT down_votes FROM ccu_snapshots u WHERE u.universe_id = a.universe_id AND u.slot_ts >= ? "
                    "  AND u.slot_ts < ? AND u.down_votes IS NOT NULL ORDER BY u.slot_ts DESC LIMIT 1) "
                    "FROM (SELECT universe_id, SUM(playing) s, MIN(playing) mn, MAX(playing) mx, COUNT(*) n, "
                    "      MAX(slot_ts) last_slot FROM ccu_snapshots WHERE slot_ts >= ? AND slot_ts < ? "
                    "      GROUP BY universe_id) a "
                    "JOIN ccu_snapshots l ON l.universe_id = a.universe_id AND l.slot_ts = a.last_slot",
                    (h, cycles, cycles, h, h + 3600, h, h + 3600, h, h + 3600))
            db.set_meta(conn, "rollup.hourly_done", h)
        hours += 1
        h += 3600
    return hours


def rollup_daily(conn, upto: int | None = None) -> int:
    upto = (upto or db.now()) // 86400 * 86400
    done = db.get_meta(conn, "rollup.daily_done")
    if done is None:
        first = conn.execute("SELECT MIN(hour_ts) FROM ccu_hourly").fetchone()[0]
        if first is None:
            return 0
        done = first // 86400 * 86400 - 86400
    days = 0
    d = done + 86400
    while d < upto:
        hrs = conn.execute("SELECT COUNT(DISTINCT hour_ts) FROM ccu_hourly WHERE hour_ts >= ? AND hour_ts < ?",
                           (d, d + 86400)).fetchone()[0]
        with db.tx(conn):
            if hrs:
                conn.execute(
                    "INSERT OR REPLACE INTO ccu_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, n, "
                    "visits_last, favorites_last, up_last, down_last) "
                    "SELECT a.universe_id, ?, a.s / ?, a.mn, a.mx, a.n, l.visits_last, l.favorites_last, "
                    "l.up_last, l.down_last FROM (SELECT universe_id, SUM(avg_playing) s, MIN(min_playing) mn, "
                    "MAX(max_playing) mx, SUM(n) n, MAX(hour_ts) lh FROM ccu_hourly WHERE hour_ts >= ? AND hour_ts < ? "
                    "GROUP BY universe_id) a JOIN ccu_hourly l ON l.universe_id = a.universe_id AND l.hour_ts = a.lh",
                    (d, float(hrs), d, d + 86400))
            db.set_meta(conn, "rollup.daily_done", d)
        days += 1
        d += 86400
    return days


def apply_retention(conn, cfg) -> dict:
    r = cfg.section("retention")
    now = db.now()
    raw_cut = now - int(r["raw_days"]) * 86400
    hourly_cut = now - int(r["hourly_days"]) * 86400
    hourly_done = db.get_meta(conn, "rollup.hourly_done", 0) or 0
    daily_done = db.get_meta(conn, "rollup.daily_done", 0) or 0
    raw_cut = min(raw_cut, hourly_done)          # never delete what isn't rolled up
    hourly_cut = min(hourly_cut, daily_done)
    deleted = {"snapshots": 0, "hourly": 0}
    # Delete one poll slot per transaction so the GUI never waits long on a lock.
    old_slots = [r[0] for r in conn.execute(
        "SELECT DISTINCT slot_ts FROM ccu_snapshots WHERE slot_ts < ? ORDER BY slot_ts", (raw_cut,))]
    for slot in old_slots:
        with db.tx(conn):
            deleted["snapshots"] += conn.execute("DELETE FROM ccu_snapshots WHERE slot_ts = ?", (slot,)).rowcount
    with db.tx(conn):
        deleted["hourly"] = conn.execute("DELETE FROM ccu_hourly WHERE hour_ts < ?", (hourly_cut,)).rowcount
        conn.execute("DELETE FROM logs WHERE ts < ?", (now - 30 * 86400,))
        conn.execute("DELETE FROM api_stats WHERE hour_ts < ?", (now - 30 * 86400,))
        conn.execute("DELETE FROM score_history WHERE computed_at < ?", (now - 90 * 86400,))
    if deleted["snapshots"] or deleted["hourly"]:
        log.info("retention removed %(snapshots)d snapshots and %(hourly)d hourly rows", deleted)
    return deleted


def backup(cfg, reason: str = "manual") -> Path:
    """Consistent copy with SQLite's online backup API (safe while the tracker runs)."""
    cfg.ensure_dirs()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = cfg.backup_dir / f"tracker-{stamp}-{reason}.db"
    src = sqlite3.connect(cfg.db_path, timeout=30)
    try:
        out = sqlite3.connect(dest)
        with out:
            src.backup(out, pages=4096, sleep=0.05)
        out.close()
    finally:
        src.close()
    keep = int(cfg.get("storage", "backups_keep"))
    backups = sorted(cfg.backup_dir.glob("tracker-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep:]:
        try:
            old.unlink()
        except OSError:
            pass
    log.info("backup written: %s", dest.name)
    return dest


def check_db_size(conn, cfg) -> int:
    size = db.db_size_bytes(cfg.db_path)
    warn = int(cfg.get("storage", "db_warn_mb")) * 1024 * 1024
    if size > warn:
        with db.tx(conn):
            db.add_alert(conn, "db_size", "warn", f"Database is {size / 1024 / 1024:,.0f} MB",
                         f"Above the {warn // 1024 // 1024:,} MB warning level. Lower retention.raw_days in "
                         "config.toml, or move old backups.", dedupe_key=f"dbsize:{db.now() // 86400}")
    return size


_disk_logged = {"level": None, "ts": 0.0}


def check_disk_space(conn, cfg, usage=shutil.disk_usage) -> dict:
    """Free space on the drive that holds the database. Below storage.disk_warn_gb
    it raises a warning alert, below a quarter of that a critical one (once a day
    each), and says so in the log at most once an hour. When the drive fills up,
    SQLite can't write anything (2026-12-13 on BoboServ), so this has to come early."""
    total, _used, free = usage(cfg.db_path.parent)
    warn = float(cfg.get("storage", "disk_warn_gb")) * 1024 ** 3
    level = "critical" if free < warn / 4 else "warn" if free < warn else None
    info = {"free": free, "total": total, "warn": int(warn), "level": level}
    if level is None:
        _disk_logged["level"] = None
        return info
    gb = free / 1024 ** 3
    title = f"Only {gb:,.1f} GB free on the database's drive"
    detail = (f"Below the {warn / 1024 ** 3:,.0f} GB warning level. When the drive fills up the tracker can't save "
              "anything. Free some space, lower storage.backups_keep or retention.raw_days in config.toml.")
    try:
        with db.tx(conn):
            db.add_alert(conn, "disk_space", level, title, detail, dedupe_key=f"disk:{level}:{db.now() // 86400}")
    except sqlite3.OperationalError:
        pass    # the drive may already be too full to write the alert; the log line below still goes out
    now = time.time()
    if _disk_logged["level"] != level or now - _disk_logged["ts"] > 3600:
        log.warning("%s (warning level %.0f GB)", title, warn / 1024 ** 3)
        _disk_logged.update(level=level, ts=now)
    return info
