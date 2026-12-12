"""Favorites and likes per player online, against similar-size games.

Bots that only sit in servers add CCU without adding favorites or likes.
Research: no documented case for this ratio (untested idea); since
2026-08-19 Roblox rolls back votes from bot accounts but favorites are not on
that list (DevForum 4820656, Tier 1). Low confidence.
"""

from __future__ import annotations

from ..base import Signal, SignalResult, percentile_scores


class EngagementRatio(Signal):
    name = "engagement_ratio"
    label = "bot"
    title = "Few favorites/likes for its size"
    description = "Favorites plus likes per player online, compared with games of a similar size."
    evidence = "No documented case anywhere (research 2026-12-10). Kept at low confidence."
    prior_bot = 2.5
    prior_afk = 0.5

    def compute(self, ctx) -> dict[int, SignalResult]:
        raw, meta = {}, {}
        for uid, g in ctx.games.items():
            fav, up = g.get("favorites"), g.get("up_votes")
            size = ctx.size(uid)
            if fav is None or up is None or size < ctx.min_ccu:
                continue
            ratio = (fav + up) / size
            raw[uid] = ratio
            meta[uid] = (fav, up, size)
        scores = percentile_scores(raw, ctx.sizes(), low_is_suspicious=True)
        out = {}
        for uid, s in scores.items():
            fav, up, size = meta[uid]
            out[uid] = SignalResult(
                s, 0.3,
                f"{raw[uid]:,.0f} favorites+likes per player online; fewer than {s:.0%} of similar-size games.",
                {"ratio": round(raw[uid], 2), "favorites": fav, "up_votes": up, "playing": size},
            ).clamp()
        return out


SIGNAL = EngagementRatio()
