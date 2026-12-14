"""Shared pieces for bot/AFK signals.

A signal is a plugin: a class with a ``name``, a ``label`` ("bot" or "afk"),
default (prior) weights, and ``compute(ctx)`` returning
``{universe_id: SignalResult}``. Each returns a 0-1 score plus a 0-1
confidence. To add a method, drop a module in ``scoring/signals/`` that
defines ``SIGNAL = YourSignal()``; it is picked up automatically.
"""

from __future__ import annotations

import bisect
import math
import statistics
from dataclasses import dataclass, field


@dataclass
class SignalResult:
    score: float               # 0 = looks normal, 1 = strongly suspicious
    confidence: float          # 0-1: how much this reading should count
    detail: str                # one plain sentence for the GUI
    values: dict = field(default_factory=dict)

    def clamp(self) -> "SignalResult":
        self.score = min(1.0, max(0.0, float(self.score)))
        self.confidence = min(1.0, max(0.0, float(self.confidence)))
        return self


class Signal:
    name = "signal"
    label = "bot"               # which side it mainly speaks to: bot | afk
    title = ""
    description = ""
    evidence = ""               # what the research says about this signal
    prior_bot = 0.0             # default weight in the bot model
    prior_afk = 0.0             # default weight in the AFK model

    def compute(self, ctx) -> dict[int, SignalResult]:
        raise NotImplementedError


class Series:
    """A game's CCU history over complete poll cycles (missing rows read as 0)."""

    __slots__ = ("slots", "playing", "visits", "favorites", "up", "down")

    def __init__(self, slots, playing, visits, favorites, up, down):
        self.slots, self.playing, self.visits = slots, playing, visits
        self.favorites, self.up, self.down = favorites, up, down

    def __len__(self):
        return len(self.slots)

    def window(self, since_ts: int) -> "Series":
        i = bisect.bisect_left(self.slots, since_ts)
        return Series(self.slots[i:], self.playing[i:], self.visits[i:], self.favorites[i:],
                      self.up[i:], self.down[i:])


def pct(values, q: float):
    s = sorted(v for v in values if v is not None)
    if not s:
        return None
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def mad(values) -> float:
    vals = [v for v in values if v is not None]
    if len(vals) < 3:
        return 0.0
    med = statistics.median(vals)
    return statistics.median(abs(v - med) for v in vals)


def size_bucket(playing: float | None) -> int:
    """Half-decade buckets: 50-158, 158-500, 500-1.6k, ... so games are compared
    with others of a similar size."""
    if not playing or playing <= 0:
        return 0
    return int(math.log10(playing) * 2)


def percentile_scores(raw: dict[int, float], sizes: dict[int, float], low_is_suspicious: bool,
                      min_bucket: int = 15) -> dict[int, float]:
    """Turn raw values into 0-1 scores by their rank among games of a similar size.
    Buckets with too few games fall back to the whole set."""
    if not raw:
        return {}
    buckets: dict[int, list[int]] = {}
    for uid in raw:
        buckets.setdefault(size_bucket(sizes.get(uid)), []).append(uid)
    everyone = sorted(raw.values())
    out = {}
    for _b, uids in buckets.items():
        ref = sorted(raw[u] for u in uids) if len(uids) >= min_bucket else everyone
        n = len(ref)
        for u in uids:
            v = raw[u]
            # Mid-rank percentile in [0, 1].
            below = bisect.bisect_left(ref, v)
            equal = bisect.bisect_right(ref, v) - below
            p = (below + 0.5 * equal) / n if n else 0.5
            out[u] = (1.0 - p) if low_is_suspicious else p
    return out


# Unless at least two bot signals are clearly up (score >= 0.6, confidence >= 0.2),
# a game's bot score is capped here (research rule: never flag on one signal).
TWO_SIGNAL_CAP = 0.45


def capped_bot_score(p: float, values: dict, labels: dict) -> float:
    """values: signal -> (score, confidence); labels: signal -> 'bot' | 'afk'."""
    strong = sum(1 for n, (s, c) in values.items() if labels.get(n) == "bot" and s >= 0.6 and c >= 0.2)
    return TWO_SIGNAL_CAP if strong < 2 and p > TWO_SIGNAL_CAP else p


def clean_counter(points, tol, confirm: int = 2, look: int = 4) -> list[tuple[int, int]]:
    """Leave out bad readings of a counter that only rises (visits, votes).

    Roblox's API now and then returns one reading far off, such as a game's whole
    visit count read as near zero, and the next poll is normal again. A real
    rollback stays down, so a drop is kept only when the next `confirm` readings
    stay below the old value; a drop that comes back within `look` readings, or
    is too new to tell, is left out. A reading that jumps up and falls straight
    back to where the counter was is left out too. `tol(value)` is the smallest
    change that counts.
    """
    pts = [(s, v) for s, v in points if v is not None]
    out: list[tuple[int, int]] = []
    for i, (s, v) in enumerate(pts):
        if out and v < out[-1][1] - tol(out[-1][1]):
            if len(out) >= 2 and v >= out[-2][1] - tol(out[-2][1]):
                out[-1] = (s, v)  # the reading before was the odd one out
                continue
            prev = out[-1][1]
            nxt = [w for _, w in pts[i + 1:i + 1 + look]]
            if len(nxt) < confirm or any(w >= prev - tol(prev) for w in nxt):
                continue  # a dip that comes back, or too soon to tell
        out.append((s, v))
    return out


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)
