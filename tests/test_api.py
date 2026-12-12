"""api.py: batching, backoff, the rate limiter and get_json's retry handling.

No real sleeping and no network: time.monotonic is replaced by a fake clock,
the stop event by a fake whose wait() advances that clock, and the HTTP opener
by a stub.
"""

from __future__ import annotations

import email.message
import io
import threading
import unittest
import urllib.error
from unittest import mock

try:
    from . import helpers
except ImportError:  # discovered with tests/ as the top-level directory
    import helpers

from ccutracker import api


class FakeClock:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


class FakeStop:
    """Stands in for threading.Event: wait() records the timeout and moves the clock."""

    def __init__(self, clock: FakeClock, stop_now: bool = False):
        self.clock = clock
        self.waits: list[float] = []
        self.stop_now = stop_now

    def wait(self, timeout=None) -> bool:
        self.waits.append(timeout)
        if self.stop_now:
            return True
        self.clock.t += timeout or 0
        return False

    def is_set(self) -> bool:
        return self.stop_now


def http_headers(**pairs) -> email.message.Message:
    """Case-insensitive headers like a real HTTP response (keys use '-' for '_')."""
    m = email.message.Message()
    for k, v in pairs.items():
        m[k.replace("_", "-")] = str(v)
    return m


class ChunkedTests(unittest.TestCase):
    def test_size_50_with_remainder(self):
        items = list(range(120))
        batches = list(api.chunked(items, 50))
        self.assertEqual([len(b) for b in batches], [50, 50, 20])
        self.assertEqual([x for b in batches for x in b], items)

    def test_size_100_with_remainder(self):
        items = list(range(250))
        batches = list(api.chunked(items, 100))
        self.assertEqual([len(b) for b in batches], [100, 100, 50])
        self.assertEqual([x for b in batches for x in b], items)

    def test_exact_multiple_has_no_empty_tail(self):
        self.assertEqual([len(b) for b in api.chunked(range(100), 50)], [50, 50])
        self.assertEqual([len(b) for b in api.chunked(range(100), 100)], [100])

    def test_smaller_than_one_batch(self):
        self.assertEqual(list(api.chunked([7, 8, 9], 50)), [[7, 8, 9]])

    def test_empty_input(self):
        self.assertEqual(list(api.chunked([], 50)), [])
        self.assertEqual(list(api.chunked(iter(()), 100)), [])

    def test_accepts_any_iterable(self):
        batches = list(api.chunked((i * i for i in range(5)), 2))
        self.assertEqual(batches, [[0, 1], [4, 9], [16]])

    def test_non_positive_size_rejected(self):
        with self.assertRaises(ValueError):
            list(api.chunked([1, 2], 0))
        with self.assertRaises(ValueError):
            list(api.chunked([1, 2], -5))


class BackoffDelayTests(unittest.TestCase):
    def test_exponential_without_jitter(self):
        with mock.patch.object(api.random, "uniform", return_value=0.0):
            delays = [api.backoff_delay(level) for level in range(1, 7)]
        self.assertEqual(delays, [15.0, 30.0, 60.0, 120.0, 240.0, 480.0])

    def test_level_below_one_treated_as_one(self):
        with mock.patch.object(api.random, "uniform", return_value=0.0):
            self.assertEqual(api.backoff_delay(0), 15.0)
            self.assertEqual(api.backoff_delay(-3), 15.0)

    def test_capped_at_600_plus_jitter(self):
        base = 15.0
        for level in (6, 7, 8, 10, 20, 60):
            for _ in range(50):
                d = api.backoff_delay(level)
                self.assertGreaterEqual(d, min(600.0, base * 2 ** (level - 1)))
                self.assertLessEqual(d, 600.0 + base / 3)
        with mock.patch.object(api.random, "uniform", return_value=0.0):
            self.assertEqual(api.backoff_delay(100), 600.0)

    def test_jitter_is_bounded_by_a_third_of_base(self):
        for _ in range(200):
            d = api.backoff_delay(2, base=30.0, cap=10_000)
            self.assertGreaterEqual(d, 60.0)
            self.assertLessEqual(d, 70.0)

    def test_grows_with_level_even_with_jitter(self):
        # Jitter (at most base/3) is smaller than the gap between levels.
        for level in range(1, 6):
            self.assertLess(api.backoff_delay(level), api.backoff_delay(level + 1))


class RateLimiterTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock(1000.0)
        patcher = mock.patch.object(api.time, "monotonic", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        jitter = mock.patch.object(api.random, "uniform", return_value=0.0)
        jitter.start()
        self.addCleanup(jitter.stop)
        self.stop = FakeStop(self.clock)
        self.lim = api.RateLimiter("games", 60, self.stop)  # one request per second

    def test_first_request_does_not_wait(self):
        self.lim.wait_turn()
        self.assertEqual(self.stop.waits, [])

    def test_requests_are_spaced_to_per_minute(self):
        for _ in range(4):
            self.lim.wait_turn()
        self.assertEqual(len(self.stop.waits), 3)
        for w in self.stop.waits:
            self.assertAlmostEqual(w, 1.0)
        self.assertAlmostEqual(self.clock.t, 1003.0)

    def test_stop_during_wait_raises_stopped(self):
        stop = threading.Event()
        stop.set()  # wait() returns True at once: no real sleep
        lim = api.RateLimiter("games", 1, stop)
        lim.wait_turn()  # first one has no wait
        with self.assertRaises(api.Stopped):
            lim.wait_turn()

    def test_note_headers_parses_limit_remaining_reset(self):
        self.lim.note_headers(http_headers(x_ratelimit_limit="300, 300;w=60",
                                           x_ratelimit_remaining=42, x_ratelimit_reset=17))
        self.assertEqual(self.lim.last_limit, "300, 300;w=60")
        self.assertEqual(self.lim.last_remaining, 42)
        self.assertEqual(self.lim.last_reset, 17)
        self.assertEqual(self.lim.blocked_until, 0.0)  # plenty left: no block

    def test_note_headers_is_case_insensitive_like_http(self):
        h = email.message.Message()
        h["X-RateLimit-Remaining"] = "5"
        h["X-RateLimit-Reset"] = "9"
        self.lim.note_headers(h)
        self.assertEqual((self.lim.last_remaining, self.lim.last_reset), (5, 9))

    def test_nearly_used_window_blocks_until_reset(self):
        self.lim.note_headers(http_headers(x_ratelimit_remaining=1, x_ratelimit_reset=30))
        self.assertAlmostEqual(self.lim.blocked_until, 1000.0 + 30 + 1)
        self.lim.wait_turn()
        self.assertEqual(len(self.stop.waits), 1)
        self.assertAlmostEqual(self.stop.waits[0], 31.0)

    def test_zero_remaining_also_blocks(self):
        self.lim.note_headers(http_headers(x_ratelimit_remaining=0, x_ratelimit_reset=12))
        self.assertAlmostEqual(self.lim.blocked_until, 1013.0)

    def test_missing_or_bad_headers_do_not_raise_or_block(self):
        self.lim.note_headers({})
        self.assertIsNone(self.lim.last_remaining)
        self.assertIsNone(self.lim.last_reset)
        self.lim.note_headers({"x-ratelimit-remaining": "lots", "x-ratelimit-reset": "soon"})
        self.assertEqual(self.lim.blocked_until, 0.0)

    def test_block_never_moves_earlier(self):
        self.lim.note_headers(http_headers(x_ratelimit_remaining=0, x_ratelimit_reset=50))
        self.lim.note_headers(http_headers(x_ratelimit_remaining=0, x_ratelimit_reset=5))
        self.assertAlmostEqual(self.lim.blocked_until, 1051.0)

    def test_backoff_honours_retry_after(self):
        wait = self.lim.backoff(30.0)
        self.assertEqual(wait, 30.0)
        self.assertAlmostEqual(self.lim.blocked_until, 1030.0)
        self.assertEqual(self.lim.backoff_level, 1)
        self.lim.wait_turn()
        self.assertAlmostEqual(self.stop.waits[-1], 30.0)

    def test_retry_after_has_a_one_second_floor(self):
        self.assertEqual(self.lim.backoff(0.0), 1.0)
        self.assertEqual(self.lim.backoff(0.2), 1.0)

    def test_retry_after_jitter_is_small(self):
        with mock.patch.object(api.random, "uniform", side_effect=lambda a, b: b):
            self.assertAlmostEqual(self.lim.backoff(10.0), 11.5)

    def test_backoff_without_retry_after_is_exponential_and_level_caps_at_6(self):
        waits = [self.lim.backoff(None) for _ in range(9)]
        self.assertEqual(waits[:6], [15.0, 30.0, 60.0, 120.0, 240.0, 480.0])
        self.assertEqual(waits[6:], [480.0, 480.0, 480.0])
        self.assertEqual(self.lim.backoff_level, 6)
        self.lim.success()
        self.assertEqual(self.lim.backoff_level, 0)
        self.assertEqual(self.lim.backoff(None), 15.0)

    def test_status_reports_headers_and_remaining_block(self):
        self.lim.note_headers(http_headers(x_ratelimit_limit="300", x_ratelimit_remaining=1,
                                           x_ratelimit_reset=19))
        st = self.lim.status()
        self.assertEqual(set(st), {"per_minute", "limit", "remaining", "reset", "backoff_level", "blocked_for"})
        self.assertEqual(st["limit"], "300")
        self.assertEqual(st["remaining"], 1)
        self.assertEqual(st["reset"], 19)
        self.assertAlmostEqual(st["blocked_for"], 20.0)
        self.clock.t += 100  # block long over: never negative
        self.assertEqual(self.lim.status()["blocked_for"], 0.0)


class RetryAfterParsingTests(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(api._retry_after(http_headers(retry_after="12")), 12.0)
        self.assertEqual(api._retry_after(http_headers(retry_after="2.5")), 2.5)

    def test_missing_or_unparseable(self):
        self.assertIsNone(api._retry_after(None))
        self.assertIsNone(api._retry_after(http_headers()))
        # An HTTP-date retry-after is not parsed; the caller falls back to exponential backoff.
        self.assertIsNone(api._retry_after(http_headers(retry_after="Wed, 21 Oct 2026 07:28:00 GMT")))


class FakeResponse:
    def __init__(self, body: bytes, headers=None):
        self._body = body
        self.headers = headers or http_headers()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code: int, **headers) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://example.invalid/", code, "err", http_headers(**headers),
                                  io.BytesIO(b"oops"))


class GetJsonTests(unittest.TestCase):
    """RobloxClient.get_json with a stub opener: nothing leaves the machine."""

    def setUp(self):
        self.clock = FakeClock(1000.0)
        for p in (mock.patch.object(api.time, "monotonic", self.clock),
                  mock.patch.object(api.random, "uniform", return_value=0.0)):
            p.start()
            self.addCleanup(p.stop)
        self.tmp = helpers.TempDB()  # only for a config; the db itself is unused
        self.addCleanup(self.tmp.close)
        self.stop = FakeStop(self.clock)
        self.records = []
        self.responses = []
        self.requests = []

        def opener(req, timeout=None):
            self.requests.append(req)
            r = self.responses.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        self.client = api.RobloxClient(self.tmp.cfg, self.stop,
                                       stats_sink=lambda e, k, ms: self.records.append((e, k)),
                                       opener=opener)

    def test_429_with_retry_after_waits_that_long_then_succeeds(self):
        self.responses = [http_error(429, retry_after="7"), FakeResponse(b'{"data": [1]}')]
        with self.assertLogs("api", "WARNING"):
            data = self.client.get_json("games", "https://example.invalid/x", {"a": 1})
        self.assertEqual(data, {"data": [1]})
        self.assertEqual(len(self.stop.waits), 1)
        self.assertAlmostEqual(self.stop.waits[0], 7.0)
        self.assertEqual(self.records, [("games", "rate_limited"), ("games", "ok")])
        self.assertEqual(self.client.limiters["games"].backoff_level, 0)  # reset on success
        self.assertIn("a=1", self.requests[0].full_url)

    def test_5xx_without_retry_after_backs_off_exponentially_then_gives_up(self):
        self.responses = [http_error(503) for _ in range(5)]
        with self.assertLogs("api", "WARNING") as logs, self.assertRaises(api.ApiError) as cm:
            self.client.get_json("votes", "https://example.invalid/v")
        self.assertEqual(len(logs.records), 5)
        self.assertEqual(cm.exception.status, 503)
        # Four waits between five attempts (each also includes the request spacing).
        self.assertEqual(len(self.stop.waits), 4)
        self.assertEqual([round(w) for w in self.stop.waits], [15, 30, 60, 120])
        self.assertEqual(len(self.requests), 5)

    def test_4xx_is_not_retried(self):
        self.responses = [http_error(404)]
        with self.assertRaises(api.ApiError) as cm:
            self.client.get_json("games", "https://example.invalid/x")
        self.assertEqual(cm.exception.status, 404)
        self.assertNotIsInstance(cm.exception, api.ShapeError)
        self.assertEqual(len(self.requests), 1)

    def test_non_json_body_is_a_shape_error(self):
        self.responses = [FakeResponse(b"<html>not json</html>")]
        with self.assertRaises(api.ShapeError):
            self.client.get_json("games", "https://example.invalid/x")

    def test_response_headers_feed_the_limiter(self):
        self.responses = [FakeResponse(b"{}", http_headers(x_ratelimit_remaining=0, x_ratelimit_reset=20))]
        self.client.get_json("icons", "https://example.invalid/i")
        self.assertAlmostEqual(self.client.limiters["icons"].blocked_until, 1021.0)

    def test_batch_size_limits_are_enforced_before_any_request(self):
        with self.assertRaises(ValueError):
            self.client.games(list(range(51)))
        with self.assertRaises(ValueError):
            self.client.votes(list(range(101)))
        with self.assertRaises(ValueError):
            self.client.icons(list(range(101)))
        self.assertEqual(self.requests, [])

    def test_limiter_per_endpoint_rates_come_from_config(self):
        st = self.client.limiter_status()
        self.assertEqual(set(st), {"games", "votes", "icons", "explore", "search", "servers"})
        self.assertEqual(st["servers"]["per_minute"], 2)


if __name__ == "__main__":
    unittest.main()
