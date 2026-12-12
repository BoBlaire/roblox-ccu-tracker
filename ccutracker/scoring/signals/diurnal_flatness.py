"""Flatness of the 24h CCU curve.

Real games rise and fall with time zones; botted or AFK-farmed CCU often stays
flat around the clock. Research: no published threshold (Twitch vendors name
"unnaturally steady viewership", Tier 3); a single-region WoW realm swung ~5x
from night to evening (Tier 1 academic); Roblox platform-wide CCU swings about
2.2x over the week (RoWatcher, Tier 3). Games with a global audience are
naturally flatter, so this is compared within size buckets and counts mostly
toward the AFK side.
"""

from __future__ import annotations

import statistics

from ..base import Signal, SignalResult, pct, percentile_scores


class DiurnalFlatness(Signal):
    name = "diurnal_flatness"
    label = "afk"
    title = "Flat 24h curve"
    description = "How little the game's players rise and fall over the last 24 hours, against games of a similar size."
    evidence = "No published threshold; documented only as 'unnaturally steady' viewership (Twitch, Tier 3). Thresholds come from our own data."
    prior_bot = 1.0
    prior_afk = 4.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        cover = ctx.coverage(24)
        if cover < 0.7:
            return {}
        since = ctx.now - 24 * 3600
        raw, meta = {}, {}
        for uid in ctx.games:
            w = ctx.series(uid).window(since)
            vals = w.playing
            if len(vals) < 0.7 * 24 * 3600 / ctx.interval:
                continue
            med = statistics.median(vals)
            if med < ctx.min_ccu:
                continue
            amp = (pct(vals, 0.95) - pct(vals, 0.05)) / med
            peak_trough = (max(vals) / max(min(vals), 1))
            raw[uid] = amp
            meta[uid] = (amp, peak_trough, med)
        scores = percentile_scores(raw, ctx.sizes(), low_is_suspicious=True)
        out = {}
        for uid, s in scores.items():
            amp, pt, med = meta[uid]
            if amp < 0.15:
                s = max(s, 0.85)
            out[uid] = SignalResult(
                s, 0.6 * cover,
                f"24h swing is {amp:.0%} of its median ({pt:.1f}x peak-to-trough); "
                f"{'flatter' if s >= 0.5 else 'more wavy'} than {s:.0%} of similar-size games.",
                {"amplitude": round(amp, 4), "peak_trough": round(pt, 2), "median": med},
            ).clamp()
        return out


SIGNAL = DiurnalFlatness()
