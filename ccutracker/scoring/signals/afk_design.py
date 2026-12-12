"""Genre baseline: games built for idling (AFK rewards, idle/clicker/RNG).

AFK humans look like bots, so games that reward idling are compared with each
other and pushed toward the AFK label, away from the bot label. Research:
"AFK For UGC"-type games say in their own descriptions that they reward idle
time (high confidence); Hindenburg names RNG/AFK games for long sessions
(Tier 2, adversarial); Roblox's 2025 payout change admits "long, passive, or
AFK sessions" were over-rewarded (Tier 1).
"""

from __future__ import annotations

import re

from ..base import Signal, SignalResult

IDLE_HINTS = ("idle", "clicker", "incremental", "afk", "rng", "tap ", "farm")


class AfkDesign(Signal):
    name = "afk_design"
    label = "afk"
    title = "Built for idling"
    description = "The game rewards idling (AFK in its name or description, or an idle/clicker/RNG genre)."
    evidence = "AFK-for-UGC games describe it themselves (high confidence); RNG/AFK long sessions (Tier 2, adversarial)."
    prior_bot = -2.0
    prior_afk = 4.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        out = {}
        for uid, g in ctx.games.items():
            name = (g.get("name") or "").lower()
            desc = (g.get("description") or "").lower()
            flag = g.get("afk_by_name") or 0
            if flag >= 2:
                out[uid] = SignalResult(1.0, 0.9, "Has 'AFK' in its name.", {"match": "name"})
            elif flag == 1:
                out[uid] = SignalResult(0.7, 0.6, "Its description rewards idling (AFK / free UGC).",
                                        {"match": "description"})
            else:
                hit = next((h.strip() for h in IDLE_HINTS
                            if re.search(r"\b" + re.escape(h.strip()) + r"\b", name)), None)
                if hit:
                    out[uid] = SignalResult(0.5, 0.45, f"Idle-style game ('{hit}' in its name).",
                                            {"match": hit})
                elif "afk" in desc:
                    out[uid] = SignalResult(0.4, 0.4, "Mentions AFK in its description.", {"match": "desc"})
        return {u: r.clamp() for u, r in out.items()}


SIGNAL = AfkDesign()
