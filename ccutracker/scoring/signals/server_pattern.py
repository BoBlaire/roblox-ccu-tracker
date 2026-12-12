"""Server-list patterns from the sampler: share of full servers, and unusually
uniform ping and fps (bots often run from the same hosts and regions).

Research: no documented case anywhere for these patterns (2026-12-10), and the
server list is incomplete and biased toward long-lived servers. Kept at low
confidence; only the biggest games are sampled.
"""

from __future__ import annotations

from ..base import Signal, SignalResult, percentile_scores


class ServerPattern(Signal):
    name = "server_pattern"
    label = "bot"
    title = "Uniform servers"
    description = "Sampled public servers that are unusually full or have unusually uniform ping and fps."
    evidence = "No documented case (research 2026-12-10). Untested idea, low confidence."
    prior_bot = 2.5
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        rows = ctx.conn.execute(
            "SELECT s.* FROM server_samples s JOIN (SELECT universe_id, MAX(ts) ts FROM server_samples "
            "WHERE ts >= ? GROUP BY universe_id) m ON m.universe_id = s.universe_id AND m.ts = s.ts "
            "WHERE s.servers_seen >= 20", (ctx.now - 6 * 3600,)).fetchall()
        if len(rows) < 5:
            return {}
        full, ping_cv, fps_cv, modal = {}, {}, {}, {}
        for r in rows:
            uid = r["universe_id"]
            full[uid] = r["full_share"] or 0.0
            modal[uid] = r["modal_count_share"] or 0.0
            if r["ping_mean"]:
                ping_cv[uid] = (r["ping_std"] or 0) / r["ping_mean"]
            if r["fps_mean"]:
                fps_cv[uid] = (r["fps_std"] or 0) / r["fps_mean"]
        same = {u: 1.0 for u in full}  # compare across all sampled games, not by size
        s_full = percentile_scores(full, same, low_is_suspicious=False)
        s_ping = percentile_scores(ping_cv, same, low_is_suspicious=True)
        s_fps = percentile_scores(fps_cv, same, low_is_suspicious=True)
        out = {}
        for r in rows:
            uid = r["universe_id"]
            parts = [s_full.get(uid), s_ping.get(uid), s_fps.get(uid)]
            parts = [p for p in parts if p is not None]
            score = sum(parts) / len(parts)
            out[uid] = SignalResult(
                score, 0.2,
                f"{full[uid]:.0%} of {r['servers_seen']} sampled servers full; ping spread "
                f"{ping_cv.get(uid, 0):.2f}, fps spread {fps_cv.get(uid, 0):.3f} (relative).",
                {"servers": r["servers_seen"], "full_share": full[uid], "ping_cv": ping_cv.get(uid),
                 "fps_cv": fps_cv.get(uid), "modal_count_share": modal[uid]},
            ).clamp()
        return out


SIGNAL = ServerPattern()
