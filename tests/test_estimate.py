"""estimate.py: the power-law fit, the tail sum, the reliable depth, the
platform estimate and the bot-score mapping, on synthetic curves."""

from __future__ import annotations

import math
import random
import unittest

try:
    from . import helpers  # noqa: F401  (installs the network / real-db guards)
except ImportError:
    import helpers  # noqa: F401

from ccutracker import estimate as est


def power_law(a_mult: float, b: float, n: int, as_int: bool = False):
    vals = [a_mult * r ** -b for r in range(1, n + 1)]
    return [int(round(v)) for v in vals] if as_int else vals


def broken_curve(n: int, k0: int, b1: float = 1.0, b2: float = 3.5, top: float = 200_000):
    """Slope b1 down to rank k0, then a much steeper b2 (continuous at k0)."""
    at_k0 = top * k0 ** -b1
    return [top * r ** -b1 if r <= k0 else at_k0 * (r / k0) ** -b2 for r in range(1, n + 1)]


class FitPowerLawTests(unittest.TestCase):
    def test_recovers_exact_exponent_and_scale(self):
        for b in (0.7, 1.0, 1.25, 2.0):
            vals = power_law(50_000, b, 500)
            f = est.fit_power_law(vals, 1, 500)
            self.assertAlmostEqual(f["b"], b, places=9)
            self.assertAlmostEqual(math.exp(f["a"]), 50_000, delta=1e-4)
            self.assertAlmostEqual(f["r2"], 1.0, places=9)
            self.assertEqual(f["n"], 500)
            self.assertLess(f["se_b"], 1e-6)

    def test_recovers_exponent_from_rounded_integer_counts(self):
        vals = power_law(300_000, 1.2, 2000, as_int=True)
        f = est.fit_power_law(vals, 20, 200)
        self.assertAlmostEqual(f["b"], 1.2, delta=0.005)
        self.assertGreater(f["r2"], 0.999)

    def test_recovers_exponent_with_noise(self):
        rng = random.Random(7)
        vals = [v * math.exp(rng.gauss(0, 0.05)) for v in power_law(100_000, 1.1, 1000)]
        vals.sort(reverse=True)
        f = est.fit_power_law(vals, 10, 1000)
        self.assertAlmostEqual(f["b"], 1.1, delta=0.03)
        self.assertGreater(f["se_b"], 0)

    def test_window_is_respected(self):
        # Two slopes: the fit only sees the window it is given.
        vals = broken_curve(2000, 500, b1=1.0, b2=3.0)
        self.assertAlmostEqual(est.fit_power_law(vals, 10, 400)["b"], 1.0, places=6)
        self.assertAlmostEqual(est.fit_power_law(vals, 600, 2000)["b"], 3.0, places=6)

    def test_zero_ranks_are_skipped(self):
        vals = power_law(10_000, 1.0, 100)
        vals[40:60] = [0] * 20
        f = est.fit_power_law(vals, 1, 100)
        self.assertEqual(f["n"], 80)
        self.assertAlmostEqual(f["b"], 1.0, places=9)

    def test_end_past_the_data_or_zero_means_all(self):
        vals = power_law(10_000, 1.0, 50)
        self.assertEqual(est.fit_power_law(vals, 1, 0)["end"], 50)
        self.assertEqual(est.fit_power_law(vals, 1, 999)["end"], 50)

    def test_too_few_points_returns_none(self):
        self.assertIsNone(est.fit_power_law(power_law(1000, 1.0, 9), 1, 9))
        self.assertIsNone(est.fit_power_law([5, 4, 3] + [0] * 20, 1, 23))
        self.assertIsNone(est.fit_power_law([], 1, 0))


class TailSumTests(unittest.TestCase):
    @staticmethod
    def brute(a, b, from_rank, to_rank):
        c = math.exp(a)
        return sum(c * r ** -b for r in range(from_rank + 1, to_rank + 1))

    def test_matches_brute_force_sum(self):
        for b in (0.8, 1.0, 1.3, 2.0):
            a = math.log(1e9)  # r_one far beyond to_rank: no cut-off
            got = est.tail_sum(a, b, 100, 20_000)
            want = self.brute(a, b, 100, 20_000)
            self.assertAlmostEqual(got / want, 1.0, delta=0.002, msg=f"b={b}")

    def test_exactly_one_uses_the_log_form(self):
        a = math.log(1e6)
        got = est.tail_sum(a, 1.0, 10, 1000)
        self.assertAlmostEqual(got, 1e6 * math.log(1000.5 / 10.5), places=3)
        self.assertAlmostEqual(got / self.brute(a, 1.0, 10, 1000), 1.0, delta=0.002)

    def test_stops_where_the_curve_drops_below_one_player(self):
        a, b = math.log(1000.0), 1.5  # playing == 1 at rank 1000 ** (1 / 1.5) = 100
        r_one = math.exp(a / b)
        self.assertAlmostEqual(r_one, 100.0, places=6)
        got = est.tail_sum(a, b, 10, 1_000_000)
        self.assertAlmostEqual(got, est.tail_sum(a, b, 10, 99), delta=1.0)
        self.assertAlmostEqual(got / self.brute(a, b, 10, 99), 1.0, delta=0.01)
        # Starting beyond that point there is nothing left.
        self.assertEqual(est.tail_sum(a, b, 200, 1_000_000), 0.0)

    def test_degenerate_inputs(self):
        self.assertEqual(est.tail_sum(10.0, 0.0, 1, 100), 0.0)
        self.assertEqual(est.tail_sum(10.0, -1.0, 1, 100), 0.0)
        self.assertEqual(est.tail_sum(10.0, 1.2, 100, 100), 0.0)
        self.assertEqual(est.tail_sum(10.0, 1.2, 100, 50), 0.0)


class ReliableDepthTests(unittest.TestCase):
    def test_finds_the_break_where_the_curve_steepens(self):
        for k0 in (500, 1000, 2000):
            vals = broken_curve(5000, k0)
            head = est.fit_power_law(vals, 20, 200)
            k = est.reliable_depth(vals, head, margin=0.5)
            self.assertGreaterEqual(k, k0, msg=f"k0={k0}")
            self.assertLessEqual(k, int(k0 * 1.3), msg=f"k0={k0}")

    def test_unbroken_curve_reaches_near_the_end(self):
        vals = power_law(200_000, 1.0, 5000)
        head = est.fit_power_law(vals, 20, 200)
        k = est.reliable_depth(vals, head, margin=0.5)
        self.assertLessEqual(k, 5000)
        self.assertGreater(k, 5000 / 1.2)  # the last step of the 1.15x walk

    def test_larger_margin_never_gives_a_shallower_depth(self):
        vals = broken_curve(5000, 1000, b2=2.0)
        head = est.fit_power_law(vals, 20, 200)
        depths = [est.reliable_depth(vals, head, m) for m in (0.2, 0.5, 1.0)]
        self.assertEqual(depths, sorted(depths))

    def test_short_list_returns_its_length(self):
        vals = power_law(1000, 1.0, 80)
        self.assertEqual(est.reliable_depth(vals, {"b": 1.0}, 0.5), 80)


class EstimateTotalTests(unittest.TestCase):
    def check_invariants(self, r):
        self.assertLessEqual(r["est_low"], r["est_total"])
        self.assertLessEqual(r["est_total"], r["est_high"])
        self.assertLessEqual(r["counted"], r["est_total"])
        self.assertLessEqual(r["counted"], r["est_low"])
        self.assertGreater(r["coverage"], 0.0)
        self.assertLessEqual(r["coverage"], 1.0)

    def test_invariants_on_power_law_samples(self):
        for b, n in ((0.9, 4000), (1.0, 3000), (1.3, 2500), (1.8, 1500)):
            # Scale so the smallest game still has ~100 players: rounding to whole
            # players would otherwise flatten the end of the curve.
            r = est.estimate_total(power_law(100 * n ** b, b, n, as_int=True))
            self.check_invariants(r)
            self.assertAlmostEqual(r["exponent"], b, delta=0.02)
            self.assertEqual(r["games"], n)

    def test_invariants_on_a_broken_curve(self):
        vals = [int(round(v)) for v in broken_curve(4000, 800, top=300_000)]
        r = est.estimate_total(vals)
        self.check_invariants(r)
        self.assertLess(r["depth"], 1100)

    def test_invariants_with_noise_and_zeros_and_none(self):
        rng = random.Random(3)
        vals = [int(v * math.exp(rng.gauss(0, 0.2))) for v in power_law(100_000, 1.1, 3000)]
        vals += [0] * 500 + [None] * 10
        rng.shuffle(vals)  # order does not matter: it sorts
        r = est.estimate_total(vals)
        self.check_invariants(r)
        self.assertEqual(r["counted"], sum(v for v in vals if v))

    def test_unsorted_input_gives_the_same_result(self):
        vals = power_law(300_000, 1.0, 2000, as_int=True)
        shuffled = vals[:]
        random.Random(1).shuffle(shuffled)
        self.assertEqual(est.estimate_total(vals), est.estimate_total(shuffled))

    def test_too_few_games_returns_the_count(self):
        r = est.estimate_total([500, 400, 300])
        self.assertEqual((r["est_low"], r["est_total"], r["est_high"]), (1200, 1200, 1200))
        self.assertEqual(r["coverage"], 1.0)
        self.assertIn("note", r)

    def test_no_players_at_all(self):
        r = est.estimate_total([0, 0, None])
        self.assertEqual(r["counted"], 0)
        self.assertIsNone(r["coverage"])


class BotMappingTests(unittest.TestCase):
    def test_ordered_and_within_bounds(self):
        for max_frac in (0.0, 0.3, 0.6, 1.0):
            for i in range(0, 101):
                s = i / 100
                lo, mid, hi = est.bot_mapping(s, max_frac)
                self.assertTrue(0.0 <= lo <= mid <= hi <= max_frac, msg=(s, max_frac, lo, mid, hi))

    def test_values(self):
        self.assertEqual(est.bot_mapping(None, 0.6), (0.0, 0.0, 0.0))
        lo, mid, hi = est.bot_mapping(0.5, 0.6)
        self.assertAlmostEqual(lo, 0.6 * 0.25 ** 2)
        self.assertAlmostEqual(mid, 0.6 * 0.25)
        self.assertAlmostEqual(hi, 0.6 * 0.75 ** 2)
        self.assertEqual(est.bot_mapping(1.0, 0.6), (0.6 * 0.75 ** 2, 0.6, 0.6))

    def test_out_of_range_scores_are_clamped(self):
        self.assertEqual(est.bot_mapping(1.7, 0.6), est.bot_mapping(1.0, 0.6))
        self.assertEqual(est.bot_mapping(-0.4, 0.6), est.bot_mapping(0.0, 0.6))
        self.assertEqual(est.bot_mapping(-0.4, 0.6)[:2], (0.0, 0.0))

    def test_monotone_in_score(self):
        prev = (0.0, 0.0, 0.0)
        for i in range(0, 101):
            cur = est.bot_mapping(i / 100, 0.6)
            for p, c in zip(prev, cur):
                self.assertGreaterEqual(c, p - 1e-12)
            prev = cur


class ComputePlatformTests(unittest.TestCase):
    """compute_platform on a temporary database (never data/tracker.db)."""

    def test_writes_one_row_per_slot_and_updates_it(self):
        with helpers.TempDB() as t:
            slot = helpers.NOW
            t.conn.execute("INSERT INTO poll_cycles(slot_ts, started_at, status) VALUES (?, ?, 'complete')",
                           (slot, slot))
            for uid, v in enumerate(power_law(300_000, 1.0, 1500, as_int=True), start=1):
                t.conn.execute("INSERT INTO ccu_snapshots(universe_id, slot_ts, ts, playing) VALUES (?,?,?,?)",
                               (uid, slot, slot, v))
            r1 = est.compute_platform(t.conn, t.cfg, slot)
            r2 = est.compute_platform(t.conn, t.cfg, slot)
            self.assertEqual(r1["est_total"], r2["est_total"])
            rows = t.conn.execute("SELECT counted, est_low, est_total, est_high, bot_low, bot_high "
                                  "FROM platform_estimates").fetchall()
            self.assertEqual(len(rows), 1)
            counted, lo, mid, hi, bot_lo, bot_hi = rows[0]
            self.assertTrue(counted <= lo <= mid <= hi)
            self.assertTrue(0 <= bot_lo <= bot_hi <= mid)

    def test_running_cycle_is_not_estimated(self):
        with helpers.TempDB() as t:
            t.conn.execute("INSERT INTO poll_cycles(slot_ts, started_at, status) VALUES (5, 5, 'running')")
            self.assertIsNone(est.compute_platform(t.conn, t.cfg, 5))
            self.assertIsNone(est.compute_platform(t.conn, t.cfg, 999))


if __name__ == "__main__":
    unittest.main()
