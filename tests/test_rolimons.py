"""Rolimons history (used with permission): parsing the page, the once-each queue,
stopping on refusals, and how it sits next to RoWatcher's days."""

import json
import threading
import time
import unittest

from tests.helpers import TempDB
from tests.test_history import DAY, NOW, TODAY, FakeOpener, add_game, put_days
from ccutracker import db, history, rolimons, server


def page(points: list[tuple[int, int | None]]) -> str:
    """A cut-down Rolimons game page with its history block, in the shape read on 2026-12-13."""
    d = {"num_points": len(points), "timestamps": [t for t, _ in points], "players": [p for _, p in points],
         "avg_playtime": [None] * len(points), "visits": [1] * len(points)}
    return ('<html><script>var game_history = null;</script>'
            f'<script type="application/json" id="game_history_json">{json.dumps(d)}</script></html>')


def hourly(start_day: int, days: int, level: int = 1000) -> list[tuple[int, int]]:
    return [(start_day + h * 3600, level + h % 24) for h in range(days * 24)]


def label(conn, uid):
    conn.execute("INSERT INTO research_evidence(kind, universe_id, source_url, claim, loaded_at) "
                 "VALUES ('real_game', ?, 'u', 'c', 0)", (uid,))


class ParseTests(unittest.TestCase):
    def test_reads_the_history_block(self):
        ts, players = rolimons.parse_page(page([(TODAY, 5), (TODAY + 600, 7)]))
        self.assertEqual((ts, players), ([TODAY, TODAY + 600], [5, 7]))

    def test_unknown_shapes_are_none(self):
        self.assertIsNone(rolimons.parse_page("<html>no history here</html>"))
        broken = page([(TODAY, 5)]).replace('"players": [5]', '"players": [5, 6]')
        self.assertIsNone(rolimons.parse_page(broken))                         # lengths differ
        self.assertIsNone(rolimons.parse_page(page([]).replace('"timestamps"', '"times"')))

    def test_daily_rows_window_today_and_thin_days(self):
        pts = ([(TODAY - 200 * DAY + h * 21600, 99) for h in range(4)]          # outside 183 days
               + [(TODAY - 3 * DAY + h * 21600, p) for h, p in enumerate([10, 20, 30, 40])]   # 6-hourly
               + [(TODAY - 2 * DAY, 5), (TODAY - 2 * DAY + 3600, 6)]            # only 2 points: too thin
               + [(TODAY - DAY + h * 3600, None if h == 0 else 50) for h in range(24)]   # one gap
               + [(TODAY + 600, 1000)] * 5)                                     # today: not over yet
        rows = rolimons.daily_rows(*rolimons.parse_page(page(pts)), TODAY, 183)
        self.assertEqual(rows, [(TODAY - 3 * DAY, 25.0, 10, 40, 4), (TODAY - DAY, 50.0, 50, 50, 23)])


class ImporterTests(unittest.TestCase):
    def setUp(self):
        self.t = TempDB()
        self.clock = [NOW]

    def tearDown(self):
        self.t.close()

    def importer(self, replies, max_games=500):
        self.t.cfg.raw["rolimons"]["max_games"] = max_games
        self.op = FakeOpener(replies)
        return rolimons.RolimonsImporter(self.t.cfg, self.t.conn, threading.Event(), opener=self.op,
                                         clock=lambda: self.clock[0])

    def add(self, uid, playing, place=None):
        add_game(self.t.conn, uid, playing)
        self.t.conn.execute("UPDATE games SET root_place_id = ? WHERE universe_id = ?", (place or uid * 10, uid))

    def test_fetch_stores_six_months_by_place_id(self):
        with db.tx(self.t.conn):
            self.add(7, 500, place=142823291)
        imp = self.importer([page(hourly(TODAY - 300 * DAY, 301))])
        self.assertEqual(imp.fetch_one(*imp.next_game()), "ok")
        self.assertEqual(self.op.urls, ["https://www.rolimons.com/game/142823291"])
        n, first, last = self.t.conn.execute("SELECT COUNT(*), MIN(day_ts), MAX(day_ts) FROM roli_daily").fetchone()
        self.assertEqual((n, first, last), (183, TODAY - 183 * DAY, TODAY - DAY))
        self.assertIsNone(imp.next_game())          # once each

    def test_labelled_first_then_biggest_then_stop(self):
        with db.tx(self.t.conn):
            self.add(1, 10)
            self.add(2, 9000)
            self.add(3, 5000)
            self.add(4, 50)
            label(self.t.conn, 1)
        imp = self.importer([], max_games=2)
        self.assertEqual(imp.limit(), 3)            # 1 labelled + the 2 biggest
        order = []
        while (nxt := imp.next_game()) is not None:
            order.append(nxt[0])
            imp._record(nxt[0], "ok", [])
        self.assertEqual(order, [1, 2, 3])
        with db.tx(self.t.conn):                    # a new big game later doesn't stretch the import
            self.add(5, 99999)
        self.assertIsNone(imp.next_game())

    def test_refusal_stops_for_a_day(self):
        with db.tx(self.t.conn):
            self.add(1, 100)
        imp = self.importer([429])
        self.assertEqual(imp.fetch_one(1, 10), "refused")
        self.assertTrue(imp.blocked())
        self.assertIsNone(self.t.conn.execute("SELECT 1 FROM roli_imports").fetchone())   # not marked done
        self.clock[0] = NOW + DAY + 1
        self.assertFalse(imp.blocked())
        self.assertEqual(imp.next_game(), (1, 10))

    def test_not_found_error_and_no_place(self):
        with db.tx(self.t.conn):
            self.add(1, 300)
            self.add(2, 200)
            add_game(self.t.conn, 3, 100)           # no place id yet
        imp = self.importer([404, OSError("down")])
        self.assertEqual(imp.fetch_one(1, 10), "not_found")
        self.assertEqual(imp.fetch_one(2, 20), "error")
        self.assertEqual(imp.fetch_one(3, None), "no_place")
        self.assertEqual(len(self.op.urls), 2)      # no request without a place id
        self.assertIsNone(imp.next_game())          # error and no_place wait a day
        self.clock[0] = NOW + DAY + 1
        self.assertEqual(imp.next_game()[0], 2)

    def test_three_bad_pages_stop_the_run(self):
        class FastStop(threading.Event):
            def wait(self, timeout=None):
                return self.is_set()
        with db.tx(self.t.conn):
            for uid in (1, 2, 3, 4):
                self.add(uid, 100 * uid)
        self.t.cfg.raw["rolimons"]["max_games"] = 500
        op = FakeOpener(["<html>changed</html>"] * 4)
        imp = rolimons.RolimonsImporter(self.t.cfg, self.t.conn, FastStop(), opener=op, clock=lambda: NOW)
        imp.run()
        self.assertEqual(len(op.urls), 3)


class SourceMixTests(unittest.TestCase):
    def put_roli(self, conn, uid, start, avgs, lo_frac=0.4):
        for i, a in enumerate(avgs):
            conn.execute("INSERT INTO roli_daily VALUES (?,?,?,?,?,24)",
                         (uid, start + i * DAY, a, int(a * lo_frac), int(a * 1.3)))

    def test_better_agreeing_source_wins_shared_days(self):
        with TempDB() as t:
            with db.tx(t.conn):
                put_days(t.conn, "ccu_daily", 1, TODAY - 6 * DAY, [1000] * 6)
                put_days(t.conn, "ext_daily", 1, TODAY - 20 * DAY, [600] * 20)     # 40% off ours
                self.put_roli(t.conn, 1, TODAY - 30 * DAY, [980] * 30)             # 2% off
            days, agree = history.external_days(t.conn, 1)
            self.assertGreater(agree["rolimons"]["weight"], agree["rowatcher"]["weight"])
            self.assertEqual(days[TODAY - 10 * DAY][3], "rolimons")
            self.assertAlmostEqual(agree["rolimons"]["weight"], history.SECONDARY)

    def test_tie_goes_to_rowatcher_and_gaps_are_filled(self):
        with TempDB() as t:
            with db.tx(t.conn):
                put_days(t.conn, "ext_daily", 1, TODAY - 10 * DAY, [500] * 5)
                self.put_roli(t.conn, 1, TODAY - 12 * DAY, [500] * 10)
            days, _ = history.external_days(t.conn, 1)
            self.assertEqual(days[TODAY - 8 * DAY][3], "rowatcher")
            self.assertEqual(days[TODAY - 12 * DAY][3], "rolimons")
            self.assertEqual(days[TODAY - 4 * DAY][3], "rolimons")

    def run_cliff(self, rowatcher=None, roli=None, start=TODAY - 60 * DAY, split=0):
        from ccutracker.scoring.context import Context
        from ccutracker.scoring.signals import history_cliff
        with TempDB() as t:
            with db.tx(t.conn):
                add_game(t.conn, 1, 5000)
                if rowatcher:
                    put_days(t.conn, "ext_daily", 1, start, rowatcher)
                if roli:
                    self.put_roli(t.conn, 1, start + split * DAY, roli)
            return history_cliff.SIGNAL.compute(Context(t.conn, t.cfg, now=NOW)).get(1)

    def test_switching_sources_is_not_a_drop(self):
        cliff = self.run_cliff(rowatcher=[10000] * 30, roli=[3000] * 30, split=30)
        self.assertEqual(cliff.values["cliffs"], 0)

    def test_rolimons_drop_counts_and_is_credited(self):
        cliff = self.run_cliff(roli=[10000] * 30 + [3000] * 20 + [9000] * 10)
        self.assertEqual(cliff.values["cliffs"], 1)
        self.assertIn("Rolimons'", cliff.detail)

    def test_chart_credits_each_source_used(self):
        with TempDB() as t:
            t.conn.close()
            t.conn = db.init_db(t.cfg.db_path)
            now = int(time.time())
            today = now // DAY * DAY
            with db.tx(t.conn):
                add_game(t.conn, 9, 100)
                t.conn.execute("UPDATE games SET first_seen = ?, root_place_id = 90 WHERE universe_id = 9",
                               (today - 3 * DAY,))
                for i in range(3, 0, -1):
                    t.conn.execute("INSERT INTO ccu_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, n) "
                                   "VALUES (9, ?, 100, 50, 150, 96)", (today - i * DAY,))
                put_days(t.conn, "ext_daily", 9, today - 300 * DAY, [7] * 100)          # older RoWatcher
                self.put_roli(t.conn, 9, today - 150 * DAY, [8] * 147)                  # recent Rolimons
            d = server.App(t.cfg).game(9, {"range": ["all"]})
            srcs = {h["title"]: h for h in d["history"]["sources"]}
            self.assertEqual(set(srcs), {"RoWatcher", "Rolimons"})
            self.assertEqual(srcs["Rolimons"]["url"], "https://www.rolimons.com/game/90")
            self.assertEqual(srcs["Rolimons"]["license"], "used with permission")
            self.assertEqual((srcs["RoWatcher"]["days"], srcs["Rolimons"]["days"]), (100, 147))


if __name__ == "__main__":
    unittest.main()
