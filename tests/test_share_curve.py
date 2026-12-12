"""v6: stated bot shares on current labels and the fitted score-to-share curve."""

from __future__ import annotations

import json
import pathlib
import time
import unittest

try:
    from . import helpers
except ImportError:
    import helpers

from ccutracker import estimate as est
from ccutracker import research
from ccutracker.scoring import calibrate
from ccutracker.scoring.signals import load_signals


def epoch(day: str) -> float:
    return time.mktime(time.strptime(day, "%Y-%m-%d"))


class MappingExponentTests(unittest.TestCase):
    def test_default_exponent_is_the_old_curve(self):
        for i in range(0, 101):
            s = i / 100
            self.assertEqual(est.bot_mapping(s, 0.6), est.bot_mapping(s, 0.6, 2.0))

    def test_exponent_one_is_linear(self):
        self.assertAlmostEqual(est.bot_mapping(0.4, 0.9, 1.0)[1], 0.36)

    def test_ordered_and_bounded_for_any_fitted_curve(self):
        for a in (0.05, 0.6, 1.0):
            for k in (0.5, 1.0, 2.0, 4.0):
                for i in range(0, 101):
                    lo, mid, hi = est.bot_mapping(i / 100, a, k)
                    self.assertTrue(0.0 <= lo <= mid <= hi <= a + 1e-12, msg=(a, k, i, lo, mid, hi))


class ShareValueTests(unittest.TestCase):
    def test_fractions_and_percents(self):
        self.assertEqual(research.share_value(0.977), 0.977)
        self.assertAlmostEqual(research.share_value(97.7), 0.977)
        self.assertEqual(research.share_value(0), 0.0)
        self.assertEqual(research.share_value(1), 1.0)
        self.assertEqual(research.share_value(100), 1.0)
        self.assertEqual(research.share_value("0.5"), 0.5)

    def test_invalid(self):
        for v in (-0.1, 101, "lots", None, True, [0.5]):
            self.assertIsNone(research.share_value(v), msg=v)


class StatedShareImportTests(unittest.TestCase):
    def setUp(self):
        self.t = helpers.TempDB()
        folder = pathlib.Path(self.t.cfg.root) / "research_notes" / "r"
        folder.mkdir(parents=True)
        (folder / "labels_now.json").write_text(json.dumps([
            # game 1: an old label with a share, then a newer one with another share
            {"universe_id": 1, "game_name": "G1", "label": "botted", "confidence": "medium",
             "as_of": "2026-12-01", "bot_share": 0.5},
            {"universe_id": 1, "game_name": "G1", "label": "botted", "confidence": "medium",
             "as_of": "2026-12-10", "bot_share": 97.7, "bot_share_low": 0.9, "bot_share_high": 0.99,
             "bot_share_confidence": "low", "bot_share_source": "tip"},
            # game 2: had a share, but the newest label states none -> no stated point
            {"universe_id": 2, "game_name": "G2", "label": "botted", "confidence": "low",
             "as_of": "2026-12-01", "bot_share": 0.8},
            {"universe_id": 2, "game_name": "G2", "label": "botted", "confidence": "low", "as_of": "2026-12-10"},
            # game 3: real, no share -> a "mostly human" point
            {"universe_id": 3, "game_name": "G3", "label": "real", "confidence": "medium", "as_of": "2026-12-10"},
            # game 4: afk without a share -> no point
            {"universe_id": 4, "game_name": "G4", "label": "afk", "confidence": "medium", "as_of": "2026-12-10"},
            # bad shares: rejected rows
            {"universe_id": 5, "label": "botted", "as_of": "2026-12-10", "bot_share": 140},
            {"universe_id": 6, "label": "botted", "as_of": "2026-12-10", "bot_share": 0.5, "bot_share_low": 0.7},
        ]), encoding="utf-8")
        self.res = research.import_evidence(self.t.conn, self.t.cfg.root)
        self.points = {p["universe_id"]: p for p in
                       calibrate.share_points(self.t.conn, 365.0, now=epoch("2026-12-10"))}

    def tearDown(self):
        self.t.close()

    def test_bad_shares_rejected(self):
        self.assertEqual(self.res["bad"], 2)
        self.assertNotIn(5, self.points)
        self.assertNotIn(6, self.points)

    def test_newest_stated_share_with_its_own_confidence(self):
        p = self.points[1]
        self.assertTrue(p["stated"])
        self.assertAlmostEqual(p["share"], 0.977)
        self.assertAlmostEqual(p["low"], 0.9)
        self.assertAlmostEqual(p["high"], 0.99)
        self.assertEqual((p["confidence"], p["source"]), ("low", "tip"))
        self.assertAlmostEqual(p["weight"], 0.8 * 0.3, places=3)   # tier 2 x low share confidence

    def test_newest_label_without_share_drops_the_old_share(self):
        self.assertNotIn(2, self.points)

    def test_real_label_is_a_mostly_human_point(self):
        p = self.points[3]
        self.assertFalse(p["stated"])
        self.assertEqual(p["share"], calibrate.REAL_LABEL_SHARE)

    def test_afk_without_share_gives_no_point(self):
        self.assertNotIn(4, self.points)

    def test_share_never_changes_the_weight_fit_label(self):
        labels = calibrate.game_labels(self.t.conn, 365.0, now=epoch("2026-12-10"))
        self.assertEqual((labels[1]["label"], labels[1]["y_bot"]), ("botted", 1))
        self.assertAlmostEqual(labels[1]["w_bot"], 0.8 * 0.6, places=3)   # the label's own confidence


def pt(score, share, weight=1.0, stated=True):
    return {"score": score, "share": share, "weight": weight, "stated": stated}


class FitShareCurveTests(unittest.TestCase):
    def test_too_few_stated_shares_keeps_the_start(self):
        r = calibrate.fit_share_curve([pt(0.22, 0.977), pt(0.5, 0.9), pt(0.1, 0.02, stated=False)], 0.6)
        self.assertFalse(r["fitted"])
        self.assertEqual((r["max"], r["exponent"], r["n_stated"]), (0.6, 2.0, 2))
        self.assertEqual(calibrate.share_curve({"share": r}, 0.6), (0.6, 2.0))

    def test_learns_a_curve_from_consistent_labels(self):
        truth = lambda s: 0.9 * s ** 1.5   # noqa: E731
        pts = [pt(s, truth(s), 2.0) for s in (0.2, 0.35, 0.5, 0.65, 0.8, 0.95)]
        r = calibrate.fit_share_curve(pts, 0.6)
        self.assertTrue(r["fitted"])
        self.assertAlmostEqual(r["max"], 0.9, delta=0.08)
        self.assertAlmostEqual(r["exponent"], 1.5, delta=0.3)
        self.assertLess(r["loss_after"], r["loss_before"])

    def test_light_labels_move_it_only_partway(self):
        pts = [pt(s, 1.0, 0.24) for s in (0.4, 0.6, 0.8)]
        r = calibrate.fit_share_curve(pts, 0.6)
        mid = r["max"] * 0.6 ** r["exponent"]
        self.assertGreater(mid, 0.6 * 0.6 ** 2)   # moved up from the start (0.216)
        self.assertLess(mid, 0.95)                # but not all the way to 100%

    def test_ceiling_can_rise_above_the_start(self):
        pts = [pt(s, 0.98, 2.0) for s in (0.8, 0.9, 1.0)]
        r = calibrate.fit_share_curve(pts, 0.6)
        self.assertGreater(r["max"], 0.8)

    def test_real_games_keep_low_scores_low(self):
        """A botted game at a high score must not drag up games scoring like real ones."""
        real = [pt(s, calibrate.REAL_LABEL_SHARE, 0.5, stated=False) for s in (0.06, 0.09, 0.12, 0.15)]
        botted = [pt(0.7, 0.95, 0.5), pt(0.8, 0.97, 0.5), pt(0.9, 0.98, 0.5)]
        r = calibrate.fit_share_curve(real + botted, 0.6)
        self.assertTrue(r["fitted"])
        self.assertLess(r["max"] * 0.1 ** r["exponent"], 0.05)

    def test_points_without_scores_are_skipped(self):
        r = calibrate.fit_share_curve([pt(None, 0.9), pt(0.5, 0.9), pt(0.6, 0.9), pt(0.7, 0.9)], 0.6)
        self.assertEqual((r["n_stated"], r["fitted"]), (3, True))


class CalibrationRunTests(unittest.TestCase):
    """run_calibration fits the curve on the labelled games' scores and the scoring uses it."""

    def make(self, games):
        t = helpers.TempDB()
        folder = pathlib.Path(t.cfg.root) / "research_notes" / "r"
        folder.mkdir(parents=True)
        rows = []
        for uid, label, share, score in games:
            r = {"universe_id": uid, "game_name": f"G{uid}", "label": label, "confidence": "high",
                 "as_of": time.strftime("%Y-%m-%d")}
            if share is not None:
                r["bot_share"] = share
            rows.append(r)
            # two strong bot signals so the two-signal cap never applies
            for name in ("engagement_ratio", "visits_rate"):
                t.conn.execute("INSERT INTO signal_values(universe_id, signal, computed_at, score, confidence, "
                               "label, detail, values_json) VALUES (?,?,?,?,?,?,?,?)",
                               (uid, name, 0, score, 1.0, "bot", "", "{}"))
        t.conn.commit()
        (folder / "labels_now.json").write_text(json.dumps(rows), encoding="utf-8")
        research.import_evidence(t.conn, t.cfg.root)
        return t

    def test_fits_and_scoring_uses_it(self):
        t = self.make([(1, "botted", 0.9, 1.0), (2, "botted", 0.95, 0.9), (3, "botted", 0.97, 0.95),
                       (4, "real", None, 0.0), (5, "real", None, 0.05)])
        try:
            out = calibrate.run_calibration(t.conn, t.cfg, load_signals())
            share = out["weights"]["share"]
            self.assertTrue(share["fitted"], msg=share)
            self.assertEqual((share["n_stated"], share["n_points"]), (3, 5))
            w = calibrate.current_weights(t.conn, load_signals())
            self.assertEqual(calibrate.share_curve(w, 0.6), (share["max"], share["exponent"]))
            self.assertTrue(any("bot share curve: fitted" in n for n in out["notes"]))
        finally:
            t.close()

    def test_one_stated_share_keeps_the_start(self):
        t = self.make([(1, "botted", 0.977, 0.3), (4, "real", None, 0.1), (5, "real", None, 0.1)])
        try:
            out = calibrate.run_calibration(t.conn, t.cfg, load_signals())
            share = out["weights"]["share"]
            self.assertFalse(share["fitted"])
            self.assertEqual(calibrate.share_curve(out["weights"], 0.6), (0.6, 2.0))
            self.assertTrue(any("1 of 3 stated shares" in n for n in out["notes"]))
        finally:
            t.close()


if __name__ == "__main__":
    unittest.main()
