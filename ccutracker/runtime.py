"""The tracker process: runs the loops in threads and stops cleanly.

Stop paths: Ctrl+C / Ctrl+Break in its terminal, the ``stop`` command (which
writes ``data/stop.request``), or the GUI's Stop button (same file). On stop,
every loop finishes or rolls back its current write, the session is closed,
a backup is written, and the PID file is removed.
"""

from __future__ import annotations

import ctypes
import json
import logging
import os
import signal
import sys
import threading
import time

from . import __version__, alerts, db, maintenance, research
from .api import RobloxClient
from .crawler import Crawler
from .estimate import compute_platform
from .poller import Poller
from .sampler import Sampler
from .scoring import engine

log = logging.getLogger("tracker")


def pid_alive(pid: int) -> bool:
    """True if a process with this PID is running (Windows-safe: never signals it)."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
            return bool(ok) and code.value == STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def running_pid(cfg) -> int | None:
    try:
        pid = int(cfg.pid_file.read_text().strip())
    except (OSError, ValueError):
        return None
    return pid if pid_alive(pid) else None


class StatsSink:
    """Buffers per-endpoint request counts and flushes them hourly-bucketed."""

    def __init__(self):
        self._lock = threading.Lock()
        self._buf: dict[tuple[int, str], list[int]] = {}

    def __call__(self, endpoint: str, kind: str, ms: int) -> None:
        key = (db.now() // 3600 * 3600, endpoint)
        with self._lock:
            row = self._buf.setdefault(key, [0, 0, 0, 0, 0, 0])
            row[0] += 1
            row[1] += kind == "ok"
            row[2] += kind == "rate_limited"
            row[3] += kind == "error"
            row[4] += kind == "shape"
            row[5] += ms

    def flush(self, conn) -> None:
        with self._lock:
            buf, self._buf = self._buf, {}
        if not buf:
            return
        with db.tx(conn):
            for (h, ep), r in buf.items():
                conn.execute(
                    "INSERT INTO api_stats(hour_ts, endpoint, requests, ok, rate_limited, errors, shape_errors, total_ms) "
                    "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(hour_ts, endpoint) DO UPDATE SET "
                    "requests = requests + excluded.requests, ok = ok + excluded.ok, "
                    "rate_limited = rate_limited + excluded.rate_limited, errors = errors + excluded.errors, "
                    "shape_errors = shape_errors + excluded.shape_errors, total_ms = total_ms + excluded.total_ms",
                    (h, ep, *r))


class Tracker:
    def __init__(self, cfg, watch_stdin: bool = False):
        self.cfg = cfg
        self.watch_stdin = watch_stdin  # PufferPanel-style console: "stop" typed on stdin
        self.stop = threading.Event()
        self.stop_reason = "unknown"
        self.threads: list[threading.Thread] = []
        self.stats = StatsSink()
        self.client = RobloxClient(cfg, self.stop, stats_sink=self.stats)
        self.session_id: int | None = None
        self.poller: Poller | None = None

    # -- setup ---------------------------------------------------------------
    def _prepare(self) -> None:
        cfg = self.cfg
        cfg.ensure_dirs()
        self.conn = db.init_db(cfg.db_path)
        other = running_pid(cfg)
        if other and other != os.getpid():
            if self._other_is_live():
                self.conn.close()
                raise SystemExit(f"The tracker is already running (PID {other}). Use 'ccu stop' first.")
            # After a crash or reboot the old PID can belong to an unrelated program.
            log.warning("stale PID file (PID %s, no heartbeat for 2 min); starting anyway", other)
        if cfg.stop_file.exists():
            cfg.stop_file.unlink()
        cfg.pid_file.write_text(str(os.getpid()))
        with db.tx(self.conn):
            # A session left open means the last run died without a clean stop.
            self.conn.execute("UPDATE run_sessions SET ended_at = COALESCE((SELECT MAX(finished_at) FROM poll_cycles "
                              "WHERE session_id = run_sessions.id), started_at), end_reason = 'crashed or killed' "
                              "WHERE ended_at IS NULL")
            cur = self.conn.execute("INSERT INTO run_sessions(started_at, pid, version) VALUES (?, ?, ?)",
                                    (db.now(), os.getpid(), __version__))
            self.session_id = cur.lastrowid
        # Research evidence and reference points are loaded on every start.
        research.import_evidence(self.conn, cfg.root)
        research.seed_reference_points(self.conn)
        research.ensure_labelled_games_tracked(self.conn)
        from .crawler import seed_from_probe
        seed_from_probe(self.conn, cfg.root)

    def _thread(self, name: str, target) -> None:
        def run():
            try:
                target()
            except Exception:
                log.exception("%s loop crashed", name)
        t = threading.Thread(target=run, name=name, daemon=True)
        t.start()
        self.threads.append(t)

    # -- loops ----------------------------------------------------------------
    def _after_cycle(self, conn, slot: int) -> None:
        compute_platform(conn, self.cfg, slot)
        alerts.check_cycle(conn, self.cfg, slot)

    def _poller_loop(self) -> None:
        conn = db.connect(self.cfg.db_path)
        self.poller = Poller(self.cfg, conn, self.client, self.stop, self.session_id,
                             after_cycle=lambda slot: self._after_cycle(conn, slot))
        self.poller.run()
        conn.close()

    def _crawler_loop(self) -> None:
        conn = db.connect(self.cfg.db_path)
        Crawler(self.cfg, conn, self.client, self.stop).run()
        conn.close()

    def _sampler_loop(self) -> None:
        conn = db.connect(self.cfg.db_path)
        Sampler(self.cfg, conn, self.client, self.stop).run()
        conn.close()

    def _scoring_loop(self) -> None:
        conn = db.connect(self.cfg.db_path)
        interval = int(self.cfg.get("scoring", "interval_minutes")) * 60
        while not self.stop.is_set():
            try:
                last = db.get_meta(conn, "scoring.last_run", 0) or 0
                have = conn.execute("SELECT COUNT(*) FROM poll_cycles WHERE status = 'complete'").fetchone()[0]
                if have and time.time() - last >= interval:
                    engine.maybe_refit(conn, self.cfg)
                    engine.score_games(conn, self.cfg)
            except Exception:
                log.exception("scoring failed; retrying next round")
            if self.stop.wait(60):
                break
        conn.close()

    def _history_loop(self) -> None:
        from .history import HistoryImporter
        conn = db.connect(self.cfg.db_path)
        HistoryImporter(self.cfg, conn, self.stop).run()
        conn.close()

    def _rolimons_loop(self) -> None:
        from .rolimons import RolimonsImporter
        conn = db.connect(self.cfg.db_path)
        RolimonsImporter(self.cfg, conn, self.stop).run()
        conn.close()

    def _maintenance_loop(self) -> None:
        conn = db.connect(self.cfg.db_path)
        interval_s = int(self.cfg.get("poller", "interval_minutes")) * 60
        last_hourly = last_daily = last_disk = 0.0
        while not self.stop.is_set():
            try:
                if time.time() - last_disk > 60:    # first: a full drive stops every write after it
                    last_disk = time.time()
                    maintenance.check_disk_space(conn, self.cfg)
                self.stats.flush(conn)
                alerts.drain_shape_problems(conn)
                with db.tx(conn):
                    db.set_meta(conn, "tracker.heartbeat", {
                        "ts": db.now(), "pid": os.getpid(), "session": self.session_id,
                        "limiters": self.client.limiter_status(),
                        "last_cycle_seconds": self.poller.last_cycle_seconds if self.poller else None,
                        "threads": {t.name: t.is_alive() for t in self.threads}})
                if time.time() - last_hourly > 600:
                    maintenance.rollup_hourly(conn, interval_s)
                    research.validate_totals(conn, interval_s)
                    maintenance.check_db_size(conn, self.cfg)
                    last_hourly = time.time()
                if time.time() - last_daily > 6 * 3600:
                    maintenance.rollup_daily(conn)
                    maintenance.apply_retention(conn, self.cfg)
                    last_daily = time.time()
            except Exception:
                log.exception("maintenance error")
            if self.stop.wait(10):
                break
        self.stats.flush(conn)
        conn.close()

    def _other_is_live(self) -> bool:
        """Another tracker counts as running if its heartbeat or session is under 2 min old."""
        now = time.time()
        hb = db.get_meta(self.conn, "tracker.heartbeat", {}) or {}
        if not hb.get("stopped") and hb.get("ts", 0) > now - 120:
            return True
        row = self.conn.execute("SELECT MAX(started_at) FROM run_sessions WHERE ended_at IS NULL").fetchone()
        return bool(row and row[0] and row[0] > now - 120)

    # -- run / stop -------------------------------------------------------------
    def _on_signal(self, signum, _frame) -> None:
        if not self.stop.is_set():
            self.stop_reason = {signal.SIGINT: "Ctrl+C", signal.SIGTERM: "stop signal"}.get(signum, f"signal {signum}")
            print("\nStopping cleanly: finishing the current writes...", flush=True)
            self.stop.set()

    def _stdin_loop(self) -> None:
        """Console commands, for panels like PufferPanel that type a stop command."""
        for line in sys.stdin:
            cmd = line.strip().lower()
            if cmd in ("stop", "quit", "exit", "end"):
                if not self.stop.is_set():
                    self.stop_reason = "stop command (console)"
                    print("Stopping cleanly: finishing the current writes...", flush=True)
                    self.stop.set()
                return
            if cmd:
                print("Commands: stop (clean stop). The dashboard shows everything else.", flush=True)

    def run(self) -> int:
        self._prepare()
        signal.signal(signal.SIGINT, self._on_signal)
        signal.signal(signal.SIGTERM, self._on_signal)
        if hasattr(signal, "SIGBREAK"):
            signal.signal(signal.SIGBREAK, self._on_signal)
        if self.watch_stdin:
            threading.Thread(target=self._stdin_loop, name="console", daemon=True).start()
        log.info("tracker started (session %s, PID %s). %s", self.session_id, os.getpid(),
                 "Type 'stop' or use the panel's Stop button to stop." if self.watch_stdin
                 else "Ctrl+C or 'ccu stop' to stop.")
        self._thread("poller", self._poller_loop)
        self._thread("crawler", self._crawler_loop)
        self._thread("sampler", self._sampler_loop)
        self._thread("scoring", self._scoring_loop)
        self._thread("maint", self._maintenance_loop)
        self._thread("history", self._history_loop)
        self._thread("rolimons", self._rolimons_loop)
        try:
            while not self.stop.wait(0.5):
                if self.cfg.stop_file.exists():
                    self.stop_reason = "stop command"
                    log.info("stop requested")
                    self.stop.set()
        except KeyboardInterrupt:
            self.stop_reason = "Ctrl+C"
            self.stop.set()
        return self.shutdown()

    def shutdown(self) -> int:
        self.stop.set()
        deadline = time.time() + 45
        for t in self.threads:
            t.join(max(0.1, deadline - time.time()))
        stuck = [t.name for t in self.threads if t.is_alive()]
        if stuck:
            log.warning("loops still busy after 45s: %s (their open writes roll back)", ", ".join(stuck))
        with db.tx(self.conn):
            self.conn.execute("UPDATE run_sessions SET ended_at = ?, end_reason = ? WHERE id = ?",
                              (db.now(), self.stop_reason, self.session_id))
            db.set_meta(self.conn, "tracker.heartbeat", {"ts": db.now(), "pid": None, "stopped": True})
        self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        try:
            maintenance.backup(self.cfg, reason="shutdown")
        except Exception:
            log.exception("shutdown backup failed")
        self.conn.close()
        for f in (self.cfg.pid_file, self.cfg.stop_file):
            try:
                f.unlink()
            except OSError:
                pass
        log.info("tracker stopped cleanly (%s)", self.stop_reason)
        return 0


def request_stop(cfg, wait: float = 90) -> bool:
    pid = running_pid(cfg)
    if not pid:
        return False
    cfg.stop_file.write_text(json.dumps({"ts": db.now()}))
    t_end = time.time() + wait
    while time.time() < t_end:
        if not pid_alive(pid):
            return True
        time.sleep(0.5)
    return False
