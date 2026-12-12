"""Step jumps: CCU rising or falling in sudden blocks between polls.

Real games change smoothly except around updates and events. Jumps within 3
hours after the game's own update are ignored; jumps close to a whole number
of full servers count extra. Research: no documented Roblox case for exact
server-size multiples (untested idea); sudden unexplained steps are part of
the documented raid pattern (DevForum, Tier 4). Low-medium confidence.
"""

from __future__ import annotations

import math

from ..base import Signal, SignalResult, mad


class StepJumps(Signal):
    name = "step_jumps"
    label = "bot"
    title = "Sudden step jumps"
    description = "Jumps between 15-minute polls far larger than the game's normal movement, not explained by an update."
    evidence = "Raid reports describe sudden steps (Tier 4). Multiples of server size: no documented case."
    prior_bot = 3.0
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        since = ctx.now - 48 * 3600
        out = {}
        for uid, g in ctx.games.items():
            w = ctx.series(uid).window(since)
            p = w.playing
            if len(p) < 12:
                continue
            deltas = [b - a for a, b in zip(p, p[1:])]
            scale = mad(deltas)
            upd = g.get("updated_ts")
            maxp = g.get("max_players") or 0
            weighted, jumps, blocky = 0.0, 0, 0
            for i, d in enumerate(deltas):
                prev = p[i]
                thresh = max(6 * scale, 0.25 * prev, 30)
                if abs(d) <= thresh:
                    continue
                t = w.slots[i + 1]
                if upd and 0 <= t - upd <= 3 * 3600:
                    continue  # explained by the game's own update
                jumps += 1
                wgt = 1.0
                if maxp >= 2 and abs(d) >= 2 * maxp:
                    rem = abs(d) % maxp
                    if min(rem, maxp - rem) <= 0.03 * maxp:
                        wgt = 1.5
                        blocky += 1
                weighted += wgt
            score = 1 - math.exp(-weighted / 3)
            if jumps == 0:
                detail = "No unexplained jumps in the last 48 hours."
            else:
                detail = (f"{jumps} unexplained jump{'s' if jumps != 1 else ''} in 48h"
                          + (f", {blocky} in whole-server blocks" if blocky else "") + ".")
            out[uid] = SignalResult(score, 0.35 if len(p) >= 96 else 0.2, detail,
                                    {"jumps": jumps, "server_blocks": blocky,
                                     "typical_move": scale}).clamp()
        return out


SIGNAL = StepJumps()
