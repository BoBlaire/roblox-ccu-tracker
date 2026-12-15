"""Server mode ('ccu serve' under PufferPanel): host check, panel-managed controls, stops."""

import contextlib
import io
import sys
import time
import unittest
from unittest import mock

from tests.helpers import TempDB  # noqa: F401 - helpers also block network
from ccutracker import db, runtime, server


class HostCheckTests(unittest.TestCase):
    def setUp(self):
        self.t = TempDB()
        self.t.cfg.raw["gui"]["host"] = "100.64.0.5"
        self.t.cfg.raw["gui"]["allowed_hosts"] = ["myserver", "myserver.tail.ts.net"]
        self.app = server.App(self.t.cfg, managed=True)
        H = server.make_handler(self.app)
        self.h = H.__new__(H)

    def tearDown(self):
        self.t.close()

    def ok(self, host):
        self.h.headers = {"Host": host} if host is not None else {}
        return self.h._host_ok()

    def test_known_names_pass(self):
        for host in ("100.64.0.5:8787", "myserver:8787", "MyServer.tail.ts.net:8787", "localhost:8787",
                     "127.0.0.1", "[::1]:8787"):
            self.assertTrue(self.ok(host), host)

    def test_other_names_refused(self):
        for host in ("evil.example:8787", "evil.example", "", None, "myserver.evil.example"):
            self.assertFalse(self.ok(host), host)

    def test_managed_controls_point_to_panel(self):
        for act in ("start", "stop"):
            r = self.app.control(act)
            self.assertFalse(r["ok"])
            self.assertIn("PufferPanel", r["message"])


class GamesListTests(unittest.TestCase):
    def setUp(self):
        from tests.helpers import Scenario
        self.t = Scenario(hours=1)
        self.t.add_game(1, "Dead Rails", genre_l1="Adventure", genre_l2="Exploration", description="Ride the rails.",
                        cur_playing=10)
        self.t.add_game(2, "Unset", cur_playing=5)
        self.app = server.App(self.t.cfg, managed=True)
        self.app._local.conn = self.t.conn          # read the test database

    def tearDown(self):
        self.t.close()

    def test_subgenre_always_description_on_request(self):
        items = self.app.games({})["items"]
        self.assertEqual([(it["universe_id"], it["genre_l2"]) for it in items], [(1, "Exploration"), (2, None)])
        self.assertNotIn("description", items[0])
        items = self.app.games({"with": ["description"]})["items"]
        self.assertEqual([it["description"] for it in items], ["Ride the rails.", None])


class StopTests(unittest.TestCase):
    def setUp(self):
        self.t = TempDB()
        self.tr = runtime.Tracker(self.t.cfg, watch_stdin=True)
        self.tr.conn = self.t.conn

    def tearDown(self):
        self.t.close()

    def test_typed_stop_stops_cleanly(self):
        with mock.patch.object(sys, "stdin", io.StringIO("status\n\nSTOP\n")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.tr._stdin_loop()
        self.assertTrue(self.tr.stop.is_set())
        self.assertEqual(self.tr.stop_reason, "stop command (console)")
        self.assertIn("Commands:", out.getvalue())

    def test_closed_stdin_does_not_stop(self):
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            self.tr._stdin_loop()
        self.assertFalse(self.tr.stop.is_set())

    def test_sigterm_named(self):
        import signal
        with contextlib.redirect_stdout(io.StringIO()):
            self.tr._on_signal(signal.SIGTERM, None)
        self.assertTrue(self.tr.stop.is_set())
        self.assertEqual(self.tr.stop_reason, "stop signal")

    def test_stale_pid_detection(self):
        c, now = self.t.conn, int(time.time())
        self.assertFalse(self.tr._other_is_live())                    # nothing ever ran
        db.set_meta(c, "tracker.heartbeat", {"ts": now - 5, "pid": 1})
        self.assertTrue(self.tr._other_is_live())                     # fresh heartbeat
        db.set_meta(c, "tracker.heartbeat", {"ts": now - 600, "pid": 1})
        self.assertFalse(self.tr._other_is_live())                    # old heartbeat: stale
        c.execute("INSERT INTO run_sessions(started_at, pid, version) VALUES (?, 1, 'x')", (now - 10,))
        self.assertTrue(self.tr._other_is_live())                     # just started, no heartbeat yet
        db.set_meta(c, "tracker.heartbeat", {"ts": now, "pid": None, "stopped": True})
        c.execute("UPDATE run_sessions SET ended_at = ?", (now,))
        self.assertFalse(self.tr._other_is_live())                    # stopped cleanly


if __name__ == "__main__":
    unittest.main()
