"""Flat days over weeks: a game whose daily low stays close to its daily high.

Research (second round, 2026-12-10): Pet Simulator 99's day curve was almost flat
(max/min 1.03 on 19 Aug 2026) and Bee Swarm Simulator's was the flattest of the set,
both AFK-heavy; MM2's daily low is about 40% of its high. A flat day reads
"AFK-like", not "bot" (Roblox treats AFK play as a legitimate genre), so this counts
toward the AFK side only. The 24h flatness signal needs a full day of our own polls;
this one reads up to 30 days, outside history included (at its lower weight).

Our own days are polled every 15 minutes or less often, so their lows and highs are
a little less extreme than RoWatcher's 5-minute ones: a slight lean toward "flat".
Rolimons' days in this window are built from hourly points, with the same lean.
"""

from __future__ import annotations

import statistics

from ..base import Signal, SignalResult

DAY = 86400
MIN_AVG = 1000          # big games only: small ones are noisy
WINDOW_DAYS = 30
FLAT_FROM, FLAT_FULL = 0.55, 0.90   # median daily low/high where the score starts and tops out


class HistoryFlatness(Signal):
    name = "history_flatness"
    label = "afk"
    title = "Flat days for weeks"
    description = "How close the game's daily low stays to its daily high, over up to 30 days."
    evidence = ("PS99 (low/high ~0.97) and Bee Swarm, both AFK-heavy, had the flattest days in the research "
                "set; ~0.85 suggested as the line for a large game. Fitted to few games: a starting point.")
    prior_bot = 0.0
    prior_afk = 2.5

    def compute(self, ctx) -> dict[int, SignalResult]:
        out = {}
        since = ctx.now - WINDOW_DAYS * DAY
        for uid in ctx.games:
            days = [d for d in ctx.daily(uid) if d[0] >= since and d[1] >= MIN_AVG and d[3] > 0]
            if len(days) < 7:
                continue
            ratio = statistics.median(d[2] / d[3] for d in days)
            score = min(1.0, max(0.0, (ratio - FLAT_FROM) / (FLAT_FULL - FLAT_FROM)))
            w = sum(d[4] for d in days) / len(days)
            conf = 0.45 * w * min(1.0, len(days) / 20)
            out[uid] = SignalResult(score, conf,
                                    f"Over {len(days)} days its daily low was {ratio:.0%} of its daily high (median)"
                                    + ("; most games dip far lower overnight." if score > 0.3 else "."),
                                    {"days": len(days), "low_high": round(ratio, 3),
                                     "history_weight": round(w, 3)}).clamp()
        return out


SIGNAL = HistoryFlatness()
