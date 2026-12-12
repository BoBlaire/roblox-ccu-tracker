"""The scoring job: run every signal plugin, combine them into a bot score and
an AFK score per game, turn the bot score into an estimated bot-CCU range,
and refresh the platform estimate.

Rules from the research (2026-12-10):
* a game is never flagged "bot-like" on one signal alone: unless at least two
  independent bot signals are clearly up, the bot score is capped at 0.45;
* AFK-like and bot-like are reported separately;
* every number is an estimate with a range, never a confirmed count.
"""

from __future__ import annotations

import json
import logging
import time

from .. import db
from ..estimate import bot_mapping, compute_platform
from . import calibrate
from .base import TWO_SIGNAL_CAP, capped_bot_score, sigmoid
from .context import Context
from .signals import load_signals

log = logging.getLogger("scoring")


def combine(results: dict[str, "SignalResult"], model: dict) -> tuple[float, list[tuple[str, float]]]:
    """Logistic combination; returns the score and each signal's contribution."""
    contrib = []
    z = model["intercept"]
    for name, r in results.items():
        w = model["weights"].get(name, 0.0)
        c = w * r.score * r.confidence
        z += c
        contrib.append((name, c))
    contrib.sort(key=lambda x: -x[1])
    return sigmoid(z), contrib


def score_games(conn, cfg, signals=None, now: int | None = None) -> dict:
    t0 = time.monotonic()
    signals = signals or load_signals()
    ctx = Context(conn, cfg, now=now)
    by_signal = {}
    for sig in signals:
        try:
            by_signal[sig.name] = sig.compute(ctx)
        except Exception:
            log.exception("signal %s failed; skipped this round", sig.name)
            by_signal[sig.name] = {}
    sig_meta = {s.name: s for s in signals}
    weights = calibrate.current_weights(conn, signals)
    sc = cfg.section("scoring")
    max_frac, exponent = calibrate.share_curve(weights, float(sc["max_bot_fraction"]))
    sig_labels = {s.name: s.label for s in signals}
    labels = calibrate.game_labels(conn, float(sc["evidence_half_life_days"]))
    ts = ctx.now
    scored = 0
    with db.tx(conn):
        conn.execute("DELETE FROM signal_values")
        conn.execute("DELETE FROM game_scores")
        for uid, g in ctx.games.items():
            results = {name: res[uid] for name, res in by_signal.items() if uid in res}
            for name, r in results.items():
                conn.execute(
                    "INSERT INTO signal_values(universe_id, signal, computed_at, score, confidence, label, "
                    "detail, values_json) VALUES (?,?,?,?,?,?,?,?)",
                    (uid, name, ts, r.score, r.confidence, sig_meta[name].label, r.detail,
                     json.dumps(r.values, default=str)))
            if not results:
                continue
            bot, bot_c = combine(results, weights["bot"])
            afk, afk_c = combine(results, weights["afk"])
            strong_bot = sum(1 for n, r in results.items()
                             if sig_meta[n].label == "bot" and r.score >= 0.6 and r.confidence >= 0.2)
            raw_bot = bot
            bot = capped_bot_score(bot, {n: (r.score, r.confidence) for n, r in results.items()}, sig_labels)
            capped = bot < raw_bot
            lo, mid, hi = bot_mapping(bot, max_frac, exponent)
            playing = g.get("cur_playing") or 0
            conf = min(1.0, sum(r.confidence for r in results.values()) / 2)
            reasons = [{"signal": n, "title": sig_meta[n].title, "contribution": round(c, 3),
                        "score": round(results[n].score, 3), "confidence": round(results[n].confidence, 3),
                        "detail": results[n].detail, "label": sig_meta[n].label}
                       for n, c in bot_c if abs(c) > 0.01]
            afk_reasons = [n for n, c in afk_c if c > 0.3]
            lab = labels.get(uid, {}).get("label")
            conn.execute(
                "INSERT INTO game_scores(universe_id, computed_at, playing, bot_score, afk_score, confidence, "
                "bot_frac_low, bot_frac_mid, bot_frac_high, bot_ccu_low, bot_ccu_mid, bot_ccu_high, afk_ccu_mid, "
                "reasons, evidence_label) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (uid, ts, playing, round(bot, 4), round(afk, 4), round(conf, 3), lo, mid, hi,
                 int(playing * lo), int(playing * mid), int(playing * hi), int(playing * afk * afk * 0.8),
                 json.dumps({"bot": reasons, "afk": afk_reasons, "strong_bot_signals": strong_bot,
                             "two_signal_cap": capped}), lab))
            conn.execute("INSERT OR REPLACE INTO score_history(universe_id, computed_at, bot_score, afk_score) "
                         "VALUES (?,?,?,?)", (uid, ts, round(bot, 4), round(afk, 4)))
            scored += 1
            # Enforcement rollbacks become alerts (once per game per day).
            vg = results.get("vote_gap")
            if vg and vg.values.get("rollbacks"):
                db.add_alert(conn, "enforcement", "info",
                             f"Roblox rolled back votes/visits: {g.get('name') or uid}",
                             vg.detail, uid, dedupe_key=f"enforce:{uid}:{ts // 86400}")
        db.set_meta(conn, "scoring.last_run", ts)
    latest = conn.execute("SELECT MAX(slot_ts) FROM poll_cycles WHERE status = 'complete'").fetchone()[0]
    if latest:
        compute_platform(conn, cfg, latest)
    log.info("scored %d games with %d signals in %.1fs", scored, len(signals), time.monotonic() - t0)
    return {"scored": scored, "signals": len(signals)}


def maybe_refit(conn, cfg, signals=None) -> dict | None:
    """Refit weights when enough new labels arrived or the last fit is old."""
    signals = signals or load_signals()
    sc = cfg.section("scoring")
    last = conn.execute("SELECT ts, n_labels FROM calibration_runs ORDER BY ts DESC LIMIT 1").fetchone()
    n_now = len(calibrate.game_labels(conn, float(sc["evidence_half_life_days"])))
    if last is None or db.now() - last[0] > int(sc["refit_every_days"]) * 86400 \
            or n_now - last[1] >= int(sc["refit_min_new_labels"]):
        return calibrate.run_calibration(conn, cfg, signals, trigger="auto" if last else "initial")
    return None
