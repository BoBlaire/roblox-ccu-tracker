"""Anomaly alerts raised after each poll cycle."""

from __future__ import annotations

import logging
import time

from . import db

log = logging.getLogger("alerts")


def check_cycle(conn, cfg, slot: int) -> int:
    a = cfg.section("alerts")
    factor, min_ccu = float(a["game_jump_factor"]), int(a["game_jump_min_ccu"])
    raised = 0
    hhmm = time.strftime("%H:%M", time.localtime(slot))
    with db.tx(conn):
        # A game jumping 10x (configurable) within an hour.
        for g in conn.execute(
                "SELECT universe_id, name, cur_playing, playing_1h FROM games WHERE cur_slot = ? AND "
                "cur_playing >= ? AND playing_1h IS NOT NULL AND cur_playing >= ? * MAX(playing_1h, 1)",
                (slot, min_ccu, factor)).fetchall():
            if db.add_alert(conn, "game_jump", "warn",
                            f"{g['name'] or g['universe_id']} jumped {g['cur_playing'] / max(g['playing_1h'], 1):.0f}x in an hour",
                            f"{g['playing_1h']:,} → {g['cur_playing']:,} players at {hhmm}.",
                            g["universe_id"], dedupe_key=f"jump:{g['universe_id']}:{slot // 3600}"):
                raised += 1
        # A sharp platform drop, measured on the games counted in both cycles.
        prev = conn.execute("SELECT slot_ts FROM poll_cycles WHERE slot_ts < ? AND status = 'complete' "
                            "ORDER BY slot_ts DESC LIMIT 1", (slot,)).fetchone()
        interval = int(cfg.get("poller", "interval_minutes")) * 60
        if prev and slot - prev[0] <= 2 * interval:
            now_sum, prev_sum = conn.execute(
                "SELECT COALESCE(SUM(a.playing), 0), COALESCE(SUM(b.playing), 0) FROM ccu_snapshots a "
                "JOIN ccu_snapshots b ON b.universe_id = a.universe_id AND b.slot_ts = ? WHERE a.slot_ts = ?",
                (prev[0], slot)).fetchone()
            if prev_sum > 0:
                drop = (prev_sum - now_sum) / prev_sum * 100
                if drop >= float(a["platform_drop_pct"]):
                    if db.add_alert(conn, "platform_drop", "critical",
                                    f"Platform players fell {drop:.0f}% in one poll",
                                    f"{prev_sum:,} → {now_sum:,} across the same games at {hhmm}. Could be an "
                                    "outage, a mass bot kick, or an API change.",
                                    dedupe_key=f"drop:{slot}"):
                        raised += 1
    return raised


def drain_shape_problems(conn) -> int:
    from . import shapes
    n = 0
    while True:
        try:
            endpoint, problem = shapes.problems.get_nowait()
        except Exception:
            break
        with db.tx(conn):
            if db.add_alert(conn, "api_shape", "critical", f"Roblox changed the {endpoint} response",
                            f"{problem}. Affected data was skipped, not stored. Check the logs.",
                            dedupe_key=f"shape:{endpoint}:{problem}:{db.now() // 86400}"):
                n += 1
    return n
