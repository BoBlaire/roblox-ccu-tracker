"""Platform estimate: counted CCU, a rank-vs-players curve for the uncounted
long tail, coverage, and the bot range built from per-game scores.

Tail model (Zipf-like): playing(rank) ~ exp(a) * rank^-b, fitted by least
squares on log-log data.

Our tracked set is complete only down to some rank: past it we hold a
scattered sample of small games, not the true ranks, and the observed curve
collapses (local slope jumps from ~1 to 2-4). So:

1. Fit the head (ranks 20-200) to get the normal slope.
2. Walk down the ranks and find the reliable depth K: the deepest rank
   before the local slope rises more than ``break_slope_margin`` above it.
3. Fit [K/4, K] and extend that curve from K+1 to the number of games that
   have at least one player (``active_games`` low/mid/high, from RoWatcher's
   "99.8% of 18M experiences have no players at any moment", Tier 3).
4. total = sum of top-K observed + max(model tail, observed beyond K).

The range combines the active-games range with +-2 standard errors on the
slope. It is a model, so the GUI always calls the result an estimate.
"""

from __future__ import annotations

import json
import logging
import math

from . import db

log = logging.getLogger("estimate")


def fit_power_law(values_desc: list[int], start: int, end: int) -> dict | None:
    """Fit log(playing) = a - b*log(rank) for ranks start..end (1-based, inclusive).
    Ranks with 0 players are left out. Returns a, b, se_b, r2, n, or None."""
    n_all = len(values_desc)
    end = n_all if end <= 0 or end > n_all else end
    xs, ys = [], []
    for rank in range(max(1, start), end + 1):
        v = values_desc[rank - 1]
        if v > 0:
            xs.append(math.log(rank))
            ys.append(math.log(v))
    n = len(xs)
    if n < 10:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    a = my - slope * mx
    resid = [y - (a + slope * x) for x, y in zip(xs, ys)]
    sse = sum(r * r for r in resid)
    syy = sum((y - my) ** 2 for y in ys)
    se = math.sqrt(sse / (n - 2) / sxx) if n > 2 else float("inf")
    return {"a": a, "b": -slope, "se_b": se, "r2": 1 - sse / syy if syy else 0.0, "n": n,
            "start": start, "end": end}


def tail_sum(a: float, b: float, from_rank: int, to_rank: int) -> float:
    """Area under exp(a)*r^-b from from_rank+0.5 to to_rank+0.5, stopping where
    the curve drops below one player."""
    if b <= 0 or to_rank <= from_rank:
        return 0.0
    r_one = math.exp(a / b)  # predicted playing == 1
    lo, hi = from_rank + 0.5, min(to_rank + 0.5, r_one)
    if hi <= lo:
        return 0.0
    c = math.exp(a)
    if abs(b - 1.0) < 1e-9:
        return c * (math.log(hi) - math.log(lo))
    return c * (hi ** (1 - b) - lo ** (1 - b)) / (1 - b)


def reliable_depth(values_desc: list[int], head: dict, margin: float, min_k: int = 100) -> int:
    """Deepest rank K before the local log-log slope breaks away from the head's."""
    n = len(values_desc)
    if n < min_k:
        return n
    k, best = min_k, min_k
    while k <= n:
        f = fit_power_law(values_desc, max(1, k // 2), k)
        if f is None or f["b"] > head["b"] + margin:
            break
        best = k
        k = int(k * 1.15) + 1
    return min(best, n)


def estimate_total(values: list[int], head_window=(20, 200), active_games=(20000, 36000, 60000),
                   margin: float = 0.5) -> dict:
    """counted, est_total, est_low, est_high, coverage, exponent, reliable depth."""
    vals = sorted((int(v) for v in values if v is not None and v > 0), reverse=True)
    counted = sum(vals)
    n = len(vals)
    base = {"counted": counted, "games": n, "est_total": counted, "est_low": counted,
            "est_high": counted, "coverage": 1.0 if counted else None, "exponent": None,
            "depth": n, "fits": []}
    if n < 60:
        return {**base, "note": "not enough games with players for a tail fit"}
    hs, he = head_window
    head = fit_power_law(vals, min(hs, n // 3), min(he, n))
    if head is None or head["b"] <= 0:
        return {**base, "note": "head fit failed"}
    k = reliable_depth(vals, head, margin)
    fit = fit_power_law(vals, max(1, k // 4), k) or head
    top_k = sum(vals[:k])
    beyond_observed = counted - top_k
    lo_n, mid_n, hi_n = sorted(active_games)
    tails = {}
    for label, b_shift, r_active in (("mid", 0.0, mid_n), ("low", 2 * fit["se_b"], lo_n),
                                     ("high", -2 * fit["se_b"], hi_n)):
        b2 = fit["b"] + b_shift
        # Pivot the line on the fitted window's centre when the slope changes.
        xc = math.log(max(1.0, (fit["start"] + fit["end"]) / 2))
        a2 = fit["a"] + b_shift * xc
        r_active = max(r_active, n)
        tails[label] = max(beyond_observed, tail_sum(a2, b2, k, int(r_active)) if b2 > 0 else 0.0)
    est = top_k + tails["mid"]
    return {
        "counted": counted,
        "games": n,
        "est_total": int(round(est)),
        "est_low": int(round(max(counted, top_k + tails["low"]))),
        "est_high": int(round(max(est, top_k + tails["high"]))),
        "coverage": counted / est if est else None,
        "exponent": round(fit["b"], 4),
        "depth": k,
        "fits": [{k_: round(v, 4) if isinstance(v, float) else v for k_, v in f.items()}
                 for f in (head, fit)],
    }


def bot_mapping(score: float | None, max_frac: float, exponent: float = 2.0) -> tuple[float, float, float]:
    """Map a 0-1 bot score to a (low, mid, high) share of a game's CCU: max_frac * score^exponent.
    The starting curve is 0.6 * score^2 (low scores stay near zero); recalibrate fits both
    numbers once enough labels state a bot share (calibrate.fit_share_curve). +-0.25 on the
    score makes the range."""
    if score is None:
        return 0.0, 0.0, 0.0
    s = min(1.0, max(0.0, score))
    low = max(0.0, s - 0.25) ** exponent
    high = min(1.0, s + 0.25) ** exponent
    return max_frac * low, max_frac * s ** exponent, max_frac * high


def estimate_from_config(values: list[int], cfg) -> dict:
    e = cfg.section("estimate")
    return estimate_total(values, tuple(e["head_window"]), tuple(e["active_games"]),
                          float(e["break_slope_margin"]))


def compute_platform(conn, cfg, slot: int) -> dict | None:
    """Write the platform estimate for one finished poll cycle."""
    cyc = conn.execute("SELECT status FROM poll_cycles WHERE slot_ts = ?", (slot,)).fetchone()
    if not cyc or cyc[0] not in ("complete", "partial"):
        return None
    values = [r[0] for r in conn.execute("SELECT playing FROM ccu_snapshots WHERE slot_ts = ?", (slot,))]
    # Quiet games are polled every Nth slot: count their last value if it is recent.
    interval = int(cfg.get("poller", "interval_minutes")) * 60
    n = max(1, int(cfg.get("poller", "quiet_every_n_cycles") or 1))
    if n > 1:
        values += [r[0] for r in conn.execute(
            "SELECT g.cur_playing FROM games g WHERE g.active = 1 AND g.cur_playing > 0 "
            "AND g.cur_slot < ? AND g.cur_slot >= ? AND NOT EXISTS (SELECT 1 FROM ccu_snapshots s "
            "WHERE s.universe_id = g.universe_id AND s.slot_ts = ?)", (slot, slot - (n - 1) * interval, slot))]
    if not values:
        return None
    est = estimate_from_config(values, cfg)
    sc = cfg.section("scoring")
    # Bot range: per-game scored shares + a thin background share for everything.
    row = conn.execute(
        "SELECT COALESCE(SUM(s.playing * g.bot_frac_low), 0), COALESCE(SUM(s.playing * g.bot_frac_mid), 0), "
        "COALESCE(SUM(s.playing * g.bot_frac_high), 0), "
        "COALESCE(SUM(CASE WHEN g.afk_score IS NOT NULL THEN s.playing * g.afk_score * g.afk_score * 0.8 END), 0) "
        "FROM ccu_snapshots s JOIN game_scores g ON g.universe_id = s.universe_id WHERE s.slot_ts = ?",
        (slot,)).fetchone()
    scored_low, scored_mid, scored_high, afk_mid = row
    bg_low, bg_high = float(sc["background_bot_low"]), float(sc["background_bot_high"])
    total = est["est_total"]
    bot_low = scored_low + bg_low * total
    bot_high = min(total, scored_high + bg_high * total)
    bot_mid = min(total, scored_mid + (bg_low + bg_high) / 2 * total)
    details = {"fits": est["fits"], "depth": est["depth"], "note": est.get("note")}
    with db.tx(conn):
        conn.execute(
            "INSERT INTO platform_estimates(slot_ts, counted, games_polled, est_total, est_low, est_high, "
            "coverage, tail_exponent, bot_low, bot_mid, bot_high, afk_mid, details) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(slot_ts) DO UPDATE SET "
            "counted=excluded.counted, games_polled=excluded.games_polled, est_total=excluded.est_total, "
            "est_low=excluded.est_low, est_high=excluded.est_high, coverage=excluded.coverage, "
            "tail_exponent=excluded.tail_exponent, bot_low=excluded.bot_low, bot_mid=excluded.bot_mid, "
            "bot_high=excluded.bot_high, afk_mid=excluded.afk_mid, details=excluded.details",
            (slot, est["counted"], len(values), est["est_total"], est["est_low"], est["est_high"],
             est["coverage"], est["exponent"], int(bot_low), int(bot_mid), int(bot_high), int(afk_mid),
             json.dumps(details)))
    return {**est, "bot_low": int(bot_low), "bot_mid": int(bot_mid), "bot_high": int(bot_high)}
