"""The nine signal plugins, each on a temporary database with one clearly
suspicious and one clearly normal game, plus the plugin loader and a scoring
run end to end. Real Context objects over temporary SQLite files."""

from __future__ import annotations

import math
import unittest
from datetime import datetime, timezone

try:
    from . import helpers
except ImportError:
    import helpers

from ccutracker.scoring import engine
from ccutracker.scoring.base import Signal, SignalResult, clean_counter
from ccutracker.scoring.signals import load_signals
from ccutracker.scoring.signals import (afk_design, co_movement, diurnal_flatness, engagement_ratio,
                                        server_pattern, spike_small_new, step_jumps, visits_rate, vote_gap)

NOW = helpers.NOW
SUS, NORMAL = 101, 202


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00", "Z")


class SignalTestCase(unittest.TestCase):
    hours = 48

    def setUp(self):
        self.sc = helpers.Scenario(hours=self.hours)
        self.addCleanup(self.sc.close)
        self.sc.add_cycles()

    def check(self, results: dict, sus=SUS, normal=NORMAL):
        """Scores and confidences in [0, 1]; the suspicious game above the normal one."""
        self.assertIsInstance(results, dict)
        for uid, r in results.items():
            self.assertIsInstance(r, SignalResult)
            self.assertTrue(0.0 <= r.score <= 1.0, msg=(uid, r))
            self.assertTrue(0.0 <= r.confidence <= 1.0, msg=(uid, r))
            self.assertIsInstance(r.detail, str)
            self.assertTrue(r.detail)
        self.assertIn(sus, results)
        self.assertGreater(helpers.score_of(results, sus), helpers.score_of(results, normal))


class LoaderTests(unittest.TestCase):
    EXPECTED = {"afk_design", "co_movement", "diurnal_flatness", "engagement_ratio", "server_pattern",
                "spike_small_new", "step_jumps", "visits_rate", "vote_gap", "history_cliff", "history_flatness"}

    def test_loads_all_eleven(self):
        signals = load_signals()
        self.assertEqual(len(signals), 11)
        self.assertEqual({s.name for s in signals}, self.EXPECTED)

    def test_plugins_are_well_formed(self):
        for s in load_signals():
            self.assertIsInstance(s, Signal)
            self.assertIn(s.label, ("bot", "afk"))
            self.assertTrue(s.title and s.description)
            self.assertIsInstance(s.prior_bot, (int, float))
            self.assertIsInstance(s.prior_afk, (int, float))
            self.assertIsNot(type(s).compute, Signal.compute)

    def test_empty_database_gives_no_errors(self):
        with helpers.Scenario(hours=1) as sc:
            ctx = sc.context()
            for s in load_signals():
                self.assertEqual(s.compute(ctx), {}, msg=s.name)


class AfkDesignTests(SignalTestCase):
    def test_afk_named_game_scores_above_a_normal_game(self):
        self.sc.add_game(SUS, "AFK For UGC", cur_playing=5000, afk_by_name=2)
        self.sc.add_game(NORMAL, "Sword Fighting Arena", cur_playing=5000, description="Fight with swords.")
        res = afk_design.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertEqual(res[SUS].score, 1.0)
        self.assertNotIn(NORMAL, res)  # nothing to say about it: read as 0

    def test_levels(self):
        self.sc.add_game(1, "Pet Paradise", cur_playing=500, afk_by_name=1)
        self.sc.add_game(2, "Idle Miner", cur_playing=500)
        self.sc.add_game(3, "Castle Tour", cur_playing=500, description="Stay AFK to earn coins")
        self.sc.add_game(4, "Tiny Game", cur_playing=10, afk_by_name=2)  # below min_ccu: not scored
        res = afk_design.SIGNAL.compute(self.sc.context())
        self.assertEqual(res[1].score, 0.7)
        self.assertEqual(res[2].score, 0.5)
        self.assertEqual(res[3].score, 0.4)
        self.assertNotIn(4, res)


class CoMovementTests(SignalTestCase):
    def setUp(self):
        super().setUp()
        self.x = NOW - 10 * 3600  # the slot where the crowd moves
        self.sc.add_game(SUS, "Losing Game", cur_playing=0, peak_24h=1500)
        self.sc.add_series(SUS, lambda s: 1500 if s < self.x else 0)
        self.sc.add_game(NORMAL, "Steady Game", cur_playing=800)
        self.sc.add_series(NORMAL, lambda s: 800 + (s // 900) % 7)

    def test_crowd_leaving_one_game_and_arriving_in_another(self):
        self.sc.add_game(303, "Gaining Game", cur_playing=1450)
        self.sc.add_series(303, lambda s: 1450 if s >= self.x else 0)
        res = co_movement.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.check(res, sus=303)
        self.assertEqual(res[NORMAL].score, 0.0)
        self.assertEqual(res[SUS].values["pairs"][0]["other"], 303)

    def test_arrival_one_poll_later_still_matches(self):
        self.sc.add_game(303, "Gaining Game", cur_playing=1500)
        self.sc.add_series(303, lambda s: 1500 if s >= self.x + 900 else 0)
        res = co_movement.SIGNAL.compute(self.sc.context())
        self.check(res)

    def test_mismatched_sizes_do_not_match(self):
        self.sc.add_game(303, "Gaining Game", cur_playing=6000)
        self.sc.add_series(303, lambda s: 6000 if s >= self.x else 0)  # 4x the drop
        res = co_movement.SIGNAL.compute(self.sc.context())
        self.assertEqual(res[SUS].score, 0.0)


class DiurnalFlatnessTests(SignalTestCase):
    def test_flat_curve_scores_above_a_wavy_one(self):
        self.sc.add_game(SUS, "Flat Game", cur_playing=1000)
        self.sc.add_series(SUS, lambda s: 1000 + (s // 900) % 5 * 2)
        self.sc.add_game(NORMAL, "Wavy Game", cur_playing=1000)
        self.sc.add_series(NORMAL, lambda s: 1000 + 600 * math.sin(2 * math.pi * s / 86400))
        res = diurnal_flatness.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertGreaterEqual(res[SUS].score, 0.85)  # under 15% swing: floor of 0.85
        self.assertLess(res[NORMAL].score, 0.5)

    def test_needs_24h_of_complete_cycles(self):
        with helpers.Scenario(hours=10) as sc:
            sc.add_cycles()
            sc.add_game(SUS, "Flat Game", cur_playing=1000)
            sc.add_series(SUS, lambda s: 1000)
            self.assertEqual(diurnal_flatness.SIGNAL.compute(sc.context()), {})


class EngagementRatioTests(SignalTestCase):
    def test_few_favorites_per_player_scores_above_many(self):
        self.sc.add_game(SUS, "Hollow Game", cur_playing=1000, favorites=200, up_votes=300)
        self.sc.add_game(NORMAL, "Loved Game", cur_playing=1000, favorites=150_000, up_votes=50_000)
        self.sc.add_game(3, "No votes yet", cur_playing=1000, favorites=10)  # up_votes NULL: skipped
        res = engagement_ratio.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertNotIn(3, res)


class ServerPatternTests(SignalTestCase):
    def add_sample(self, uid, full, ping_mean, ping_std, fps_mean, fps_std, ts=None, servers=100):
        self.sc.conn.execute(
            "INSERT INTO server_samples(ts, universe_id, place_id, pages, servers_seen, players_seen, "
            "full_share, ping_mean, ping_std, fps_mean, fps_std, modal_count_share) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (ts or NOW - 3600, uid, uid * 10, 1, servers, servers * 10, full, ping_mean, ping_std,
             fps_mean, fps_std, 0.5))

    def test_full_uniform_servers_score_above_varied_ones(self):
        self.add_sample(SUS, 0.97, 80, 1, 60, 0.1)
        self.add_sample(NORMAL, 0.20, 120, 60, 50, 10)
        self.add_sample(3, 0.50, 100, 30, 55, 5)
        self.add_sample(4, 0.60, 100, 25, 55, 4)
        self.add_sample(5, 0.40, 100, 35, 55, 6)
        self.add_sample(6, 0.99, 50, 0.1, 60, 0.01, ts=NOW - 10 * 3600)  # too old
        self.add_sample(7, 0.99, 50, 0.1, 60, 0.01, servers=10)  # too few servers
        res = server_pattern.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertEqual(max(res, key=lambda u: res[u].score), SUS)
        self.assertNotIn(6, res)
        self.assertNotIn(7, res)

    def test_needs_five_sampled_games(self):
        for uid in range(1, 5):
            self.add_sample(uid, 0.5, 100, 10, 60, 1)
        self.assertEqual(server_pattern.SIGNAL.compute(self.sc.context()), {})


class SpikeSmallNewTests(SignalTestCase):
    def spike(self, s, peak_slot):
        if s == peak_slot:
            return 3000
        return 30 if s > peak_slot else 20

    def test_raid_spike_in_a_small_new_game_scores_above_a_big_steady_game(self):
        peak_slot = NOW - 5 * 3600
        self.sc.add_game(SUS, "New Obby", cur_playing=30, peak_24h=3000, created=iso(NOW - 10 * 86400))
        self.sc.add_series(SUS, lambda s: self.spike(s, peak_slot))
        self.sc.add_game(NORMAL, "Established Hit", cur_playing=5000, created=iso(NOW - 3 * 365 * 86400))
        self.sc.add_series(NORMAL, lambda s: 5000 + (s // 900) % 9 * 10)
        res = spike_small_new.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertEqual(res[SUS].score, 1.0)
        self.assertTrue(res[SUS].values["cliff"])
        self.assertEqual(res[NORMAL].score, 0.0)

    def test_spike_right_after_an_update_counts_half(self):
        peak_slot = NOW - 5 * 3600
        for uid, updated in ((1, None), (2, iso(peak_slot - 3600))):
            self.sc.add_game(uid, f"Game {uid}", cur_playing=30, peak_24h=3000, updated=updated,
                             created=iso(NOW - 400 * 86400))
            self.sc.add_series(uid, lambda s: self.spike(s, peak_slot))
        res = spike_small_new.SIGNAL.compute(self.sc.context())
        self.assertTrue(res[2].values["after_update"])
        self.assertAlmostEqual(res[2].score, res[1].score * 0.5)

    def test_small_rise_is_not_a_spike(self):
        self.sc.add_game(1, "Small Game", cur_playing=120, peak_24h=160)
        self.sc.add_series(1, lambda s: 160 if s >= NOW - 3 * 3600 else 40)  # 4x
        res = spike_small_new.SIGNAL.compute(self.sc.context())
        self.assertEqual(res[1].score, 0.0)


class StepJumpsTests(SignalTestCase):
    def test_whole_server_blocks_score_above_a_smooth_curve(self):
        up_at, down_at = NOW - 30 * 3600, NOW - 10 * 3600
        self.sc.add_game(SUS, "Blocky Game", cur_playing=1000, max_players=50)
        self.sc.add_series(SUS, lambda s: 3000 if up_at <= s < down_at else 1000)  # +-2000 = 40 servers
        self.sc.add_game(NORMAL, "Smooth Game", cur_playing=1000, max_players=50)
        self.sc.add_series(NORMAL, lambda s: 1000 + 500 * math.sin(2 * math.pi * s / 86400))
        res = step_jumps.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertEqual(res[SUS].values["jumps"], 2)
        self.assertEqual(res[SUS].values["server_blocks"], 2)
        self.assertAlmostEqual(res[SUS].score, 1 - math.exp(-3.0 / 3))
        self.assertEqual(res[NORMAL].score, 0.0)

    def test_jump_right_after_an_update_is_ignored(self):
        up_at = NOW - 20 * 3600
        self.sc.add_game(1, "Updated Game", cur_playing=3000, max_players=50, updated=iso(up_at - 3600))
        self.sc.add_series(1, lambda s: 3000 if s >= up_at else 1000)
        res = step_jumps.SIGNAL.compute(self.sc.context())
        self.assertEqual(res[1].values["jumps"], 0)
        self.assertEqual(res[1].score, 0.0)


class VisitsRateTests(SignalTestCase):
    def test_few_visits_per_player_hour_scores_above_many(self):
        start = self.sc.slots[0]
        self.sc.add_game(SUS, "Idle Accounts", cur_playing=1000)
        self.sc.add_series(SUS, lambda s: 1000, visits=lambda s: 5_000_000 + (s - start) * 100 // 3600)
        self.sc.add_game(NORMAL, "Busy Game", cur_playing=1000)
        self.sc.add_series(NORMAL, lambda s: 1000, visits=lambda s: 5_000_000 + (s - start) * 3000 // 3600)
        res = visits_rate.SIGNAL.compute(self.sc.context())
        self.check(res)
        self.assertAlmostEqual(res[SUS].values["visits_per_ccu_hour"], 0.1, places=2)
        self.assertAlmostEqual(res[NORMAL].values["visits_per_ccu_hour"], 3.0, places=2)

    def test_visit_decrease_is_left_to_vote_gap(self):
        start = self.sc.slots[0]
        self.sc.add_game(1, "Rolled Back", cur_playing=1000)
        self.sc.add_series(1, lambda s: 1000, visits=lambda s: 9_000_000 - (s - start))
        self.assertNotIn(1, visits_rate.SIGNAL.compute(self.sc.context()))


    def test_a_bad_first_reading_does_not_change_the_rate(self):
        start = self.sc.slots[0]
        since = NOW - 24 * 3600
        first = min(s for s in self.sc.slots if s >= since)
        self.sc.add_game(SUS, "Idle Accounts", cur_playing=1000)
        self.sc.add_series(SUS, lambda s: 1000,
                           visits=lambda s: 0 if s == first else 5_000_000 + (s - start) * 100 // 3600)
        self.sc.add_game(NORMAL, "Busy Game", cur_playing=1000)
        self.sc.add_series(NORMAL, lambda s: 1000, visits=lambda s: 5_000_000 + (s - start) * 3000 // 3600)
        res = visits_rate.SIGNAL.compute(self.sc.context())
        self.assertAlmostEqual(res[SUS].values["visits_per_ccu_hour"], 0.1, places=2)


class CleanCounterTests(unittest.TestCase):
    tol = staticmethod(lambda a: 10)

    def clean(self, values):
        return [v for _, v in clean_counter(enumerate(values), self.tol)]

    def test_rising_counter_is_kept(self):
        self.assertEqual(self.clean([100, 120, None, 150, 150]), [100, 120, 150, 150])

    def test_dip_that_comes_back_is_left_out(self):
        self.assertEqual(self.clean([1000, 1010, 0, 1030, 1040, 1050]), [1000, 1010, 1030, 1040, 1050])
        self.assertEqual(self.clean([1000, 0, 0, 1020, 1030]), [1000, 1020, 1030])

    def test_spike_that_falls_back_is_left_out(self):
        self.assertEqual(self.clean([1000, 1010, 9000, 1030, 1040]), [1000, 1010, 1030, 1040])

    def test_drop_that_stays_down_is_kept(self):
        self.assertEqual(self.clean([1000, 1010, 500, 510, 520]), [1000, 1010, 500, 510, 520])

    def test_drop_without_enough_later_readings_waits(self):
        self.assertEqual(self.clean([1000, 1010, 500]), [1000, 1010])
        self.assertEqual(self.clean([1000, 1010, 500, 505]), [1000, 1010])


class VoteGapTests(SignalTestCase):
    hours = 120

    def counters(self, uid, surge=0, rollback=0):
        start = self.sc.slots[0]
        hourly = lambda s: (s // 900) % 4 == 0  # votes are polled once an hour  # noqa: E731

        def up(s):
            if not hourly(s):
                return None
            v = 50_000 + 100 * (s - start) // 86400
            if s >= NOW - 6 * 3600:
                v += surge
            if s >= NOW - 40 * 3600:
                v -= rollback
            return v

        self.sc.add_series(uid, lambda s: 1000,
                           visits=lambda s: 2_000_000 + 10_000 * (s - start) // 86400,
                           up=up, down=lambda s: 1000 if hourly(s) else None)

    def ctx(self):
        return self.sc.context(history_hours=self.hours)

    def test_votes_surging_without_traffic_score_above_votes_in_step(self):
        self.sc.add_game(SUS, "Vote Botted", cur_playing=1000)
        self.counters(SUS, surge=5000)
        self.sc.add_game(NORMAL, "Ordinary", cur_playing=1000)
        self.counters(NORMAL)
        res = vote_gap.SIGNAL.compute(self.ctx())
        self.check(res)
        self.assertGreaterEqual(res[SUS].score, 0.5)
        self.assertEqual(res[NORMAL].score, 0.0)
        self.assertNotIn("rollbacks", res[NORMAL].values)

    def test_rollback_marks_enforcement(self):
        self.sc.add_game(SUS, "Rolled Back", cur_playing=1000)
        self.counters(SUS, rollback=2000)
        self.sc.add_game(NORMAL, "Ordinary", cur_playing=1000)
        self.counters(NORMAL)
        res = vote_gap.SIGNAL.compute(self.ctx())
        self.check(res)
        self.assertGreaterEqual(res[SUS].score, 0.6)
        self.assertEqual(res[SUS].values["rollbacks"][0]["kind"], "votes")
        # 2000 removed, less the few votes that arrived in the hour between two vote polls.
        self.assertTrue(1990 <= res[SUS].values["rollbacks"][0]["amount"] <= 2000)

    def visits_game(self, uid, visits):
        hourly = lambda s: (s // 900) % 4 == 0  # noqa: E731
        start = self.sc.slots[0]
        self.sc.add_series(uid, lambda s: 1000, visits=visits,
                           up=lambda s: 50_000 + 100 * (s - start) // 86400 if hourly(s) else None,
                           down=lambda s: 1000 if hourly(s) else None)

    def test_one_bad_reading_is_not_a_rollback(self):
        # 2026-12-14: Roblox's API read whole visit counts as near zero for one poll.
        start, bad = self.sc.slots[0], self.sc.slots[-20]
        self.sc.add_game(SUS, "Glitched Reading", cur_playing=1000)
        self.visits_game(SUS, lambda s: 3 if s == bad else 9_000_000 + 10_000 * (s - start) // 86400)
        res = vote_gap.SIGNAL.compute(self.ctx())
        self.assertNotIn("rollbacks", res[SUS].values)
        self.assertEqual(res[SUS].score, 0.0)

    def test_one_reading_too_high_is_not_a_rollback(self):
        start, bad = self.sc.slots[0], self.sc.slots[-20]
        self.sc.add_game(SUS, "Spiked Reading", cur_playing=1000)
        self.visits_game(SUS, lambda s: 90_000_000 if s == bad else 9_000_000 + 10_000 * (s - start) // 86400)
        self.assertNotIn("rollbacks", vote_gap.SIGNAL.compute(self.ctx())[SUS].values)

    def test_visits_rollback_that_stays_down_counts(self):
        start, cut = self.sc.slots[0], self.sc.slots[-20]
        self.sc.add_game(SUS, "Rolled Back Visits", cur_playing=1000)
        self.visits_game(SUS, lambda s: 9_000_000 + 10_000 * (s - start) // 86400 - (500_000 if s >= cut else 0))
        res = vote_gap.SIGNAL.compute(self.ctx())
        self.assertGreaterEqual(res[SUS].score, 0.6)
        (rb,) = res[SUS].values["rollbacks"]
        self.assertEqual((rb["kind"], rb["ts"]), ("visits", cut))
        self.assertTrue(499_000 <= rb["amount"] <= 500_000)

    def test_drop_in_the_last_reading_waits_for_the_next_polls(self):
        start, last = self.sc.slots[0], self.sc.slots[-1]
        self.sc.add_game(SUS, "Too Soon", cur_playing=1000)
        self.visits_game(SUS, lambda s: 3 if s == last else 9_000_000 + 10_000 * (s - start) // 86400)
        self.assertNotIn("rollbacks", vote_gap.SIGNAL.compute(self.ctx())[SUS].values)

    def test_without_vote_data_says_nothing(self):
        self.sc.add_game(1, "No Votes", cur_playing=1000)
        self.sc.add_series(1, lambda s: 1000, visits=lambda s: s)
        self.assertNotIn(1, vote_gap.SIGNAL.compute(self.ctx()))


class ScoreGamesSmokeTests(SignalTestCase):
    """engine.score_games over the real plugins on a temporary database."""

    def test_scores_are_written_and_bounded(self):
        peak_slot = NOW - 5 * 3600
        self.sc.add_game(SUS, "AFK Raid Obby", cur_playing=30, peak_24h=3000, afk_by_name=2,
                         created=iso(NOW - 10 * 86400), favorites=10, up_votes=5)
        self.sc.add_series(SUS, lambda s: 3000 if s == peak_slot else (30 if s > peak_slot else 20))
        self.sc.add_game(NORMAL, "Ordinary", cur_playing=1000, favorites=90_000, up_votes=40_000,
                         created=iso(NOW - 900 * 86400))
        self.sc.add_series(NORMAL, lambda s: 1000 + 500 * math.sin(2 * math.pi * s / 86400))
        out = engine.score_games(self.sc.conn, self.sc.cfg, now=NOW)
        self.assertEqual(out["signals"], 11)
        rows = {r["universe_id"]: r for r in self.sc.conn.execute("SELECT * FROM game_scores")}
        self.assertEqual(set(rows), {SUS, NORMAL})
        for r in rows.values():
            self.assertTrue(0.0 <= r["bot_score"] <= 1.0)
            self.assertTrue(0.0 <= r["afk_score"] <= 1.0)
            self.assertTrue(0.0 <= r["bot_frac_low"] <= r["bot_frac_mid"] <= r["bot_frac_high"] <= 0.6)
        self.assertGreater(rows[SUS]["afk_score"], rows[NORMAL]["afk_score"])
        # One strong bot signal alone is capped (two-signal rule).
        self.assertLessEqual(rows[SUS]["bot_score"], engine.TWO_SIGNAL_CAP + 1e-9)
        self.assertEqual(self.sc.conn.execute("SELECT COUNT(*) FROM platform_estimates").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
