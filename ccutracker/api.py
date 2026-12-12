"""Polite client for Roblox's public, unauthenticated web endpoints.

* One rate limiter per endpoint group, spaced to the configured requests/min.
* Reads Roblox's ``x-ratelimit-remaining`` / ``x-ratelimit-reset`` headers and
  waits for the window to reset before it runs out.
* On 429 or 5xx: honours ``retry-after``, otherwise backs off exponentially.
* Every wait checks the stop event, so a stop is never stuck behind a sleep.
* Responses are checked against the shape the tracker expects (shapes.py);
  a changed shape raises ShapeError instead of storing garbage.
"""

from __future__ import annotations

import json
import logging
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field

from . import shapes

log = logging.getLogger("api")

EXPLORE_SORTS = "https://apis.roblox.com/explore-api/v1/get-sorts"
OMNI_SEARCH = "https://apis.roblox.com/search-api/omni-search"
GAMES = "https://games.roblox.com/v1/games"
VOTES = "https://games.roblox.com/v1/games/votes"
ICONS = "https://thumbnails.roblox.com/v1/games/icons"
SERVERS = "https://games.roblox.com/v1/games/{place_id}/servers/Public"

POLL_FIELDS = "id,rootPlaceId,name,playing,visits,maxPlayers,created,updated,favoritedCount,creator,genre,genre_l1,genre_l2"


class ApiError(Exception):
    def __init__(self, endpoint: str, message: str, status: int | None = None):
        super().__init__(f"{endpoint}: {message}")
        self.endpoint = endpoint
        self.status = status


class ShapeError(ApiError):
    pass


class Stopped(Exception):
    """Raised when the stop event is set during a wait."""


@dataclass
class RateLimiter:
    """Spaces requests to ``per_minute`` and respects the server's own window."""

    name: str
    per_minute: float
    stop: threading.Event
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _next_at: float = 0.0
    blocked_until: float = 0.0
    last_limit: str | None = None
    last_remaining: int | None = None
    last_reset: int | None = None
    backoff_level: int = 0

    def wait_turn(self) -> None:
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next_at, self.blocked_until)
            self._next_at = start + 60.0 / max(self.per_minute, 0.01)
        delay = start - time.monotonic()
        if delay > 0 and self.stop.wait(delay):
            raise Stopped()

    def note_headers(self, headers) -> None:
        limit = headers.get("x-ratelimit-limit")
        remaining = headers.get("x-ratelimit-remaining")
        reset = headers.get("x-ratelimit-reset")
        if limit:
            self.last_limit = limit
        try:
            self.last_remaining = int(remaining) if remaining is not None else None
            self.last_reset = int(reset) if reset is not None else None
        except ValueError:
            return
        # Keep one request in reserve: when the window is nearly used up,
        # wait for it to reset rather than walking into a 429.
        if self.last_remaining is not None and self.last_remaining <= 1 and self.last_reset:
            with self._lock:
                self.blocked_until = max(self.blocked_until, time.monotonic() + self.last_reset + 1)

    def backoff(self, retry_after: float | None) -> float:
        """Block this endpoint after a 429/5xx and return the wait in seconds."""
        self.backoff_level = min(self.backoff_level + 1, 6)
        if retry_after is not None:
            wait = max(retry_after, 1.0) + random.uniform(0, 1.5)
        else:
            wait = backoff_delay(self.backoff_level)
        with self._lock:
            self.blocked_until = max(self.blocked_until, time.monotonic() + wait)
        return wait

    def success(self) -> None:
        self.backoff_level = 0

    def status(self) -> dict:
        return {
            "per_minute": self.per_minute,
            "limit": self.last_limit,
            "remaining": self.last_remaining,
            "reset": self.last_reset,
            "backoff_level": self.backoff_level,
            "blocked_for": max(0.0, round(self.blocked_until - time.monotonic(), 1)),
        }


def backoff_delay(level: int, base: float = 15.0, cap: float = 600.0) -> float:
    """Exponential backoff: 15 s, 30 s, 60 s ... capped at 10 min, plus jitter."""
    level = max(1, level)
    return min(cap, base * (2 ** (level - 1))) + random.uniform(0, base / 3)


def chunked(items, size: int):
    """Split a list into batches of at most ``size``."""
    if size <= 0:
        raise ValueError("size must be positive")
    items = list(items)
    for i in range(0, len(items), size):
        yield items[i:i + size]


class RobloxClient:
    def __init__(self, cfg, stop: threading.Event, stats_sink=None, opener=None):
        self.stop = stop
        self.user_agent = cfg.get("general", "user_agent")
        p, c, s = cfg.section("poller"), cfg.section("crawler"), cfg.section("sampler")
        self.limiters = {
            "games": RateLimiter("games", p["requests_per_minute"], stop),
            "votes": RateLimiter("votes", p["votes_requests_per_minute"], stop),
            "icons": RateLimiter("icons", p["icons_requests_per_minute"], stop),
            "explore": RateLimiter("explore", c["explore_requests_per_minute"], stop),
            "search": RateLimiter("search", c["search_requests_per_minute"], stop),
            "servers": RateLimiter("servers", s["requests_per_minute"], stop),
        }
        self.session_id = str(uuid.uuid4())
        self.stats_sink = stats_sink  # callable(endpoint, kind, ms)
        self._opener = opener or urllib.request.urlopen
        self.max_attempts = 5

    # -- low level -----------------------------------------------------
    def _record(self, endpoint: str, kind: str, ms: int) -> None:
        if self.stats_sink:
            try:
                self.stats_sink(endpoint, kind, ms)
            except Exception:
                log.debug("stats sink failed", exc_info=True)

    def get_json(self, endpoint: str, url: str, params: dict | None = None):
        limiter = self.limiters[endpoint]
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        last_error: ApiError | None = None
        for _attempt in range(self.max_attempts):
            limiter.wait_turn()
            t0 = time.monotonic()
            req = urllib.request.Request(url, headers={"User-Agent": self.user_agent,
                                                       "Accept": "application/json"})
            try:
                with self._opener(req, timeout=20) as resp:
                    body = resp.read()
                    limiter.note_headers(resp.headers)
                ms = int((time.monotonic() - t0) * 1000)
            except urllib.error.HTTPError as e:
                ms = int((time.monotonic() - t0) * 1000)
                limiter.note_headers(e.headers or {})
                if e.code == 429 or 500 <= e.code < 600:
                    ra = _retry_after(e.headers)
                    wait = limiter.backoff(ra)
                    self._record(endpoint, "rate_limited" if e.code == 429 else "error", ms)
                    log.warning("%s HTTP %s, backing off %.0fs", endpoint, e.code, wait)
                    last_error = ApiError(endpoint, f"HTTP {e.code}", e.code)
                    continue
                self._record(endpoint, "error", ms)
                raise ApiError(endpoint, f"HTTP {e.code}: {_short(e)}", e.code) from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                ms = int((time.monotonic() - t0) * 1000)
                self._record(endpoint, "error", ms)
                wait = limiter.backoff(None)
                log.warning("%s network error (%s), retrying in %.0fs", endpoint, e, wait)
                last_error = ApiError(endpoint, f"network: {e}")
                continue
            try:
                data = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                self._record(endpoint, "shape", ms)
                raise ShapeError(endpoint, "response was not JSON") from None
            limiter.success()
            self._record(endpoint, "ok", ms)
            return data
        raise last_error or ApiError(endpoint, "gave up")

    # -- endpoints -------------------------------------------------------
    def explore_sorts(self, device: str | None, country: str | None, page_token: str | None):
        params = {"sessionId": self.session_id}
        if device:
            params["device"] = device
        if country:
            params["country"] = country
        if page_token:
            params["sortsPageToken"] = page_token
        data = self.get_json("explore", EXPLORE_SORTS, params)
        return shapes.check_explore(data, self._shape_fail)

    def search(self, query: str, page_token: str | None):
        params = {"searchQuery": query, "sessionId": self.session_id, "pageType": "games"}
        if page_token:
            params["pageToken"] = page_token
        data = self.get_json("search", OMNI_SEARCH, params)
        return shapes.check_search(data, self._shape_fail)

    def games(self, universe_ids: list[int], fields: str | None = POLL_FIELDS):
        if len(universe_ids) > 50:
            raise ValueError("games endpoint takes at most 50 ids")
        params = {"universeIds": ",".join(str(i) for i in universe_ids)}
        if fields:
            params["fields"] = fields
        data = self.get_json("games", GAMES, params)
        return shapes.check_games(data, self._shape_fail)

    def games_full(self, universe_ids: list[int]):
        """All fields, including description (used for the daily metadata refresh)."""
        return self.games(universe_ids, fields=None)

    def votes(self, universe_ids: list[int]):
        if len(universe_ids) > 100:
            raise ValueError("votes endpoint takes at most 100 ids")
        data = self.get_json("votes", VOTES, {"universeIds": ",".join(map(str, universe_ids))})
        return shapes.check_votes(data, self._shape_fail)

    def icons(self, universe_ids: list[int], size: str = "150x150"):
        if len(universe_ids) > 100:
            raise ValueError("icons endpoint takes at most 100 ids")
        data = self.get_json("icons", ICONS, {"universeIds": ",".join(map(str, universe_ids)),
                                              "size": size, "format": "Webp",
                                              "isCircular": "false"})
        return shapes.check_icons(data, self._shape_fail)

    def servers(self, place_id: int, cursor: str | None = None, limit: int = 100):
        params = {"limit": limit, "sortOrder": "Desc", "excludeFullGames": "false"}
        if cursor:
            params["cursor"] = cursor
        data = self.get_json("servers", SERVERS.format(place_id=int(place_id)), params)
        return shapes.check_servers(data, self._shape_fail)

    def _shape_fail(self, endpoint: str, problem: str) -> None:
        self._record(endpoint, "shape", 0)
        shapes.report(endpoint, problem)

    def limiter_status(self) -> dict:
        return {name: lim.status() for name, lim in self.limiters.items()}


def _retry_after(headers) -> float | None:
    if not headers:
        return None
    v = headers.get("retry-after")
    try:
        return float(v) if v is not None else None
    except ValueError:
        return None


def _short(e: urllib.error.HTTPError) -> str:
    try:
        return e.read(300).decode("utf-8", "replace")
    except Exception:
        return ""
