"""RoWatcher daily history: parsing, the daily budget, which games go first, the chart merge."""

import io
import threading
import time
import unittest
import urllib.error

from tests.helpers import TempDB
from ccutracker import db, history, server

DAY = 86400
TODAY = 20500 * DAY          # a fixed UTC midnight
NOW = TODAY + 15 * 3600


def csv_body(days: int, start_day: int, base: int = 1000) -> str:
    lines = ["date,playing_avg,playing_min,playing_max"]
    for i in range(days):
        d = time.strftime("%Y-%m-%d", time.gmtime(start_day + i * DAY))
        lines.append(f"{d},{base + i},{base // 2},{base * 2}")
    return "\n".join(lines) + "\n"


class FakeOpener:
    def __init__(self, replies):
        self.replies = list(replies)
        self.urls = []

    def __call__(self, req, timeout=None):
        self.urls.append(req.full_url)
        r = self.replies.pop(0)
        if isinstance(r, int):
            raise urllib.error.HTTPError(req.full_url, r, "x", {}, io.BytesIO(b""))
        if isinstance(r, Exception):
            raise r
        resp = io.BytesIO(r.encode("utf-8"))
        resp.__enter__ = lambda s=resp: s
        resp.__exit__ = lambda *a: False
        return resp


def add_game(conn, uid, playing):
    conn.execute("INSERT INTO games(universe_id, name, cur_playing, peak_24h, first_seen, last_seen, active) "
                 "VALUES (?,?,?,?,?,?,1)", (uid, f"G{uid}", playing, playing, NOW - 3600, NOW))


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.t = TempDB()
        self.t.cfg.raw["history"]["requests_per_day"] = 3
        self.clock = [NOW]
        self.imp = None

    def tearDown(self):
        self.t.close()

    def importer(self, replies):
        self.op = FakeOpener(replies)
        return history.HistoryImporter(self.t.cfg, self.t.conn, threading.Event(), opener=self.op,
                                       clock=lambda: self.clock[0])

    def test_parse_skips_today_and_bad_rows(self):
        body = csv_body(3, TODAY - 2 * DAY) + "garbage,row\n2026-01-01,5,9,3\n"
        rows = history.parse_csv(body, TODAY)
        self.assertEqual([r[0] for r in rows], [TODAY - 2 * DAY, TODAY - DAY])   # today's partial day dropped
        self.assertIsNone(history.parse_csv("day,ccu\n2026-01-01,5\n", TODAY))   # unknown header

    def test_fetch_stores_rows_and_asks_for_730_days(self):
        with db.tx(self.t.conn):
            add_game(self.t.conn, 7, 500)
        imp = self.importer([csv_body(200, TODAY - 200 * DAY)])
        self.assertEqual(imp.fetch_one(7), "ok")
        self.assertIn("/games/7/history.csv?days=730", self.op.urls[0])
        n, src = self.t.conn.execute("SELECT COUNT(*), MIN(source) FROM ext_daily WHERE universe_id = 7").fetchone()
        self.assertEqual((n, src), (200, "rowatcher"))
        self.assertIsNone(imp.next_game())   # fetched once, not again

    def test_queue_labelled_first_then_biggest(self):
        with db.tx(self.t.conn):
            add_game(self.t.conn, 1, 10)       # small but labelled
            add_game(self.t.conn, 2, 9000)
            add_game(self.t.conn, 3, 50)
            self.t.conn.execute("INSERT INTO research_evidence(kind, universe_id, source_url, claim, loaded_at) "
                                "VALUES ('real_game', 1, 'u', 'c', 0)")
        imp = self.importer([])
        self.assertEqual(imp.next_game(), 1)
        imp._record(1, "ok", [(TODAY - DAY, 1.0, 1, 1)])
        self.assertEqual(imp.next_game(), 2)
        self.t.cfg.raw["history"]["max_games"] = 1
        imp2 = self.importer([])
        imp2._record(2, "ok", [])
        self.assertIsNone(imp2.next_game())    # game 3 is outside the top 1

    def test_daily_budget_and_429_pause(self):
        with db.tx(self.t.conn):
            for uid in (1, 2, 3, 4):
                add_game(self.t.conn, uid, 100 * uid)
        imp = self.importer([404, OSError("down"), 429])
        self.assertEqual(imp.fetch_one(4), "not_found")
        self.assertEqual(imp.fetch_one(3), "error")
        self.assertTrue(imp.can_request())
        self.assertEqual(imp.fetch_one(2), "rate_limited")
        self.assertFalse(imp.can_request())                     # paused for the day
        self.assertIsNone(self.t.conn.execute("SELECT 1 FROM ext_imports WHERE universe_id = 2").fetchone())
        self.clock[0] = NOW + DAY                               # next UTC day
        self.assertTrue(imp.can_request())
        self.assertEqual(imp.next_game(), 2)                    # 429'd game wasn't marked done
        # an errored game is tried again after a day
        imp._record(2, "ok", []); imp._record(1, "ok", [])
        self.clock[0] = NOW + 2 * DAY
        self.assertEqual(imp.next_game(), 3)

    def test_budget_counts_every_request(self):
        with db.tx(self.t.conn):
            add_game(self.t.conn, 1, 100)
        imp = self.importer([csv_body(2, TODAY - 3 * DAY)] * 3)
        for _ in range(3):
            imp.fetch_one(1)
        self.assertFalse(imp.can_request())


class ChartMergeTests(unittest.TestCase):
    def test_history_goes_before_our_own_days_with_credit(self):
        with TempDB() as t:
            t.conn.close()
            t.conn = db.init_db(t.cfg.db_path)   # the dashboard opens the configured database
            now = int(time.time())
            today = now // DAY * DAY
            with db.tx(t.conn):
                add_game(t.conn, 9, 100)
                t.conn.execute("UPDATE games SET first_seen = ? WHERE universe_id = 9", (today - 5 * DAY,))
                for i in range(5, 0, -1):   # our own daily rows: the last 5 days
                    t.conn.execute("INSERT INTO ccu_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, n) "
                                   "VALUES (9, ?, 100, 50, 150, 96)", (today - i * DAY,))
                for i in range(200, 3, -1):  # RoWatcher: overlaps ours from day -5 to -4
                    t.conn.execute("INSERT INTO ext_daily VALUES (9, ?, 7, 5, 9, 'rowatcher')", (today - i * DAY,))
            app = server.App(t.cfg)
            d = app.game(9, {"range": ["1y"]})
            s = d["series"]
            self.assertEqual([h["title"] for h in d["history"]["sources"]], ["RoWatcher"])
            self.assertEqual(d["history"]["until"], today - 5 * DAY)
            self.assertIn("rowatcher.com/games/9", d["history"]["sources"][0]["url"])
            own_start = s["t"].index(today - 5 * DAY)
            self.assertEqual(own_start, 195)                   # days -200..-6 from RoWatcher
            self.assertTrue(all(v == 7 for v in s["playing"][:own_start]))
            self.assertTrue(all(v == 100 for v in s["playing"][own_start:]))   # ours win where both exist
            # "All" reaches back to the first RoWatcher day
            self.assertEqual(app.game(9, {"range": ["all"]})["series"]["t"][0], today - 200 * DAY)
            # Short ranges show only our own polls
            self.assertIsNone(app.game(9, {"range": ["24h"]})["history"])



def put_days(conn, table, uid, start_day, avgs, lo_frac=0.4, n=96):
    for i, a in enumerate(avgs):
        if table == "ccu_daily":
            conn.execute("INSERT OR REPLACE INTO ccu_daily(universe_id, day_ts, avg_playing, min_playing, max_playing, n) "
                         "VALUES (?,?,?,?,?,?)", (uid, start_day + i * DAY, a, int(a * lo_frac), int(a * 1.3), n))
        else:
            conn.execute("INSERT OR REPLACE INTO ext_daily VALUES (?,?,?,?,?, 'rowatcher')",
                         (uid, start_day + i * DAY, a, int(a * lo_frac), int(a * 1.3)))


class AgreementTests(unittest.TestCase):
    """RoWatcher is the second source: it counts 0.7 at best, less when it disagrees with us."""

    def check(self, ext_avgs, own_avgs=(1000,) * 6, own_n=96):
        with TempDB() as t:
            with db.tx(t.conn):
                put_days(t.conn, "ext_daily", 1, TODAY - 10 * DAY, ext_avgs)
                put_days(t.conn, "ccu_daily", 1, TODAY - 6 * DAY, own_avgs, n=own_n)
            return history.agreement(t.conn, 1)

    def test_matching_counts_secondary(self):
        a = self.check([1000] * 10)
        self.assertTrue(a["checked"])
        self.assertEqual((a["trust"], a["weight"]), (1.0, 0.7))

    def test_disagreeing_counts_less(self):
        mid = self.check([700] * 10)       # 30% apart: halfway between 10% and 50%
        self.assertAlmostEqual(mid["trust"], 0.6, places=2)
        far = self.check([300] * 10)       # 70% apart
        self.assertEqual(far["trust"], 0.2)
        self.assertAlmostEqual(far["weight"], 0.14, places=3)

    def test_unchecked_until_three_shared_days(self):
        a = self.check([1000] * 6, own_avgs=(1000, 1000))   # only 2 days overlap
        self.assertFalse(a["checked"])
        self.assertEqual(a["trust"], history.UNVERIFIED_TRUST)
        thin = self.check([300] * 10, own_n=5)              # our days too thin to judge by
        self.assertFalse(thin["checked"])

    def test_context_daily_prefers_our_days(self):
        from ccutracker.scoring.context import Context
        with TempDB() as t:
            with db.tx(t.conn):
                put_days(t.conn, "ext_daily", 1, TODAY - 10 * DAY, [500] * 10)
                put_days(t.conn, "ccu_daily", 1, TODAY - 6 * DAY, [1000] * 3 + [900] * 3)
                put_days(t.conn, "ccu_daily", 1, TODAY - 2 * DAY, [50], n=4)   # thin own day: RoWatcher's used
            ctx = Context(t.conn, t.cfg, now=NOW)
            d = {x[0]: x for x in ctx.daily(1)}
            w = ctx.history_weight(1)["rowatcher"]["weight"]
            self.assertEqual(d[TODAY - 10 * DAY][1:], (500, 200, 650, w, "rowatcher"))
            self.assertEqual(d[TODAY - 6 * DAY][4], 1.0)
            self.assertEqual(d[TODAY - 2 * DAY][1], 500)
            self.assertLess(w, 0.7)    # 500 vs 1000: they disagree, so RoWatcher counts less


class RefreshTests(unittest.TestCase):
    def test_refetch_after_two_weeks_with_short_window(self):
        with TempDB() as t:
            with db.tx(t.conn):
                add_game(t.conn, 5, 100)
            clock = [NOW]
            op = FakeOpener([csv_body(30, TODAY - 30 * DAY), csv_body(5, TODAY - 5 * DAY, base=2000)])
            imp = history.HistoryImporter(t.cfg, t.conn, threading.Event(), opener=op, clock=lambda: clock[0])
            imp.fetch_one(5)
            self.assertIsNone(imp.next_game())
            clock[0] = NOW + 15 * DAY
            self.assertEqual(imp.next_game(), 5)
            imp.fetch_one(5)
            self.assertIn("days=30", op.urls[1])                  # refresh asks for the recent weeks only
            n, rows = t.conn.execute("SELECT COUNT(*), (SELECT rows FROM ext_imports) FROM ext_daily").fetchone()
            self.assertEqual((n, rows), (30, 30))                # old days kept, recent ones replaced


class HistorySignalTests(unittest.TestCase):
    def run_signals(self, own=None, ext=None, start=TODAY - 60 * DAY, lo_frac=0.4):
        from ccutracker.scoring.context import Context
        from ccutracker.scoring.signals import history_cliff, history_flatness
        with TempDB() as t:
            with db.tx(t.conn):
                add_game(t.conn, 1, 5000)
                if ext:
                    put_days(t.conn, "ext_daily", 1, start, ext, lo_frac)
                if own:
                    put_days(t.conn, "ccu_daily", 1, start, own, lo_frac)
            ctx = Context(t.conn, t.cfg, now=NOW)
            return history_cliff.SIGNAL.compute(ctx).get(1), history_flatness.SIGNAL.compute(ctx).get(1)

    def test_back_above_floor_after_cliff_scores(self):
        avgs = [10000] * 30 + [3000] * 20 + [9000] * 10      # cliff, floor 3000, now 3x it
        cliff, _ = self.run_signals(own=avgs)
        self.assertGreater(cliff.score, 0.9)
        self.assertEqual(cliff.values["floor"], 3000)
        self.assertIn("Fell 70% overnight", cliff.detail)

    def test_at_the_floor_scores_zero(self):
        cliff, _ = self.run_signals(own=[10000] * 30 + [3000] * 30)
        self.assertEqual(cliff.score, 0.0)

    def test_end_of_a_one_day_event_is_not_a_cliff(self):
        avgs = ([3000] * 6 + [9000]) * 8 + [3000] * 4      # weekly one-day spikes
        cliff, _ = self.run_signals(own=avgs)
        self.assertEqual(cliff.values["cliffs"], 0)

    def test_quick_recovery_is_not_a_cliff(self):
        avgs = [10000] * 30 + [1000] + [10000] * 29          # a one-day outage
        cliff, _ = self.run_signals(own=avgs)
        self.assertEqual(cliff.values["cliffs"], 0)

    def test_rowatcher_cliff_counts_less_than_ours(self):
        avgs = [10000] * 30 + [3000] * 20 + [9000] * 10
        ours, _ = self.run_signals(own=avgs)
        theirs, _ = self.run_signals(ext=avgs)
        self.assertAlmostEqual(theirs.score, ours.score)
        self.assertLess(theirs.confidence, ours.confidence * 0.7)
        self.assertIn("RoWatcher", theirs.detail)

    def run_market(self, games, start=TODAY - 60 * DAY):
        """games: {uid: avgs}. Returns the cliff results for every game."""
        from ccutracker.scoring.context import Context
        from ccutracker.scoring.signals import history_cliff
        with TempDB() as t:
            with db.tx(t.conn):
                for uid, avgs in games.items():
                    add_game(t.conn, uid, 5000)
                    put_days(t.conn, "ccu_daily", uid, start, avgs)
            return history_cliff.SIGNAL.compute(Context(t.conn, t.cfg, now=NOW))

    def test_drop_the_whole_platform_shares_is_not_a_cliff(self):
        # The end of a holiday: every big game falls 55% together and stays there.
        holiday = [10000] * 30 + [4500] * 30
        res = self.run_market({uid: holiday for uid in range(1, 41)})
        self.assertEqual(res[1].values["cliffs"], 0)

    def test_one_game_falling_alone_is_still_a_cliff(self):
        games = {uid: [10000] * 30 + [8000] * 30 for uid in range(1, 41)}     # market -20%
        games[99] = [10000] * 30 + [2000] * 20 + [6000] * 10                     # this one -80%
        res = self.run_market(games)
        self.assertEqual(res[1].values["cliffs"], 0)
        self.assertEqual(res[99].values["cliffs"], 1)
        self.assertIn("while big games overall fell 20%", res[99].detail)

    def test_a_day_offline_is_not_a_cliff(self):
        # A takedown: 0 players for a week, then back. The lowest count is 0 on those days.
        cliff, _ = self.run_signals(own=[10000] * 30 + [0] * 7 + [10000] * 23, lo_frac=0.0)
        self.assertEqual(cliff.values["cliffs"], 0)

    def test_flat_days_read_afk(self):
        recent = TODAY - 30 * DAY                                     # the signal reads the last 30 days
        _, flat = self.run_signals(own=[5000] * 30, start=recent, lo_frac=1.17)   # low/high 0.9
        _, normal = self.run_signals(own=[5000] * 30, start=recent, lo_frac=0.4)  # ~0.31
        self.assertGreater(flat.score, 0.95)
        self.assertIn("low was 90% of its daily high", flat.detail)
        self.assertEqual(normal.score, 0.0)


if __name__ == "__main__":
    unittest.main()
