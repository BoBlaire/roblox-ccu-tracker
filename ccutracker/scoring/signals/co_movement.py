"""Crowds moving between games: one game losing a block of players in the same
poll (or the next) that another game gains a similar block.

Research: DevForum raid reports describe bots leaving one game and arriving in
the next ("Bomb Troll Tower ... then the bots moved to Slayer Infinity",
2026-05-02, Tier 4), and about 60 bots leaving a game at once after bans
(Tier 4). Medium-low confidence; coincidences happen at hour boundaries.
"""

from __future__ import annotations

from collections import defaultdict

from ..base import Signal, SignalResult


class CoMovement(Signal):
    name = "co_movement"
    label = "bot"
    title = "Crowd moved between games"
    description = "A block of players leaving one game while a similar block arrives in another at the same time."
    evidence = "Raid reports of bots moving game to game (Tier 4, 2026). No tested threshold."
    prior_bot = 5.0
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        since = ctx.now - 24 * 3600
        drops, rises = defaultdict(list), defaultdict(list)
        for uid in ctx.games:
            w = ctx.series(uid).window(since)
            p = w.playing
            for i in range(1, len(p)):
                d, prev = p[i] - p[i - 1], p[i - 1]
                if d <= -max(200, 0.5 * prev):
                    drops[w.slots[i]].append((uid, -d))
                elif d >= max(200, 1.0 * max(prev, 1)):
                    rises[w.slots[i]].append((uid, d))
        pairs = defaultdict(list)
        for slot, ds in drops.items():
            candidates = rises.get(slot, []) + rises.get(slot + ctx.interval, [])
            for a, da in ds:
                for b, db_ in candidates:
                    if a != b and 0.6 <= db_ / da <= 1.6:
                        pairs[a].append((b, slot, da, db_))
                        pairs[b].append((a, slot, da, db_))
        out = {}
        names = {u: (ctx.games[u].get("name") or str(u)) for u in ctx.games}
        for uid in ctx.games:
            ps = pairs.get(uid, [])
            if not ps:
                out[uid] = SignalResult(0.0, 0.3, "No matching crowd moves with other games in 24h.", {}).clamp()
                continue
            score = min(1.0, 0.55 + 0.2 * (len(ps) - 1))
            other, slot, da, db_ = ps[0]
            out[uid] = SignalResult(
                score, 0.45,
                f"{len(ps)} matching crowd move{'s' if len(ps) > 1 else ''} in 24h, e.g. {da:,} left "
                f"one game as {db_:,} arrived in the other ({names.get(other, other)}).",
                {"pairs": [{"other": o, "slot": s, "left": x, "arrived": y} for o, s, x, y in ps[:10]]},
            ).clamp()
        return out


SIGNAL = CoMovement()
