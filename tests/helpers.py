"""Shared test helpers and safety guards.

Importing this module (every test module does) installs two guards for the
whole test run:

* no network: socket connections and DNS lookups raise ``NetworkBlocked``;
* no real database: ``ccutracker.db.connect`` refuses any path inside the
  project's ``data/`` folder, where the running tracker keeps tracker.db.
"""

from __future__ import annotations

import copy
import os
import socket
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ccutracker import db  # noqa: E402
from ccutracker.config import DEFAULTS, Config  # noqa: E402

REAL_DATA_DIR = (ROOT / "data").resolve()


# -- guard 1: no network ---------------------------------------------------------
class NetworkBlocked(RuntimeError):
    pass


def _blocked(*_args, **_kwargs):
    raise NetworkBlocked("tests must not touch the network")


if not getattr(socket, "_ccu_tests_blocked", False):
    socket.socket.connect = _blocked
    socket.socket.connect_ex = _blocked
    socket.create_connection = _blocked
    socket.getaddrinfo = _blocked
    socket._ccu_tests_blocked = True


# -- guard 2: never the real database ---------------------------------------------
class RealDatabaseBlocked(RuntimeError):
    pass


_real_connect = db.connect


def _is_inside(path: Path, folder: Path) -> bool:
    try:
        Path(os.path.abspath(path)).resolve().relative_to(folder)
        return True
    except ValueError:
        return False


def _guarded_connect(path, readonly: bool = False):
    if _is_inside(Path(path), REAL_DATA_DIR):
        raise RealDatabaseBlocked(f"tests must not open {path}")
    return _real_connect(path, readonly)


if not getattr(db.connect, "_ccu_guard", False):
    _guarded_connect._ccu_guard = True
    db.connect = _guarded_connect


# -- config and a temporary database ------------------------------------------------
def make_config(root: str | Path) -> Config:
    """Built-in defaults, rooted in a temporary folder (data_dir = <root>/data)."""
    return Config(raw=copy.deepcopy(DEFAULTS), root=Path(root))


# A fixed "now": 18:00 UTC on a day, aligned to the 15-minute poll interval, so the
# last UTC day in a series has 18 hours of data.
NOW = 20500 * 86400 + 18 * 3600
INTERVAL = 900


class TempDB:
    """A fresh schema in a temporary folder; call close() (or use as a context manager)."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ccutest_", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        self.path = self.root / "data" / "test.db"
        assert not _is_inside(self.path, REAL_DATA_DIR)
        self.conn = db.init_db(self.path)
        self.cfg = make_config(self.root)

    def close(self):
        try:
            self.conn.close()
        finally:
            self.tmp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class Scenario(TempDB):
    """Builds games, complete poll cycles and CCU series for the signal tests."""

    def __init__(self, hours: float = 48, now: int = NOW, interval: int = INTERVAL):
        super().__init__()
        self.now = now
        self.interval = interval
        n = int(hours * 3600 / interval)
        # Oldest first, ending exactly at `now`.
        self.slots = [now - i * interval for i in range(n, -1, -1)]

    def add_cycles(self, slots=None):
        slots = self.slots if slots is None else slots
        with db.tx(self.conn):
            for s in slots:
                self.conn.execute(
                    "INSERT OR IGNORE INTO poll_cycles(slot_ts, started_at, finished_at, status, "
                    "games_expected, games_polled) VALUES (?, ?, ?, 'complete', 1, 1)", (s, s, s + 60))

    def add_game(self, uid: int, name: str = "", **fields):
        row = {"universe_id": uid, "name": name or f"Game {uid}", "first_seen": self.now - 30 * 86400,
               "last_seen": self.now, "active": 1, "max_players": 50}
        row.update(fields)
        cols = ",".join(row)
        qs = ",".join("?" * len(row))
        with db.tx(self.conn):
            self.conn.execute(f"INSERT INTO games({cols}) VALUES ({qs})", list(row.values()))

    def add_series(self, uid: int, playing, visits=None, favorites=None, up=None, down=None):
        """Each argument after uid is a function slot_ts -> value (or None to leave out)."""
        with db.tx(self.conn):
            for s in self.slots:
                self.conn.execute(
                    "INSERT INTO ccu_snapshots(universe_id, slot_ts, ts, playing, visits, favorites, "
                    "up_votes, down_votes) VALUES (?,?,?,?,?,?,?,?)",
                    (uid, s, s + 30, int(playing(s)),
                     None if visits is None else visits(s),
                     None if favorites is None else favorites(s),
                     None if up is None else up(s),
                     None if down is None else down(s)))

    def context(self, history_hours: int = 72):
        from ccutracker.scoring.context import Context
        return Context(self.conn, self.cfg, now=self.now, history_hours=history_hours)


def score_of(results: dict, uid: int) -> float:
    """A game a signal says nothing about counts as 0 (that is how the engine reads it)."""
    r = results.get(uid)
    return 0.0 if r is None else r.score
