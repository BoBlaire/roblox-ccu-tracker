"""Overnight drops: a game losing half its players from one day to the next, and staying down.

Research (second round, 2026-12-10): Roblox's bot enforcement shows up as same-day
cliffs. Murder Mystery 2 fell 79%, 64%, 89%, 58% and 66% in its five 2026 waves,
each time landing on a floor of real players with normal playtime; Pet Simulator 99
fell 73% on 20 Aug 2026 (Rolimons history, read by hand). "The floor a game returns
to after each cliff is its human audience. Peaks reached between cliffs are suspect
until a cliff fails to come." So this scores how far a game now sits above the floor
its last cliff left. A fall that recovers within a day or two (a takedown or an
outage) isn't a cliff, and a crowd at its floor scores 0. Neither is the end of a
one-day event (Steal a Brainrot and Grow a Garden have weekly ones): the level before
a cliff must have held for several days, and "now" is the median of the last 5 days.

Works on whole days, so it can use outside history from before our tracking
(RoWatcher's, and Rolimons' used with permission). Those days count less (ctx.daily
weights), and less again if the source disagrees with our own polls. A drop across
a switch from one outside source to the other isn't counted.

Measured against the market (v8.3): every Monday all big games fall about 25% from
the weekend, and holiday ends add more (8 Sep, 30 Nov 2026). Over the top 407
games' history (2026-12-14), 65 had a 50% "cliff" by the raw rule, 26 once each
game's drop was compared with the median drop of all big games that day. So a drop
counts only beyond what the whole platform did. A day the game was offline (its
lowest count near 0: a takedown or outage) isn't a cliff either.
"""

from __future__ import annotations

import statistics
import time

from ..base import Signal, SignalResult

SOURCE_TITLES = {"rowatcher": "RoWatcher's", "rolimons": "Rolimons'"}

DAY = 86400
MIN_BEFORE = 500       # average players the day before, for a drop to count
DROP = 0.5             # the next day's average under half the level before
STAY = 0.6             # and still under 60% the day after that
HELD_DAYS = 4          # the level before is the median of these days, so a one-day spike isn't one
LOOKBACK_DAYS = 365
HALF_LIFE_DAYS = 90    # an old cliff says less about today's crowd
MARKET_MIN_LEVEL = 2000  # games this big (median held level) set the day's market move
MARKET_MIN_GAMES = 30    # fewer games than this on a day: no market correction
OUTAGE = 0.01            # lowest count under 1% of the level: offline, not a cliff


def _step(by_day: dict, day: int):
    """(level, after, later) around day, or None where a day is missing."""
    held = [by_day.get(day - k * DAY) for k in range(1, HELD_DAYS + 1)]
    after, later = by_day.get(day + DAY), by_day.get(day + 2 * DAY)
    if not (all(held) and after and later):
        return None
    return held, statistics.median(h[1] for h in held), after, later


def market_moves(all_days) -> dict[int, tuple[float, float]]:
    """{day: (median after/level, median later/level)} over the big games, capped at 1.0
    so a rising market never makes a smaller drop count."""
    acc: dict[int, list] = {}
    for days in all_days:
        by_day = {d[0]: d for d in days}
        for d in days:
            st = _step(by_day, d[0])
            if st and st[1] >= MARKET_MIN_LEVEL:
                acc.setdefault(d[0], []).append((st[2][1] / st[1], st[3][1] / st[1]))
    return {day: (min(1.0, statistics.median(a for a, _ in v)), min(1.0, statistics.median(b for _, b in v)))
            for day, v in acc.items() if len(v) >= MARKET_MIN_GAMES}


def find_cliffs(days: list[tuple], market: dict | None = None) -> list[dict]:
    """Days d where avg(d+1) < 0.5 x L x m1 and avg(d+2) < 0.6 x L x m2, where L is the
    median of the HELD_DAYS days before d and m1, m2 the market's move those days (1.0
    without one). The day itself is skipped: the drop lands part-way through it."""
    by_day = {d[0]: d for d in days}
    market = market or {}
    out, skip_until = [], 0
    for d in days:
        day = d[0]
        if day < skip_until:
            continue
        st = _step(by_day, day)
        if not st:
            continue
        held, level, after, later = st
        if level < MIN_BEFORE:
            continue
        if after[2] is not None and after[2] < OUTAGE * level:
            continue  # offline that day (takedown or outage)
        m1, m2 = market.get(day, (1.0, 1.0))
        window = held + [d, after, later]
        # Two outside sources can sit at different levels; a switch between them isn't a drop.
        if len({w[5] for w in window if len(w) > 5} - {"own"}) > 1:
            continue
        if after[1] < DROP * level * m1 and later[1] < STAY * level * m2:
            floor_days = [by_day[day + k * DAY][1] for k in range(1, 8) if day + k * DAY in by_day]
            weakest = min(window, key=lambda w: w[4])
            out.append({"day": day, "before": level, "after": after[1], "market": m1,
                        "floor": statistics.median(floor_days), "weight": weakest[4],
                        "source": weakest[5] if len(weakest) > 5 else "own"})
            skip_until = day + 4 * DAY
    return out


class HistoryCliff(Signal):
    name = "history_cliff"
    label = "bot"
    title = "Above the floor of its last overnight drop"
    description = ("Whether the game lost half its players overnight and stayed down (how Roblox's bot "
                   "removals look), and how far above that floor it sits now.")
    evidence = ("MM2's five 2026 bot waves and PS99's August drop all ended in same-day cliffs to a floor "
                "of real players (Rolimons history, read by hand, 2026-12-10). Thresholds come from those "
                "few games. A game can also regrow honestly after a cliff, so old cliffs count less.")
    prior_bot = 3.0
    prior_afk = 0.0

    def compute(self, ctx) -> dict[int, SignalResult]:
        out = {}
        since = ctx.now - LOOKBACK_DAYS * DAY
        per_game = {uid: [d for d in ctx.daily(uid) if d[0] >= since] for uid in ctx.games}
        market = market_moves(per_game.values())
        for uid, days in per_game.items():
            if len(days) < 14:
                continue
            cliffs = find_cliffs(days, market)
            hist_w = sum(d[4] for d in days) / len(days)
            if not cliffs:
                out[uid] = SignalResult(0.0, 0.25 * hist_w,
                                        f"No overnight drop of half or more in {len(days)} days of history.",
                                        {"days": len(days), "cliffs": 0}).clamp()
                continue
            last = cliffs[-1]
            now_avg = statistics.median(d[1] for d in days[-5:])
            ratio = now_avg / max(last["floor"], 1.0)
            score = min(1.0, max(0.0, (ratio - 1.3) / 1.7))     # 1.3x the floor -> 0, 3x -> 1
            age_days = (ctx.now - last["day"]) / DAY
            conf = 0.5 * 0.5 ** (age_days / HALF_LIFE_DAYS) * last["weight"] * min(1.0, 0.7 + 0.15 * len(cliffs))
            when = time.strftime("%b %d", time.gmtime(last["day"]))
            fell = 1 - last["after"] / last["before"]
            mkt = (f", while big games overall fell {1 - last['market']:.0%}" if last["market"] < 0.95 else "")
            detail = (f"Fell {fell:.0%} overnight on {when} (from about {last['before']:,.0f} a day to {last['after']:,.0f}{mkt}); "
                      f"now {ratio:.1f}x the floor it settled on"
                      + (f"; {len(cliffs)} such drops in the last year" if len(cliffs) > 1 else "")
                      + (f" (from {SOURCE_TITLES.get(last['source'], 'outside')} history)" if last["weight"] < 1
                         and last["source"] != "own" else "") + ".")
            out[uid] = SignalResult(score, conf, detail,
                                    {"cliffs": len(cliffs), "last_cliff": last["day"], "floor": round(last["floor"]),
                                     "ratio": round(ratio, 2), "history_weight": round(last["weight"], 3)}).clamp()
        return out


SIGNAL = HistoryCliff()
