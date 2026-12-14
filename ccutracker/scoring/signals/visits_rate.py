"""New visits per CCU-hour.

Each join adds a visit, so visits per CCU-hour is roughly 60 / mean session
minutes (about 2.7 at 22-minute sessions). A low value means long sessions:
AFK humans or idle bots. Research: Roblox's own example shows bot joins do
create visits (DevForum 4820656, Tier 1), so this measures session length,
not bots. Bots hopping between games push it *up*. Counts mostly toward AFK.
"""

from __future__ import annotations

import statistics

from ..base import Signal, SignalResult, percentile_scores, clean_counter


class VisitsRate(Signal):
    name = "visits_rate"
    label = "afk"
    title = "Few new visits per player-hour"
    description = "New visits per hour of players online. Low means very long sessions (AFK or idle accounts)."
    evidence = "Inference from Roblox's visits example (Tier 1) and Hindenburg's long-session data (Tier 2, adversarial). No published threshold."
    prior_bot = 0.5
    prior_afk = 3.5

    def compute(self, ctx) -> dict[int, SignalResult]:
        since = ctx.now - 24 * 3600
        raw, meta = {}, {}
        for uid in ctx.games:
            full = ctx.series(uid)
            # Cleaned over the whole series, so a bad reading at the window's edge has neighbours.
            good = dict(clean_counter(zip(full.slots, full.visits), lambda a: max(100, 0.0005 * a)))
            w = full.window(since)
            pts = [(s, p, good[s]) for s, p in zip(w.slots, w.playing) if s in good]
            if len(pts) < 8:
                continue
            hours = (pts[-1][0] - pts[0][0]) / 3600
            if hours < 4:
                continue
            dv = pts[-1][2] - pts[0][2]
            mean_p = statistics.fmean(p for _, p, _ in pts)
            if mean_p < ctx.min_ccu or dv < 0:
                continue  # decreases are enforcement markers, handled by vote_gap
            rate = dv / (mean_p * hours)
            raw[uid] = rate
            meta[uid] = (rate, hours)
        scores = percentile_scores(raw, ctx.sizes(), low_is_suspicious=True)
        out = {}
        for uid, s in scores.items():
            rate, hours = meta[uid]
            sess = 60 / rate if rate > 0 else None
            out[uid] = SignalResult(
                s, 0.5 * min(1.0, hours / 24),
                f"{rate:.2f} new visits per player-hour"
                + (f" (about {sess:.0f}-minute sessions)" if sess and sess < 10000 else "")
                + f"; lower than {s:.0%} of similar-size games.",
                {"visits_per_ccu_hour": round(rate, 4), "hours": round(hours, 1),
                 "implied_session_min": round(sess, 1) if sess else None},
            ).clamp()
        return out


SIGNAL = VisitsRate()
