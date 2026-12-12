"""scoring/calibrate.py: the prior-anchored logistic fit and evidence weights."""

from __future__ import annotations

import random
import time
import unittest

try:
    from . import helpers
except ImportError:
    import helpers

from ccutracker.scoring import calibrate


def separable(n_each: int = 20, seed: int = 1, flip: bool = False):
    """Feature 'informative' is ~1 for positives and ~0 for negatives; 'noise' is random."""
    rng = random.Random(seed)
    xs, ys = [], []
    for y in (1, 0):
        for _ in range(n_each):
            hi = (y == 1) != flip
            xs.append({"informative": (0.8 + 0.2 * rng.random()) if hi else 0.2 * rng.random(),
                       "noise": rng.random()})
            ys.append(y)
    return xs, ys, [1.0] * len(xs)


PRIOR = {"informative": 0.0, "noise": 0.0}


class FitLogisticTests(unittest.TestCase):
    def test_learns_a_positive_weight_for_the_informative_feature(self):
        xs, ys, ws = separable()
        w, b0, m = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=0.1)
        self.assertGreater(w["informative"], 1.0)  # well away from its prior of 0
        self.assertGreater(abs(w["informative"]), 3 * abs(w["noise"]))
        self.assertLess(b0, 0.0)  # negatives sit at x ~ 0
        self.assertLess(m["loss_after"], m["loss_before"])
        self.assertEqual(m["n"], len(xs))

    def test_fitted_model_separates_the_classes(self):
        xs, ys, ws = separable()
        w, b0, _ = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=0.1)

        def predict(x):
            from ccutracker.scoring.base import sigmoid
            return sigmoid(b0 + sum(w[k] * x.get(k, 0.0) for k in w))

        pos = [predict(x) for x, y in zip(xs, ys) if y == 1]
        neg = [predict(x) for x, y in zip(xs, ys) if y == 0]
        self.assertGreater(min(pos), max(neg))

    def test_negative_relationship_gives_a_negative_weight(self):
        xs, ys, ws = separable(flip=True)
        w, _, _ = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=0.1)
        self.assertLess(w["informative"], -1.0)

    def test_moves_past_a_weak_prior_in_the_right_direction(self):
        xs, ys, ws = separable()
        prior = {"informative": 1.0, "noise": 0.0}
        w, _, _ = calibrate.fit_logistic(xs, ys, ws, prior, -3.0, strength=4.0)
        self.assertGreater(w["informative"], prior["informative"])

    def test_stronger_prior_pull_keeps_weights_closer_to_the_prior(self):
        xs, ys, ws = separable()
        weak, _, _ = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=0.1)
        strong, _, _ = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=20.0)
        self.assertLess(abs(strong["informative"]), abs(weak["informative"]))
        self.assertGreater(strong["informative"], 0.0)

    def test_zero_weight_rows_are_ignored(self):
        xs, ys, ws = separable()
        # Add mislabelled rows with weight 0: the fit must not change.
        bad_x = [{"informative": 1.0, "noise": 0.5}] * 10
        w1, b1, _ = calibrate.fit_logistic(xs, ys, ws, PRIOR, 0.0, strength=1.0, iters=500)
        w2, b2, _ = calibrate.fit_logistic(xs + bad_x, ys + [0] * 10, ws + [0.0] * 10, PRIOR, 0.0,
                                           strength=1.0 * (len(xs) + 10) / len(xs), iters=500)
        self.assertAlmostEqual(w1["informative"], w2["informative"], places=3)
        self.assertAlmostEqual(b1, b2, places=3)

    def test_no_data_stays_at_the_prior(self):
        prior = {"a": 2.5, "b": -1.0, "c": 0.0}
        w, b0, m = calibrate.fit_logistic([], [], [], prior, -3.0, strength=4.0)
        self.assertEqual(w, prior)
        self.assertEqual(b0, -3.0)
        self.assertEqual(m["n"], 0)
        self.assertEqual(m["loss_before"], m["loss_after"])

    def test_missing_features_count_as_zero(self):
        xs = [{"informative": 1.0}, {}] * 10
        ys = [1, 0] * 10
        w, _, _ = calibrate.fit_logistic(xs, ys, [1.0] * 20, PRIOR, 0.0, strength=0.1)
        self.assertGreater(w["informative"], 1.0)
        self.assertAlmostEqual(w["noise"], 0.0, places=6)


def epoch(day: str) -> float:
    return time.mktime(time.strptime(day, "%Y-%m-%d"))


class EvidenceWeightTests(unittest.TestCase):
    NOW = epoch("2026-12-10")

    def w(self, tier=1, conf="high", date="2026-12-10", rebuttal=None, half_life=365.0):
        return calibrate.evidence_weight(tier, conf, date, rebuttal, half_life, now=self.NOW)

    def test_fresh_top_tier_high_confidence_is_one(self):
        self.assertAlmostEqual(self.w(), 1.0)

    def test_decays_by_half_each_half_life(self):
        self.assertAlmostEqual(self.w(date="2025-12-10"), 0.5, places=6)
        self.assertAlmostEqual(self.w(date="2024-12-10"), 0.25, places=6)  # 730 days

    def test_older_always_weighs_less(self):
        dates = ["2026-12-01", "2026-06-01", "2025-06-01", "2023-01-01", "2015-01-01"]
        ws = [self.w(date=d) for d in dates]
        self.assertEqual(ws, sorted(ws, reverse=True))
        self.assertGreater(ws[-1], 0.0)

    def test_future_dates_are_not_boosted(self):
        self.assertAlmostEqual(self.w(date="2027-06-01"), 1.0)

    def test_rebuttal_cuts_the_weight(self):
        for date in ("2026-12-10", "2025-01-01"):
            plain = self.w(date=date)
            self.assertAlmostEqual(self.w(date=date, rebuttal="Developer showed server logs"), plain * 0.3)
            self.assertLess(self.w(date=date, rebuttal="x"), plain)

    def test_tier_and_confidence(self):
        self.assertAlmostEqual(self.w(tier=2), 0.8)
        self.assertAlmostEqual(self.w(tier=3, conf="medium"), 0.5 * 0.6)
        self.assertAlmostEqual(self.w(tier=5), 0.0)
        self.assertAlmostEqual(self.w(tier=None, conf=None), 0.25 * 0.3)
        self.assertAlmostEqual(self.w(tier="2"), 0.8)  # tiers read from CSV arrive as text

    def test_bad_or_missing_date_is_not_decayed(self):
        self.assertAlmostEqual(self.w(date=None), 1.0)
        self.assertAlmostEqual(self.w(date="sometime in 2025"), 1.0)
        self.assertAlmostEqual(self.w(date="2025-12-10T08:00:00Z"), 0.5, places=6)

    def test_shorter_half_life_decays_faster(self):
        self.assertLess(self.w(date="2026-06-10", half_life=90), self.w(date="2026-06-10", half_life=365))


class GameLabelsTests(unittest.TestCase):
    def test_labels_from_evidence_rows(self):
        with helpers.TempDB() as t:
            rows = [
                ("botted_game", 1, 1, "high", "2026-12-01", None),
                ("botted_game", 1, 2, "medium", "2026-11-01", None),
                ("real_game", 2, 1, "high", "2026-12-01", None),
                ("afk_heavy_game", 3, 1, "high", "2026-12-01", None),
                ("botted_game", 4, 1, "high", "2026-12-01", None),
                ("real_game", 4, 1, "high", "2026-12-01", None),  # contradicted: no bot label
            ]
            for i, (kind, uid, tier, conf, date, reb) in enumerate(rows):
                t.conn.execute(
                    "INSERT INTO research_evidence(kind, universe_id, game_name, source_tier, confidence, "
                    "source_date, rebuttal, source_url, claim, loaded_at) VALUES (?,?,?,?,?,?,?,?,?,0)",
                    (kind, uid, f"G{uid}", tier, conf, date, reb, f"https://example.invalid/{i}", f"c{i}"))
            labels = calibrate.game_labels(t.conn, 365.0, now=epoch("2026-12-10"))
            self.assertEqual(labels[1]["y_bot"], 1)
            self.assertEqual(labels[1]["label"], "botted")
            self.assertEqual(labels[2]["y_bot"], 0)
            self.assertEqual(labels[3]["y_afk"], 1)
            self.assertEqual(labels[3]["label"], "afk")
            self.assertIsNone(labels[4]["y_bot"])
            self.assertEqual(labels[4]["label"], "mixed")


class CurrentLabelTests(unittest.TestCase):
    """labels_*.json: what a game is like now. Replaces its evidence label in the fit only."""

    def setUp(self):
        import json
        import pathlib
        self.t = helpers.TempDB()
        folder = pathlib.Path(self.t.cfg.root) / "research_notes" / "round2"
        folder.mkdir(parents=True)
        # Game 1: evidence says botted (past waves); current label says real now.
        (folder / "evidence_x.json").write_text(json.dumps([
            {"kind": "botted_game", "game_name": "G1", "universe_id": 1, "source_tier": 2,
             "confidence": "high", "source_date": "2026-11-12", "source_url": "https://example.invalid/1",
             "claim": "bot wave"}]), encoding="utf-8")
        (folder / "labels_now.json").write_text(json.dumps([
            {"universe_id": 1, "game_name": "G1", "label": "real", "confidence": "medium",
             "as_of": "2026-12-01", "reason": "old"},
            {"universe_id": 1, "game_name": "G1", "label": "real", "confidence": "low",
             "as_of": "2026-12-10", "reason": "newest wins"},
            {"universe_id": 2, "game_name": "G2", "label": "afk", "confidence": "medium", "as_of": "2026-12-10"},
            {"universe_id": 3, "game_name": "G3", "label": "mixed", "confidence": "low", "as_of": "2026-12-10"},
            {"universe_id": 4, "label": "sideways", "as_of": "2026-12-10"},   # bad label: skipped
            {"universe_id": 5, "label": "botted"},                            # no date: skipped
        ]), encoding="utf-8")
        from ccutracker import research
        self.res = research.import_evidence(self.t.conn, self.t.cfg.root)
        self.labels = calibrate.game_labels(self.t.conn, 365.0, now=epoch("2026-12-10"))

    def tearDown(self):
        self.t.close()

    def test_bad_rows_skipped(self):
        self.assertEqual(self.res["bad"], 2)
        self.assertNotIn(4, self.labels)
        self.assertNotIn(5, self.labels)

    def test_current_label_replaces_evidence_label(self):
        g1 = self.labels[1]
        self.assertEqual((g1["label"], g1["y_bot"], g1["y_afk"]), ("real", 0, 0))
        self.assertEqual(g1["current"]["evidence_label"], "botted")
        self.assertEqual(g1["current"]["reason"], "newest wins")
        self.assertAlmostEqual(g1["w_bot"], 0.8 * 0.3, places=3)   # tier 2 x low, no age yet

    def test_afk_and_mixed(self):
        self.assertEqual((self.labels[2]["y_bot"], self.labels[2]["y_afk"]), (None, 1))
        self.assertEqual(self.labels[2]["w_bot"], 0.0)
        self.assertEqual((self.labels[3]["y_bot"], self.labels[3]["y_afk"]), (None, None))
        self.assertEqual((self.labels[3]["w_bot"], self.labels[3]["w_afk"]), (0.0, 0.0))

    def test_reimport_adds_nothing(self):
        from ccutracker import research
        again = research.import_evidence(self.t.conn, self.t.cfg.root)
        self.assertEqual(again["added"], 0)


if __name__ == "__main__":
    unittest.main()
