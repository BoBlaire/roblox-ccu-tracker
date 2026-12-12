"""db.py and runtime.pid_alive: schema, transactions that survive a stop,
meta round trips and duplicate-proof snapshots. Temporary databases only."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

try:
    from . import helpers
except ImportError:
    import helpers

from ccutracker import db, poller, runtime


class GuardTests(unittest.TestCase):
    def test_real_database_is_refused(self):
        with self.assertRaises(helpers.RealDatabaseBlocked):
            db.connect(helpers.ROOT / "data" / "tracker.db")
        with self.assertRaises(helpers.RealDatabaseBlocked):
            db.init_db(helpers.ROOT / "data" / "anything_else.db")

    def test_network_is_blocked(self):
        import socket
        with self.assertRaises(helpers.NetworkBlocked):
            socket.create_connection(("example.invalid", 80))


class InitDbTests(unittest.TestCase):
    def setUp(self):
        self.t = helpers.TempDB()
        self.addCleanup(self.t.close)

    def test_creates_schema_and_version(self):
        tables = {r[0] for r in self.t.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        for name in ("meta", "games", "poll_cycles", "ccu_snapshots", "platform_estimates",
                     "signal_values", "game_scores", "calibration_runs", "research_evidence"):
            self.assertIn(name, tables)
        self.assertEqual(db.get_meta(self.t.conn, "schema_version"), db.SCHEMA_VERSION)
        self.assertTrue(self.t.path.exists())
        self.assertEqual(self.t.conn.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")

    def test_second_init_keeps_data(self):
        db.set_meta(self.t.conn, "keep", "me")
        conn2 = db.init_db(self.t.path)
        try:
            self.assertEqual(db.get_meta(conn2, "keep"), "me")
            self.assertEqual(db.get_meta(conn2, "schema_version"), db.SCHEMA_VERSION)
        finally:
            conn2.close()

    def test_creates_missing_parent_folders(self):
        p = self.t.root / "a" / "b" / "new.db"
        conn = db.init_db(p)
        conn.close()
        self.assertTrue(p.exists())


class ReadOnlyConnectTests(unittest.TestCase):
    def setUp(self):
        self.t = helpers.TempDB()
        self.addCleanup(self.t.close)

    def open_ro(self, path):
        conn = db.connect(path, readonly=True)
        self.addCleanup(conn.close)
        return conn

    def test_reads_but_cannot_write(self):
        db.set_meta(self.t.conn, "x", 1)
        ro = self.open_ro(self.t.path)
        self.assertEqual(db.get_meta(ro, "x"), 1)
        with self.assertRaises(sqlite3.OperationalError):
            db.set_meta(ro, "x", 2)

    def test_path_with_spaces_and_percent(self):
        for folder in ("with space", "100%done"):
            p = self.t.root / folder / "t.db"
            conn = db.init_db(p)
            db.set_meta(conn, "x", folder)
            conn.close()
            self.assertEqual(db.get_meta(self.open_ro(p), "x"), folder)

    # BUG (ccutracker/db.py:335): the read-only connection builds a SQLite URI as
    # f"file:{path.as_posix()}?mode=ro" without percent-encoding the path. A '#' in
    # any folder name starts the URI fragment, so the path is cut short and
    # '?mode=ro' is dropped: SQLite opens (and creates) a different, writable,
    # empty database (here a file named "c") and every query fails with
    # "no such table". '%xx' sequences in a path are decoded the same way. Fix:
    # use path.resolve().as_uri() + "?mode=ro", or urllib.parse.quote the path.
    def test_path_with_hash_opens_the_right_file_read_only(self):
        folder = self.t.root / "c#proj"
        conn = db.init_db(folder / "t.db")
        db.set_meta(conn, "x", 1)
        conn.close()
        before = set(os.listdir(self.t.root))
        try:
            ro = self.open_ro(folder / "t.db")
            value = db.get_meta(ro, "x")
        finally:
            stray = set(os.listdir(self.t.root)) - before
        self.assertEqual(stray, set())
        self.assertEqual(value, 1)


class TxTests(unittest.TestCase):
    def setUp(self):
        self.t = helpers.TempDB()
        self.addCleanup(self.t.close)
        self.conn = self.t.conn

    def count(self, conn=None):
        return (conn or self.conn).execute("SELECT COUNT(*) FROM meta WHERE key LIKE 't%'").fetchone()[0]

    def test_commits_on_success_and_other_connections_see_it(self):
        with db.tx(self.conn):
            db.set_meta(self.conn, "t1", 1)
            db.set_meta(self.conn, "t2", 2)
        self.assertFalse(self.conn.in_transaction)
        other = db.connect(self.t.path, readonly=True)
        try:
            self.assertEqual(self.count(other), 2)
        finally:
            other.close()

    def test_rolls_back_on_exception(self):
        with self.assertRaises(ValueError):
            with db.tx(self.conn):
                db.set_meta(self.conn, "t1", 1)
                raise ValueError("boom")
        self.assertEqual(self.count(), 0)
        self.assertFalse(self.conn.in_transaction)

    def test_rolls_back_on_keyboard_interrupt(self):
        with self.assertRaises(KeyboardInterrupt):
            with db.tx(self.conn):
                db.set_meta(self.conn, "t1", 1)
                db.set_meta(self.conn, "t2", 2)
                raise KeyboardInterrupt
        self.assertEqual(self.count(), 0)
        self.assertFalse(self.conn.in_transaction)

    def test_rolls_back_on_system_exit(self):
        with self.assertRaises(SystemExit):
            with db.tx(self.conn):
                db.set_meta(self.conn, "t1", 1)
                raise SystemExit(0)
        self.assertEqual(self.count(), 0)

    def test_connection_is_usable_after_a_rollback(self):
        with self.assertRaises(KeyboardInterrupt):
            with db.tx(self.conn):
                db.set_meta(self.conn, "t1", "lost")
                raise KeyboardInterrupt
        with db.tx(self.conn):
            db.set_meta(self.conn, "t2", "kept")
        self.assertIsNone(db.get_meta(self.conn, "t1"))
        self.assertEqual(db.get_meta(self.conn, "t2"), "kept")

    def test_other_writer_is_blocked_until_commit(self):
        """BEGIN IMMEDIATE takes the write lock at once (no half-applied interleaving)."""
        other = sqlite3.connect(self.t.path, timeout=0, isolation_level=None)
        try:
            with db.tx(self.conn):
                db.set_meta(self.conn, "t1", 1)
                with self.assertRaises(sqlite3.OperationalError):
                    other.execute("BEGIN IMMEDIATE")
            other.execute("BEGIN IMMEDIATE")
            other.execute("ROLLBACK")
        finally:
            other.close()


class MetaTests(unittest.TestCase):
    def setUp(self):
        self.t = helpers.TempDB()
        self.addCleanup(self.t.close)
        self.conn = self.t.conn

    def test_round_trip_of_json_values(self):
        for key, value in (("int", 42), ("float", 2.5), ("str", "hello"), ("list", [1, "a", None]),
                           ("dict", {"a": 1, "b": [2, 3]}), ("bool", True), ("none", None)):
            db.set_meta(self.conn, key, value)
            self.assertEqual(db.get_meta(self.conn, key, "DEFAULT"), value, msg=key)

    def test_missing_key_gives_default(self):
        self.assertIsNone(db.get_meta(self.conn, "nope"))
        self.assertEqual(db.get_meta(self.conn, "nope", 7), 7)

    def test_overwrite(self):
        db.set_meta(self.conn, "k", 1)
        db.set_meta(self.conn, "k", {"v": 2})
        self.assertEqual(db.get_meta(self.conn, "k"), {"v": 2})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM meta WHERE key = 'k'").fetchone()[0], 1)

    def test_non_json_value_comes_back_as_text(self):
        self.conn.execute("INSERT INTO meta(key, value) VALUES ('raw', 'not json {')")
        self.assertEqual(db.get_meta(self.conn, "raw"), "not json {")


class SnapshotDedupTests(unittest.TestCase):
    """The poller writes with INSERT OR IGNORE on (universe_id, slot_ts)."""

    def setUp(self):
        self.t = helpers.TempDB()
        self.addCleanup(self.t.close)
        self.conn = self.t.conn
        self.conn.execute("INSERT INTO games(universe_id, name, first_seen, last_seen) VALUES (1, 'A', 0, 0)")
        self.conn.execute("INSERT INTO games(universe_id, name, first_seen, last_seen) VALUES (2, 'B', 0, 0)")

    @staticmethod
    def item(uid, playing):
        return {"universe_id": uid, "playing": playing, "visits": 1000 + playing, "favorites": 5,
                "max_players": 20, "updated": None, "created": None, "name": None, "root_place_id": None,
                "creator_name": None, "creator_type": None, "creator_id": None, "genre": None,
                "genre_l1": None, "genre_l2": None}

    def store(self, slot, items, prev=None, batch=None):
        fake = SimpleNamespace(conn=self.conn)
        batch = batch if batch is not None else [i["universe_id"] for i in items]
        with db.tx(self.conn):
            poller.Poller._store(fake, slot, slot + 5, batch, items, prev or {})

    def rows(self):
        return self.conn.execute("SELECT universe_id, slot_ts, playing FROM ccu_snapshots "
                                 "ORDER BY universe_id, slot_ts").fetchall()

    def test_same_slot_twice_is_not_duplicated(self):
        self.store(900, [self.item(1, 100)])
        self.store(900, [self.item(1, 150)])  # e.g. a restart inside the slot
        self.assertEqual([tuple(r) for r in self.rows()], [(1, 900, 100)])
        # The games row still gets the latest reading.
        self.assertEqual(self.conn.execute("SELECT cur_playing FROM games WHERE universe_id = 1").fetchone()[0], 150)

    def test_raw_insert_or_ignore_sql(self):
        sql = ("INSERT OR IGNORE INTO ccu_snapshots(universe_id, slot_ts, ts, playing, visits, "
               "favorites, max_players) VALUES (?, ?, ?, ?, ?, ?, ?)")
        for _ in range(3):
            self.conn.execute(sql, (2, 1800, 1801, 7, None, None, None))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ccu_snapshots").fetchone()[0], 1)
        with self.assertRaises(sqlite3.IntegrityError):  # the primary key is what makes it safe
            self.conn.execute("INSERT INTO ccu_snapshots(universe_id, slot_ts, ts, playing) VALUES (2, 1800, 1, 1)")

    def test_different_slots_and_games_are_kept(self):
        self.store(900, [self.item(1, 10), self.item(2, 20)])
        self.store(1800, [self.item(1, 11), self.item(2, 21)])
        self.assertEqual(len(self.rows()), 4)

    def test_zero_after_zero_is_skipped_but_zero_after_players_is_kept(self):
        self.store(900, [self.item(1, 0), self.item(2, 0)], prev={1: 0, 2: 30})
        self.assertEqual([tuple(r) for r in self.rows()], [(2, 900, 0)])

    def test_missing_games_count_toward_deactivation(self):
        for i in range(5):
            self.store(900 * (i + 1), [self.item(1, 10)], batch=[1, 2])
        active, missing = self.conn.execute(
            "SELECT active, missing_count FROM games WHERE universe_id = 2").fetchone()
        self.assertEqual((active, missing), (0, 5))

    def test_stop_mid_batch_leaves_no_partial_batch(self):
        class Boom(KeyboardInterrupt):
            pass

        items = [self.item(1, 10), self.item(2, 20)]
        fake = SimpleNamespace(conn=self.conn)
        real_execute = self.conn.execute
        calls = {"n": 0}

        class Proxy:
            def execute(self, *a):
                calls["n"] += 1
                if calls["n"] == 3:  # after game 1's two statements
                    raise Boom()
                return real_execute(*a)

        fake.conn = Proxy()
        with self.assertRaises(KeyboardInterrupt):
            with db.tx(self.conn):
                poller.Poller._store(fake, 900, 905, [1, 2], items, {})
        self.assertEqual(self.rows(), [])


class AddAlertTests(unittest.TestCase):
    def test_dedupe_key(self):
        with helpers.TempDB() as t:
            self.assertTrue(db.add_alert(t.conn, "k", "info", "first", dedupe_key="x"))
            self.assertFalse(db.add_alert(t.conn, "k", "info", "again", dedupe_key="x"))
            self.assertEqual(t.conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0], 1)


class PidAliveTests(unittest.TestCase):
    def test_own_process_is_alive(self):
        self.assertTrue(runtime.pid_alive(os.getpid()))

    def test_non_positive_pid_is_not_alive(self):
        self.assertFalse(runtime.pid_alive(0))
        self.assertFalse(runtime.pid_alive(-1))

    def test_finished_child_is_not_alive(self):
        child = subprocess.Popen([sys.executable, "-c", "pass"])
        child.wait(timeout=30)
        self.assertFalse(runtime.pid_alive(child.pid))

    def test_absurd_pid_is_not_alive(self):
        self.assertFalse(runtime.pid_alive(2 ** 31 - 4))

    def test_running_child_is_alive(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            self.assertTrue(runtime.pid_alive(child.pid))
        finally:
            child.kill()
            child.wait(timeout=30)


if __name__ == "__main__":
    unittest.main()
