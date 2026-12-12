"""Votes moving without traffic, and enforcement rollbacks.

Research: the one staff-confirmed Roblox case found from aggregate data was a
game getting 506 downvotes in a day against a flat baseline while visits and
CCU were normal ("I confirmed your experience was affected by a bot attack",
DevForum 4730883, Tier 1 for the staff reply). Since 2026-08-19 Roblox rolls
back votes from bot accounts and corrects visits, so a *decrease* in votes or
visits marks enforcement against that game (DevForum 4820656, Tier 1).
"""

from __future__ import annotations

import math
import statistics

from ..base import Signal, SignalResult


def _daily(slots, values):
    """Last known value per day (UTC)."""
    out = {}
    for s, v in zip(slots, values):
        if v is not None:
            out[s // 86400] = v
    return out


class VoteGap(Signal):
    name = "vote_gap"
    label = "bot"
    title = "Votes without traffic / rollbacks"
    description = "Likes or dislikes surging with no matching rise in visits, or Roblox rolling back votes/visits (enforcement)."
    evidence = "One staff-confirmed vote-bot case (Tier 1, 2026). Rollbacks follow Roblox's 2026-08-19 bot enforcement (Tier 1)."
    prior_bot = 5.0
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        out = {}
        for uid in ctx.games:
            w = ctx.series(uid)
            votes = [(u + d) if u is not None and d is not None else None for u, d in zip(w.up, w.down)]
            known_v = [(s, v) for s, v in zip(w.slots, votes) if v is not None]
            known_vis = [(s, v) for s, v in zip(w.slots, w.visits) if v is not None]
            if len(known_v) < 3:
                continue
            # Enforcement: counters going down.
            drops = []
            for (s0, a), (s1, b) in zip(known_v, known_v[1:]):
                if b < a - max(50, 0.001 * a):
                    drops.append(("votes", s1, a - b))
            for (s0, a), (s1, b) in zip(known_vis, known_vis[1:]):
                if b < a - max(100, 0.0005 * a):
                    drops.append(("visits", s1, a - b))
            # Daily vote change per visit change, today against earlier days.
            dv = _daily(w.slots, votes)
            dvis = _daily(w.slots, w.visits)
            days = sorted(set(dv) & set(dvis))
            ratios = []
            for d0, d1 in zip(days, days[1:]):
                vv, vis = dv[d1] - dv[d0], dvis[d1] - dvis[d0]
                if vis > 0 and vv >= 0:
                    ratios.append((d1, vv, vv / vis))
            score, detail, vals = 0.0, "Votes move in step with visits.", {}
            if len(ratios) >= 2:
                *hist, (d_last, vv_last, r_last) = ratios
                base = statistics.median(r for _, _, r in hist)
                rel = r_last / base if base > 0 else (10.0 if vv_last > 100 else 1.0)
                vals = {"votes_per_visit_today": r_last, "usual": base, "relative": round(rel, 2)}
                if rel >= 5 and vv_last >= 100:
                    score = min(1.0, 0.5 + math.log10(rel / 5))
                    detail = f"Votes per visit {rel:.0f}x its usual rate today ({vv_last:,} votes)."
            if drops:
                kinds = sorted({k for k, _, _ in drops})
                score = max(score, 0.6)
                detail = (f"Roblox rolled back {' and '.join(kinds)} "
                          f"({sum(n for _, _, n in drops):,} removed): enforcement against bot traffic. " + detail)
                vals["rollbacks"] = [{"kind": k, "ts": s, "amount": n} for k, s, n in drops]
            conf = 0.6 if (len(ratios) >= 2 or drops) else 0.2
            out[uid] = SignalResult(score, conf, detail, vals).clamp()
        return out


SIGNAL = VoteGap()
