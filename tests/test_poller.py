"""Which games a poll slot covers (quiet games every Nth slot), and carrying their values."""

import threading
import unittest

from tests.helpers import INTERVAL, NOW, TempDB  # noqa: F401 - helpers also block network
from ccutracker import poller


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.t = TempDB()
        c = self.t.conn
        # 1, 3: busy now; 2: quiet now but peaked at 25 today; 4: empty now but peaked at 40;
        # 5: never polled; 10-29: quiet (under 20 now and all day); 30: inactive.
        rows = [(1, 50, 60), (2, 3, 25), (3, 900, 900), (4, 0, 40), (5, None, None)]
        rows += [(u, u % 3 * 5, u % 3 * 6) for u in range(10, 30)]  # 0..10 now, peaks under 20
        for uid, cur, peak in rows:
            c.execute("INSERT INTO games(universe_id, name, active, cur_playing, peak_24h, first_seen, last_seen) VALUES (?,?,1,?,?,0,0)",
                      (uid, f"g{uid}", cur, peak))
        c.execute("INSERT INTO games(universe_id, name, active, cur_playing, first_seen, last_seen) VALUES (30, 'gone', 0, 0, 0, 0)")
        self.p = poller.Poller(self.t.cfg, c, client=None, stop=threading.Event())

    def tearDown(self):
        self.t.close()

    def selected(self, slot):
        where, args = self.p._selection(slot)
        return {r[0] for r in self.t.conn.execute(f"SELECT universe_id FROM games WHERE {where}", args)}

    def test_active_and_unpolled_games_every_slot(self):
        for k in range(8):
            sel = self.selected(NOW + k * INTERVAL)
            self.assertTrue({1, 2, 3, 4, 5} <= sel)
            self.assertNotIn(30, sel)

    def test_quiet_games_covered_once_per_n_slots(self):
        n = self.t.cfg.get("poller", "quiet_every_n_cycles")
        small = {u for u in range(10, 30) if u % 3}
        seen = [self.selected(NOW + k * INTERVAL) & small for k in range(n)]
        self.assertEqual(set().union(*seen), small)
        self.assertEqual(sum(len(x) for x in seen), len(small))  # each exactly once

    def test_budget_raises_the_cutoff(self):
        # Sizes: 3=900, 1=60, 4=40, 2=25; 10-29: 6 empty, 14 small (6 or 12); 5 is new.
        # Budget 8: new 1 + empty 6/16 + busy b + (18 - b)/4 <= 8  ->  b = 2, cutoff 41.
        self.t.cfg.raw["poller"]["poll_budget"] = 8
        self.assertEqual(self.p.busy_cutoff(NOW), 41)
        for k in range(4):
            slot = NOW + k * INTERVAL
            sel = self.selected(slot)
            self.assertTrue({1, 3, 5} <= sel)
            i = slot // INTERVAL
            self.assertEqual(4 in sel, 4 % 4 == i % 4)
            self.assertEqual(2 in sel, 2 % 4 == i % 4)
            self.assertLessEqual(len(sel), 9)

    def test_cutoff_fixed_within_a_slot(self):
        self.t.cfg.raw["poller"]["poll_budget"] = 8
        first = self.p.busy_cutoff(NOW)
        self.t.conn.execute("UPDATE games SET cur_playing = 5000 WHERE universe_id = 2")
        self.assertEqual(self.p.busy_cutoff(NOW), first)          # same slot: unchanged
        self.assertNotEqual(self.p.busy_cutoff(NOW + INTERVAL), first)  # next slot: recomputed

    def test_empty_games_every_16th_slot(self):
        empty = {u for u in range(10, 30) if u % 3 == 0}
        seen = [self.selected(NOW + k * INTERVAL) & empty for k in range(16)]
        self.assertEqual(set().union(*seen), empty)
        self.assertEqual(sum(len(x) for x in seen), len(empty))

    def test_small_list_keeps_quiet_ccu_floor(self):
        self.assertEqual(self.p.busy_cutoff(NOW), 20)

    def test_n_of_one_polls_everything(self):
        self.t.cfg.raw["poller"]["quiet_every_n_cycles"] = 1
        self.t.cfg.raw["poller"]["empty_every_n_cycles"] = 1
        self.assertEqual(self.selected(NOW), {1, 2, 3, 4, 5, *range(10, 30)})



class CarryForwardTests(unittest.TestCase):
    """Quiet games skip slots; their last value must still count."""

    def setUp(self):
        self.t = TempDB()

    def tearDown(self):
        self.t.close()

    def _game(self, uid, cur, cur_slot):
        self.t.conn.execute("INSERT INTO games(universe_id, name, active, cur_playing, cur_slot, first_seen, last_seen) "
                            "VALUES (?,?,1,?,?,0,0)", (uid, f"g{uid}", cur, cur_slot))

    def test_platform_total_counts_recent_quiet_games(self):
        from ccutracker.estimate import compute_platform
        c, S = self.t.conn, NOW
        c.execute("INSERT INTO poll_cycles(slot_ts, started_at, status) VALUES (?, ?, 'complete')", (S, S))
        for r in range(1, 401):  # a power-law head, all polled this slot
            self._game(r, int(100000 * r ** -1.2) + 1, S)
            c.execute("INSERT INTO ccu_snapshots(universe_id, slot_ts, ts, playing) VALUES (?,?,?,?)",
                      (r, S, S, int(100000 * r ** -1.2) + 1))
        base = sum(int(100000 * r ** -1.2) + 1 for r in range(1, 401))
        self._game(1001, 7, S - INTERVAL)        # quiet, polled last slot: counted
        self._game(1002, 9, S - 3 * INTERVAL)    # quiet, 3 slots ago: counted
        self._game(1003, 11, S - 4 * INTERVAL)   # too old: not counted
        self._game(1004, 0, S - INTERVAL)        # empty: adds nothing
        compute_platform(c, self.t.cfg, S)
        counted = c.execute("SELECT counted FROM platform_estimates WHERE slot_ts = ?", (S,)).fetchone()[0]
        self.assertEqual(counted, base + 7 + 9)


    def test_series_carries_last_value_up_to_three_slots(self):
        from ccutracker.scoring.context import Context
        c = self.t.conn
        slots = [NOW - (9 - i) * INTERVAL for i in range(10)]
        for sl in slots:
            c.execute("INSERT INTO poll_cycles(slot_ts, started_at, status) VALUES (?, ?, 'complete')", (sl, sl))
        self._game(1, 0, slots[-1])
        for i, v in ((0, 10), (2, 30), (8, 0)):  # value 30 then 5 missing slots, then a stored 0
            c.execute("INSERT INTO ccu_snapshots(universe_id, slot_ts, ts, playing) VALUES (?,?,?,?)",
                      (1, slots[i], slots[i], v))
        got = Context(c, self.t.cfg, now=NOW).series(1).playing
        self.assertEqual(list(got), [10, 10, 30, 30, 30, 30, 0, 0, 0, 0])

if __name__ == "__main__":
    unittest.main()


class FakeClient:
    """Records the order of CCU and votes calls; optionally fails one votes batch."""

    def __init__(self, fail_votes_batch: int | None = None):
        self.calls = []
        self.fail_votes_batch = fail_votes_batch
        self.n_votes = 0

    def games(self, batch):
        self.calls.append(("games", list(batch)))
        return [{"universe_id": u, "playing": 100 + u % 7, "visits": 1000, "favorites": 10, "max_players": 20,
                 "updated": None, "created": None, "name": f"g{u}", "root_place_id": None, "creator_name": None,
                 "creator_type": None, "creator_id": None, "genre": None, "genre_l1": None, "genre_l2": None}
                for u in batch]

    def votes(self, batch):
        self.n_votes += 1
        self.calls.append(("votes", list(batch)))
        if self.n_votes == self.fail_votes_batch:
            from ccutracker.api import ApiError
            raise ApiError("votes", "boom")
        return [{"universe_id": u, "up": u * 2, "down": u} for u in batch]


class SpreadVotesTests(unittest.TestCase):
    """v7: each round fetches likes/dislikes for a quarter of the games, interleaved with the
    CCU batches, so the hourly round no longer runs ~30 minutes."""

    def setUp(self):
        self.t = TempDB()
        c = self.t.conn
        for uid in range(1, 2001):   # all busy: polled every slot
            c.execute("INSERT INTO games(universe_id, name, active, cur_playing, peak_24h, first_seen, last_seen) "
                      "VALUES (?,?,1,500,500,0,0)", (uid, f"g{uid}"))
        c.execute("INSERT INTO games(universe_id, name, active, cur_playing, first_seen, last_seen) "
                  "VALUES (5000, 'empty', 1, 0, 0, 0)")
        c.execute("INSERT INTO games(universe_id, name, active, cur_playing, first_seen, last_seen) "
                  "VALUES (5004, 'gone', 0, 500, 0, 0)")
        c.commit()
        self.slot = (NOW // INTERVAL) * INTERVAL

    def tearDown(self):
        self.t.close()

    def poller(self, client):
        return poller.Poller(self.t.cfg, self.t.conn, client=client, stop=threading.Event())

    def test_each_game_once_per_n_slots(self):
        p = self.poller(None)
        n = self.t.cfg.get("poller", "votes_every_n_cycles")
        seen = [p.vote_ids(self.slot + k * INTERVAL) for k in range(n)]
        flat = [u for s in seen for u in s]
        self.assertEqual(sorted(flat), list(range(1, 2001)))   # once each; no empty or inactive games
        self.assertTrue(all(400 <= len(s) <= 600 for s in seen), msg=[len(s) for s in seen])
        self.assertEqual(p.vote_ids(self.slot), p.vote_ids(self.slot + n * INTERVAL))   # same group an hour later

    def test_votes_are_interleaved_and_stored(self):
        client = FakeClient()
        p = self.poller(client)
        self.assertEqual(p.run_cycle(self.slot), "complete")
        kinds = [k for k, _ in client.calls]
        votes_at = [i for i, k in enumerate(kinds) if k == "votes"]
        last_games = max(i for i, k in enumerate(kinds) if k == "games")
        self.assertEqual(len(votes_at), 5)                        # ~500 games / 100
        self.assertLess(votes_at[-2], last_games)                 # spread through the round, not all at the end
        polled = set()
        for kind, batch in client.calls:
            if kind == "games":
                polled |= set(batch)
            else:
                self.assertTrue(set(batch) <= polled)             # only after their CCU rows exist
        voted = sorted(u for k, b in client.calls if k == "votes" for u in b)
        self.assertEqual(len(voted), len(set(voted)))
        rows = dict(self.t.conn.execute("SELECT universe_id, up_votes FROM ccu_snapshots WHERE slot_ts = ? "
                                        "AND up_votes IS NOT NULL", (self.slot,)).fetchall())
        self.assertEqual(sorted(rows), voted)
        self.assertEqual(rows[voted[0]], voted[0] * 2)
        up = self.t.conn.execute("SELECT up_votes FROM games WHERE universe_id = ?", (voted[-1],)).fetchone()[0]
        self.assertEqual(up, voted[-1] * 2)
        self.assertEqual(self.t.conn.execute("SELECT votes_included FROM poll_cycles WHERE slot_ts = ?",
                                             (self.slot,)).fetchone()[0], 1)

    def test_a_failed_votes_batch_is_skipped(self):
        client = FakeClient(fail_votes_batch=2)
        p = self.poller(client)
        self.assertEqual(p.run_cycle(self.slot), "complete")
        n_voted = self.t.conn.execute("SELECT COUNT(*) FROM ccu_snapshots WHERE slot_ts = ? AND up_votes IS NOT NULL",
                                      (self.slot,)).fetchone()[0]
        asked = sum(len(b) for k, b in client.calls if k == "votes")
        self.assertEqual(n_voted, asked - 100)

    def test_resume_skips_votes_already_done(self):
        from ccutracker import db
        p = self.poller(FakeClient())
        voted = p.vote_ids(self.slot)
        p._begin(self.slot)
        db.set_meta(self.t.conn, "poller.progress", {"slot": self.slot, "after_id": 0, "polled": 0,
                                                    "failed_batches": 0, "batches": 0, "votes_after": voted[249]})
        self.t.conn.commit()
        client = FakeClient()
        p = self.poller(client)
        p.run_cycle(self.slot)
        asked = [u for k, b in client.calls if k == "votes" for u in b]
        self.assertEqual(asked, voted[250:])
