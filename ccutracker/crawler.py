"""Discovery crawler: slowly sweeps every explore sort for every country and
device, plus a rotating list of search keywords built from the names of games
it has already found. Every universe it ever sees is kept; nothing is dropped
because it fell off a front page. Progress is saved after every page, so a
restart carries on where it stopped."""

from __future__ import annotations

import logging
import re
import threading
from collections import Counter

from . import db
from .api import ApiError, RobloxClient, Stopped

log = logging.getLogger("crawler")

STOPWORDS = set("""
the and for you with your new from all are not but get can its this that out who how was has had
our one two big top best free game games play roblox update upd event beta alpha test version
x2 x3 x5 x10 2x 3x 5x 10x part day days now off ver ver2 v2 v3 open close soon
""".split())

_WORD = re.compile(r"[a-z][a-z']{2,}")


def name_keywords(names, limit: int, min_count: int = 2) -> list[tuple[str, int]]:
    """Most frequent useful words across game names (lower-cased, no stopwords)."""
    counts: Counter[str] = Counter()
    for name in names:
        if not name:
            continue
        words = {w.strip("'") for w in _WORD.findall(name.lower())}
        counts.update(w for w in words if len(w) >= 3 and w not in STOPWORDS)
    return [(w, c) for w, c in counts.most_common(limit) if c >= min_count]


def record_games(conn, items: list[dict], source_type: str, source_key: str) -> int:
    """Upsert discovered games and their source; returns how many were new."""
    if not items:
        return 0
    ts = db.now()
    new = 0
    with db.tx(conn):
        for g in items:
            cur = conn.execute(
                "INSERT INTO games(universe_id, root_place_id, name, first_seen, last_seen) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(universe_id) DO UPDATE SET "
                "last_seen = excluded.last_seen, "
                "root_place_id = COALESCE(games.root_place_id, excluded.root_place_id), "
                "name = COALESCE(games.name, excluded.name) "
                "RETURNING first_seen",
                (g["universe_id"], g.get("root_place_id"), g.get("name"), ts, ts),
            ).fetchone()
            if cur and cur[0] == ts:
                new += 1
            conn.execute(
                "INSERT INTO discovery_sources(universe_id, source_type, source_key, first_seen, last_seen) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(universe_id, source_type, source_key) DO UPDATE SET "
                "last_seen = excluded.last_seen, hits = discovery_sources.hits + 1",
                (g["universe_id"], source_type, source_key, ts, ts),
            )
    return new


def seed_from_probe(conn, root) -> int:
    """First start only: track every game the 2026-12-10 probe found."""
    if conn.execute("SELECT COUNT(*) FROM discovery_sources WHERE source_type = 'probe'").fetchone()[0]:
        return 0
    import json
    total = 0
    for f in sorted((root / "research_notes").glob("probe_*/seen_sorts.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        items = [{"universe_id": int(v.get("universeId") or k), "root_place_id": v.get("rootPlaceId"),
                  "name": v.get("name")} for k, v in data.items() if str(k).isdigit()]
        total += record_games(conn, items, "probe", f.parent.name)
    if total:
        log.info("seeded %d games from the probe data", total)
    return total


class Crawler:
    def __init__(self, cfg, conn, client: RobloxClient, stop: threading.Event):
        self.cfg = cfg
        self.c = cfg.section("crawler")
        self.conn = conn
        self.client = client
        self.stop = stop

    # -- state -----------------------------------------------------------
    def _state(self) -> dict:
        return db.get_meta(self.conn, "crawler.state", {}) or {}

    def _save(self, state: dict) -> None:
        with db.tx(self.conn):
            db.set_meta(self.conn, "crawler.state", state)

    def combos(self) -> list[tuple[str, str]]:
        countries = db.get_meta(self.conn, "crawler.countries") or ["all", "us"]
        devices = self.c["devices"]
        # Country-major order: all devices for "all" and "us" first, then the rest.
        return [(dev, ctry) for ctry in countries for dev in devices]

    def seed_keywords(self) -> None:
        ts = db.now()
        with db.tx(self.conn):
            for kw in self.c["seed_keywords"]:
                self.conn.execute(
                    "INSERT OR IGNORE INTO keywords(keyword, origin, weight, added_at) VALUES (?, 'seed', 10, ?)",
                    (kw.lower(), ts))

    def refresh_name_keywords(self) -> int:
        last = db.get_meta(self.conn, "crawler.keywords_refreshed", 0) or 0
        if db.now() - last < self.c["keyword_refresh_hours"] * 3600:
            return 0
        names = [r[0] for r in self.conn.execute("SELECT name FROM games WHERE name IS NOT NULL")]
        kws = name_keywords(names, self.c["max_name_keywords"])
        ts = db.now()
        added = 0
        with db.tx(self.conn):
            for word, count in kws:
                cur = self.conn.execute(
                    "INSERT INTO keywords(keyword, origin, weight, added_at) VALUES (?, 'names', ?, ?) "
                    "ON CONFLICT(keyword) DO UPDATE SET weight = MAX(keywords.weight, excluded.weight)",
                    (word, float(count), ts))
                added += cur.rowcount > 0
            db.set_meta(self.conn, "crawler.keywords_refreshed", ts)
        log.info("keyword list refreshed from %d game names (%d keywords)", len(names), len(kws))
        return added

    def next_keyword(self) -> str | None:
        row = self.conn.execute(
            "SELECT keyword FROM keywords ORDER BY last_searched IS NOT NULL, last_searched, "
            "weight DESC LIMIT 1").fetchone()
        return row[0] if row else None

    # -- work units ----------------------------------------------------------
    def crawl_combo(self, state: dict) -> None:
        combos = self.combos()
        idx = state.get("combo_index", 0) % max(len(combos), 1)
        device, country = combos[idx]
        token = state.get("combo_token")
        page = state.get("combo_page", 0)
        new_total = 0
        while page < 10:
            res = self.client.explore_sorts(device, country, token)
            if res["countries"] and not db.get_meta(self.conn, "crawler.countries"):
                with db.tx(self.conn):
                    db.set_meta(self.conn, "crawler.countries", res["countries"])
                log.info("explore offers %d countries and %d devices", len(res["countries"]),
                         len(res["devices"]))
            for sort in res["sorts"]:
                new_total += record_games(self.conn, sort["games"], "sort",
                                          f"{sort['sort_id']}|{device}|{country}")
            page += 1
            token = res["next_token"]
            state.update(combo_token=token, combo_page=page)
            self._save(state)
            if not token:
                break
        state.update(combo_index=idx + 1, combo_token=None, combo_page=0,
                     sweeps=state.get("sweeps", 0) + (1 if idx + 1 >= len(combos) else 0))
        self._save(state)
        if new_total:
            log.info("explore %s/%s: %d new games", device, country, new_total)

    def crawl_keyword(self, state: dict) -> None:
        kw = state.get("kw") or self.next_keyword()
        if not kw:
            return
        token = state.get("kw_token")
        page = state.get("kw_page", 0)
        results = state.get("kw_results", 0)
        new = state.get("kw_new", 0)
        while page < self.c["search_pages_per_keyword"]:
            res = self.client.search(kw, token)
            results += len(res["games"])
            new += record_games(self.conn, res["games"], "search", f"search:{kw}")
            page += 1
            token = res["next_token"]
            state.update(kw=kw, kw_token=token, kw_page=page, kw_results=results, kw_new=new)
            self._save(state)
            if not token or not res["games"]:
                break
        with db.tx(self.conn):
            self.conn.execute(
                "UPDATE keywords SET last_searched = ?, times_searched = times_searched + 1, "
                "last_results = ?, last_new = ? WHERE keyword = ?", (db.now(), results, new, kw))
            # Productive keywords get searched again sooner.
            if new == 0:
                self.conn.execute("UPDATE keywords SET weight = weight * 0.8 WHERE keyword = ?", (kw,))
            db.set_meta(self.conn, "crawler.state", {k: v for k, v in state.items()
                                                     if not k.startswith("kw")})
        state.clear()
        state.update(self._state())
        if new:
            log.info("search '%s': %d results, %d new games", kw, results, new)

    def run(self) -> None:
        self.seed_keywords()
        while not self.stop.is_set():
            try:
                self.refresh_name_keywords()
                state = self._state()
                # Alternate explore combos and keywords; a half-finished unit resumes first.
                if state.get("kw") or (state.get("turn", 0) % 2 == 1 and not state.get("combo_token")):
                    self.crawl_keyword(state)
                else:
                    self.crawl_combo(state)
                state = self._state()
                state["turn"] = state.get("turn", 0) + 1
                self._save(state)
            except Stopped:
                break
            except ApiError as e:
                log.warning("crawler request failed: %s", e)
                if self.stop.wait(30):
                    break
            except Exception:
                log.exception("crawler error; continuing in 60s")
                if self.stop.wait(60):
                    break
