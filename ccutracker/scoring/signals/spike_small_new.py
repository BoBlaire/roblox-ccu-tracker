"""Sudden spikes in small or new games (bot raids), especially spike-then-cliff.

Research: DevForum reports describe a game going from about 0 to 20K+ CCU in an
hour and the crowd then moving to a second game (Tier 4, 2026-05-02); Steam's
UBERMOSH went from ~37 to 174,886 CCU and fell back the next day (Inven
Global, Tier 2, 2026-10-14). A game's own update or a big event can also
spike it, so spikes right after an update count half.
"""

from __future__ import annotations

import math
import statistics

from ..base import Signal, SignalResult


class SpikeSmallNew(Signal):
    name = "spike_small_new"
    label = "bot"
    title = "Spike in a small or new game"
    description = "A small or new game jumping 10x or more above its usual level within hours, especially if it then falls off a cliff."
    evidence = "Documented raid cases on Roblox (Tier 4) and Steam (Tier 2). No tested threshold; 10x is our choice."
    prior_bot = 5.5
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        since = ctx.now - 48 * 3600
        recent = ctx.now - 6 * 3600
        out = {}
        for uid, g in ctx.games.items():
            w = ctx.series(uid).window(since)
            if len(w) < 16:
                continue
            base = [p for s, p in zip(w.slots, w.playing) if s < recent]
            last = [(s, p) for s, p in zip(w.slots, w.playing) if s >= recent]
            if len(base) < 8 or not last:
                continue
            base_med = statistics.median(base)
            peak_s, peak = max(last, key=lambda x: x[1])
            age_days = (ctx.now - g["created_ts"]) / 86400 if g.get("created_ts") else None
            small = base_med < 200 or (age_days is not None and age_days < 60)
            ratio = peak / max(base_med, 5)
            if not small or peak < 100 or ratio < 3:
                out[uid] = SignalResult(0.0, 0.3, "No sudden spike in the last 6 hours.",
                                        {"ratio": round(ratio, 2), "base_median": base_med}).clamp()
                continue
            score = 0.0 if ratio < 10 else min(1.0, math.log10(ratio) / 2)
            after = [p for s, p in last if s > peak_s][:3]
            cliff = bool(after) and min(after) < 0.2 * peak
            if cliff and score:
                score = min(1.0, score + 0.3)
            upd = g.get("updated_ts")
            explained = bool(upd and 0 <= peak_s - upd <= 12 * 3600)
            if explained:
                score *= 0.5
            detail = (f"Jumped to {peak:,} from a usual {base_med:,.0f} ({ratio:.0f}x)"
                      + (", then dropped off a cliff" if cliff else "")
                      + (" — shortly after a game update" if explained else "")
                      + ("; the game is new" if age_days is not None and age_days < 60 else "") + ".")
            out[uid] = SignalResult(score, 0.55, detail,
                                    {"ratio": round(ratio, 2), "peak": peak, "base_median": base_med,
                                     "cliff": cliff, "after_update": explained,
                                     "age_days": round(age_days, 1) if age_days else None}).clamp()
        return out


SIGNAL = SpikeSmallNew()
