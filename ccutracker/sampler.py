"""Server sampler: now and then, reads one or two public server-list pages for
the biggest games and stores summary statistics (fill, fps, ping spread).
Roblox allows only 3 server-list requests a minute and the list is incomplete,
so this never tries to read every server."""

from __future__ import annotations

import json
import logging
import statistics
import threading
import time
from collections import Counter

from . import db
from .api import ApiError, RobloxClient, Stopped

log = logging.getLogger("sampler")


def _pct(values: list[float], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def summarize(servers: list[dict]) -> dict:
    """Summary statistics for one sample of public servers."""
    if not servers:
        return {"servers_seen": 0, "players_seen": 0}
    playing = [s["playing"] for s in servers]
    maxes = [s["max"] for s in servers if s["max"]]
    fills = [s["playing"] / s["max"] for s in servers if s["max"]]
    fps = [float(s["fps"]) for s in servers if s.get("fps") is not None]
    ping = [float(s["ping"]) for s in servers if s.get("ping") is not None]
    counts = Counter(playing)
    modal_share = counts.most_common(1)[0][1] / len(playing)
    return {
        "servers_seen": len(servers),
        "players_seen": sum(playing),
        "max_players": max(maxes) if maxes else None,
        "full_share": sum(1 for s in servers if s["max"] and s["playing"] >= s["max"]) / len(servers),
        "fill_mean": statistics.fmean(fills) if fills else None,
        "fps_mean": statistics.fmean(fps) if fps else None,
        "fps_std": statistics.pstdev(fps) if len(fps) > 1 else None,
        "fps_p10": _pct(fps, 0.10),
        "ping_mean": statistics.fmean(ping) if ping else None,
        "ping_std": statistics.pstdev(ping) if len(ping) > 1 else None,
        "ping_p10": _pct(ping, 0.10),
        "ping_p50": _pct(ping, 0.50),
        "ping_p90": _pct(ping, 0.90),
        "modal_count_share": modal_share,
        "histogram": json.dumps(sorted(counts.items())),
    }


class Sampler:
    def __init__(self, cfg, conn, client: RobloxClient, stop: threading.Event):
        self.s = cfg.section("sampler")
        self.conn = conn
        self.client = client
        self.stop = stop

    def sample_game(self, universe_id: int, place_id: int, playing: int | None) -> dict | None:
        servers, cursor, pages, seen_ids = [], None, 0, set()
        while pages < int(self.s["pages_per_game"]):
            res = self.client.servers(place_id, cursor)
            pages += 1
            for srv in res["servers"]:
                if srv["id"] not in seen_ids:  # pages can repeat servers
                    seen_ids.add(srv["id"])
                    servers.append(srv)
            cursor = res["next_cursor"]
            if not cursor:
                break
        stats = summarize(servers)
        with db.tx(self.conn):
            self.conn.execute(
                "INSERT INTO server_samples(ts, universe_id, place_id, pages, servers_seen, players_seen, "
                "playing_reported, max_players, full_share, fill_mean, fps_mean, fps_std, fps_p10, ping_mean, "
                "ping_std, ping_p10, ping_p50, ping_p90, modal_count_share, histogram) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (db.now(), universe_id, place_id, pages, stats["servers_seen"], stats["players_seen"],
                 playing, stats.get("max_players"), stats.get("full_share"), stats.get("fill_mean"),
                 stats.get("fps_mean"), stats.get("fps_std"), stats.get("fps_p10"), stats.get("ping_mean"),
                 stats.get("ping_std"), stats.get("ping_p10"), stats.get("ping_p50"), stats.get("ping_p90"),
                 stats.get("modal_count_share"), stats.get("histogram")))
        return stats

    def run_round(self) -> int:
        games = self.conn.execute(
            "SELECT universe_id, root_place_id, cur_playing FROM games WHERE active = 1 AND "
            "root_place_id IS NOT NULL AND COALESCE(cur_playing, 0) > 0 "
            "ORDER BY cur_playing DESC LIMIT ?", (int(self.s["top_n"]),)).fetchall()
        done = 0
        for g in games:
            if self.stop.is_set():
                raise Stopped()
            try:
                self.sample_game(g["universe_id"], g["root_place_id"], g["cur_playing"])
                done += 1
            except Stopped:
                raise
            except ApiError as e:
                log.warning("server sample for %s failed: %s", g["universe_id"], e)
        with db.tx(self.conn):
            db.set_meta(self.conn, "sampler.last_round", db.now())
        log.info("server sampler: %d games sampled", done)
        return done

    def run(self) -> None:
        interval = int(self.s["interval_minutes"]) * 60
        # Give the poller a head start so there is a top-N to sample.
        if self.stop.wait(120):
            return
        while not self.stop.is_set():
            try:
                last = db.get_meta(self.conn, "sampler.last_round", 0) or 0
                due = last + interval - time.time()
                if due > 0:
                    if self.stop.wait(min(due, 300)):
                        break
                    continue
                self.run_round()
            except Stopped:
                break
            except Exception:
                log.exception("sampler error; retrying in 5 min")
                if self.stop.wait(300):
                    break
