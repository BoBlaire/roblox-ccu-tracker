"""SQLite schema, connections and small helpers.

Every write goes through ``with tx(conn):`` so a stop (Ctrl+C or the stop
command) either commits the whole write or rolls it back. WAL mode lets the
GUI read while the tracker writes.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import time
from pathlib import Path

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS games (
    universe_id       INTEGER PRIMARY KEY,
    root_place_id     INTEGER,
    name              TEXT,
    description       TEXT,
    creator_name      TEXT,
    creator_type      TEXT,
    creator_id        INTEGER,
    genre             TEXT,
    genre_l1          TEXT,
    genre_l2          TEXT,
    max_players       INTEGER,
    created           TEXT,
    updated           TEXT,
    icon_url          TEXT,
    icon_checked_at   INTEGER,
    first_seen        INTEGER NOT NULL,
    last_seen         INTEGER NOT NULL,
    meta_refreshed_at INTEGER,
    cur_playing       INTEGER,
    cur_slot          INTEGER,
    playing_1h        INTEGER,
    playing_24h       INTEGER,
    peak_24h          INTEGER,
    visits            INTEGER,
    favorites         INTEGER,
    up_votes          INTEGER,
    down_votes        INTEGER,
    afk_by_name       INTEGER NOT NULL DEFAULT 0,
    active            INTEGER NOT NULL DEFAULT 1,
    missing_count     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_games_playing ON games(cur_playing DESC);
CREATE INDEX IF NOT EXISTS idx_games_first_seen ON games(first_seen);
CREATE INDEX IF NOT EXISTS idx_games_name ON games(name COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS discovery_sources (
    universe_id INTEGER NOT NULL,
    source_type TEXT NOT NULL,          -- sort | search
    source_key  TEXT NOT NULL,          -- e.g. top-playing-now|computer|us  or  search:obby
    first_seen  INTEGER NOT NULL,
    last_seen   INTEGER NOT NULL,
    hits        INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (universe_id, source_type, source_key)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS keywords (
    keyword        TEXT PRIMARY KEY,
    origin         TEXT NOT NULL,       -- seed | names
    weight         REAL NOT NULL DEFAULT 1,
    added_at       INTEGER NOT NULL,
    last_searched  INTEGER,
    times_searched INTEGER NOT NULL DEFAULT 0,
    last_results   INTEGER,
    last_new       INTEGER
);

CREATE TABLE IF NOT EXISTS poll_cycles (
    slot_ts        INTEGER PRIMARY KEY,  -- start of the polling slot (epoch s, aligned)
    started_at     INTEGER NOT NULL,
    finished_at    INTEGER,
    status         TEXT NOT NULL,        -- running | complete | partial | failed
    games_expected INTEGER,
    games_polled   INTEGER NOT NULL DEFAULT 0,
    total_counted  INTEGER,
    votes_included INTEGER NOT NULL DEFAULT 0,
    session_id     INTEGER
);

-- One row per game per slot. Rows for games that had 0 players in this slot
-- and the previous one are skipped to save space (read them as 0 when the
-- cycle is complete).
CREATE TABLE IF NOT EXISTS ccu_snapshots (
    universe_id INTEGER NOT NULL,
    slot_ts     INTEGER NOT NULL,
    ts          INTEGER NOT NULL,
    playing     INTEGER NOT NULL,
    visits      INTEGER,
    favorites   INTEGER,
    up_votes    INTEGER,
    down_votes  INTEGER,
    max_players INTEGER,
    PRIMARY KEY (universe_id, slot_ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_snap_slot ON ccu_snapshots(slot_ts);

CREATE TABLE IF NOT EXISTS ccu_hourly (
    universe_id    INTEGER NOT NULL,
    hour_ts        INTEGER NOT NULL,
    avg_playing    REAL NOT NULL,
    min_playing    INTEGER NOT NULL,
    max_playing    INTEGER NOT NULL,
    n              INTEGER NOT NULL,
    visits_last    INTEGER,
    favorites_last INTEGER,
    up_last        INTEGER,
    down_last      INTEGER,
    PRIMARY KEY (universe_id, hour_ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_hourly_ts ON ccu_hourly(hour_ts);

CREATE TABLE IF NOT EXISTS ccu_daily (
    universe_id    INTEGER NOT NULL,
    day_ts         INTEGER NOT NULL,
    avg_playing    REAL NOT NULL,
    min_playing    INTEGER NOT NULL,
    max_playing    INTEGER NOT NULL,
    n              INTEGER NOT NULL,
    visits_last    INTEGER,
    favorites_last INTEGER,
    up_last        INTEGER,
    down_last      INTEGER,
    PRIMARY KEY (universe_id, day_ts)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_daily_ts ON ccu_daily(day_ts);

-- Daily history from another source (RoWatcher), for days before our own polls.
-- Kept apart from ccu_daily so our own measurements are never mixed with it.
CREATE TABLE IF NOT EXISTS ext_daily (
    universe_id    INTEGER NOT NULL,
    day_ts         INTEGER NOT NULL,
    avg_playing    REAL NOT NULL,
    min_playing    INTEGER NOT NULL,
    max_playing    INTEGER NOT NULL,
    source         TEXT NOT NULL,
    PRIMARY KEY (universe_id, day_ts)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS ext_imports (
    universe_id    INTEGER PRIMARY KEY,
    source         TEXT NOT NULL,
    fetched_at     INTEGER NOT NULL,
    status         TEXT NOT NULL,     -- ok | empty | not_found | error | bad_format
    rows           INTEGER NOT NULL DEFAULT 0,
    first_day      INTEGER,
    last_day       INTEGER
);

-- Daily player history built from Rolimons' game pages (used with Rolimons'
-- permission, 2026-12-13: personal use, fetched slowly, never republished).
-- Its own tables, so it never overwrites RoWatcher's days or mixes with ours.
CREATE TABLE IF NOT EXISTS roli_daily (
    universe_id    INTEGER NOT NULL,
    day_ts         INTEGER NOT NULL,
    avg_playing    REAL NOT NULL,
    min_playing    INTEGER NOT NULL,
    max_playing    INTEGER NOT NULL,
    n              INTEGER NOT NULL,  -- points that day (4 when 6-hourly, 24 hourly, 144 every 10 min)
    PRIMARY KEY (universe_id, day_ts)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS roli_imports (
    universe_id    INTEGER PRIMARY KEY,
    fetched_at     INTEGER NOT NULL,
    status         TEXT NOT NULL,     -- ok | empty | not_found | no_place | error | bad_format
    rows           INTEGER NOT NULL DEFAULT 0,
    first_day      INTEGER,
    last_day       INTEGER
);

CREATE TABLE IF NOT EXISTS platform_estimates (
    slot_ts       INTEGER PRIMARY KEY,
    counted       INTEGER NOT NULL,
    games_polled  INTEGER NOT NULL,
    est_total     INTEGER,
    est_low       INTEGER,
    est_high      INTEGER,
    coverage      REAL,
    tail_exponent REAL,
    bot_low       INTEGER,
    bot_mid       INTEGER,
    bot_high      INTEGER,
    afk_mid       INTEGER,
    details       TEXT
);

CREATE TABLE IF NOT EXISTS server_samples (
    id               INTEGER PRIMARY KEY,
    ts               INTEGER NOT NULL,
    universe_id      INTEGER NOT NULL,
    place_id         INTEGER NOT NULL,
    pages            INTEGER NOT NULL,
    servers_seen     INTEGER NOT NULL,
    players_seen     INTEGER NOT NULL,
    playing_reported INTEGER,
    max_players      INTEGER,
    full_share       REAL,
    fill_mean        REAL,
    fps_mean         REAL,
    fps_std          REAL,
    fps_p10          REAL,
    ping_mean        REAL,
    ping_std         REAL,
    ping_p10         REAL,
    ping_p50         REAL,
    ping_p90         REAL,
    modal_count_share REAL,
    histogram        TEXT
);
CREATE INDEX IF NOT EXISTS idx_samples_game ON server_samples(universe_id, ts);

CREATE TABLE IF NOT EXISTS research_evidence (
    id                  INTEGER PRIMARY KEY,
    kind                TEXT NOT NULL,   -- botted_game | afk_heavy_game | real_game | published_estimate | detection_signal
    label               TEXT,            -- botted | real | afk | mixed (for games)
    game_name           TEXT,
    universe_id         INTEGER,
    root_place_id       INTEGER,
    publisher           TEXT,
    publisher_stake     TEXT,
    signal              TEXT,
    metric              TEXT,
    claim               TEXT,
    quote               TEXT,
    method              TEXT,
    source_url          TEXT,
    source_title        TEXT,
    source_date         TEXT,
    source_tier         INTEGER,
    confidence          TEXT,
    bot_pct_low         REAL,
    bot_pct_high        REAL,
    supports            TEXT,
    typical_values      TEXT,
    false_positive_risks TEXT,
    rebuttal            TEXT,
    notes               TEXT,
    origin_file         TEXT,
    loaded_at           INTEGER NOT NULL,
    UNIQUE (kind, source_url, claim)
);
CREATE INDEX IF NOT EXISTS idx_evidence_universe ON research_evidence(universe_id);

CREATE TABLE IF NOT EXISTS reference_points (
    id         INTEGER PRIMARY KEY,
    ts         INTEGER,                  -- epoch s when the time is known
    date       TEXT NOT NULL,
    scope      TEXT NOT NULL,            -- platform | single_game | tracker
    metric     TEXT NOT NULL,            -- e.g. CCU record, CCU monthly peak
    value      INTEGER NOT NULL,
    source     TEXT NOT NULL,
    source_url TEXT,
    notes      TEXT,
    UNIQUE (date, scope, value, source)
);

CREATE TABLE IF NOT EXISTS validation_log (
    id           INTEGER PRIMARY KEY,
    ts           INTEGER NOT NULL,
    reference_id INTEGER NOT NULL,
    our_value    INTEGER,
    ref_value    INTEGER NOT NULL,
    gap_pct      REAL,
    note         TEXT,
    UNIQUE (reference_id)
);

CREATE TABLE IF NOT EXISTS signal_values (
    universe_id INTEGER NOT NULL,
    signal      TEXT NOT NULL,
    computed_at INTEGER NOT NULL,
    score       REAL,
    confidence  REAL,
    label       TEXT,                     -- bot | afk
    detail      TEXT,
    values_json TEXT,
    PRIMARY KEY (universe_id, signal)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS game_scores (
    universe_id    INTEGER PRIMARY KEY,
    computed_at    INTEGER NOT NULL,
    playing        INTEGER,
    bot_score      REAL,
    afk_score      REAL,
    confidence     REAL,
    bot_frac_low   REAL,
    bot_frac_mid   REAL,
    bot_frac_high  REAL,
    bot_ccu_low    INTEGER,
    bot_ccu_mid    INTEGER,
    bot_ccu_high   INTEGER,
    afk_ccu_mid    INTEGER,
    reasons        TEXT,
    evidence_label TEXT
);
CREATE INDEX IF NOT EXISTS idx_scores_bot ON game_scores(bot_score DESC);

CREATE TABLE IF NOT EXISTS score_history (
    universe_id INTEGER NOT NULL,
    computed_at INTEGER NOT NULL,
    bot_score   REAL,
    afk_score   REAL,
    PRIMARY KEY (universe_id, computed_at)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS calibration_runs (
    id        INTEGER PRIMARY KEY,
    ts        INTEGER NOT NULL,
    trigger   TEXT NOT NULL,              -- recalibrate | auto | initial
    n_labels  INTEGER NOT NULL,
    weights   TEXT NOT NULL,
    metrics   TEXT,
    notes     TEXT
);

CREATE TABLE IF NOT EXISTS run_sessions (
    id         INTEGER PRIMARY KEY,
    started_at INTEGER NOT NULL,
    ended_at   INTEGER,
    end_reason TEXT,
    pid        INTEGER,
    version    TEXT
);

CREATE TABLE IF NOT EXISTS alerts (
    id          INTEGER PRIMARY KEY,
    ts          INTEGER NOT NULL,
    kind        TEXT NOT NULL,
    severity    TEXT NOT NULL,            -- info | warn | critical
    universe_id INTEGER,
    title       TEXT NOT NULL,
    detail      TEXT,
    dedupe_key  TEXT,
    UNIQUE (dedupe_key)
);
CREATE INDEX IF NOT EXISTS idx_alerts_ts ON alerts(ts DESC);

CREATE TABLE IF NOT EXISTS logs (
    id      INTEGER PRIMARY KEY,
    ts      INTEGER NOT NULL,
    level   TEXT NOT NULL,
    logger  TEXT,
    message TEXT
);
CREATE INDEX IF NOT EXISTS idx_logs_ts ON logs(ts DESC);

CREATE TABLE IF NOT EXISTS api_stats (
    hour_ts      INTEGER NOT NULL,
    endpoint     TEXT NOT NULL,
    requests     INTEGER NOT NULL DEFAULT 0,
    ok           INTEGER NOT NULL DEFAULT 0,
    rate_limited INTEGER NOT NULL DEFAULT 0,
    errors       INTEGER NOT NULL DEFAULT 0,
    shape_errors INTEGER NOT NULL DEFAULT 0,
    total_ms     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (hour_ts, endpoint)
) WITHOUT ROWID;
"""


def connect(path: Path, readonly: bool = False) -> sqlite3.Connection:
    """Open a connection with the settings every part of the app relies on."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if readonly:
        # as_uri() percent-escapes "#", "?" and "%" in folder names.
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=15,
                               check_same_thread=False)
    else:
        conn = sqlite3.connect(path, timeout=15, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 15000")
    # Sorts, temporary tables and statement journals in memory, never in /tmp: under
    # PufferPanel 3 the tracker runs in a sandbox whose /tmp is a 50 MB RAM disk (and
    # /var/tmp doesn't exist), so big queries failed with "database or disk is full"
    # on 2026-12-13 while the real disk had 200 GB free.
    conn.execute("PRAGMA temp_store = MEMORY")
    if not readonly:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: Path) -> sqlite3.Connection:
    conn = connect(path)
    conn.executescript(SCHEMA)
    if get_meta(conn, "schema_version") is None:
        set_meta(conn, "schema_version", SCHEMA_VERSION)
    return conn


@contextlib.contextmanager
def tx(conn: sqlite3.Connection):
    """A write transaction: commit on success, roll back on any exception
    (including KeyboardInterrupt), so a stop never leaves half a write."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def get_meta(conn: sqlite3.Connection, key: str, default=None):
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row[0])
    except (TypeError, ValueError):
        return row[0]


def set_meta(conn: sqlite3.Connection, key: str, value) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, json.dumps(value)),
    )


def now() -> int:
    return int(time.time())


def add_alert(conn, kind: str, severity: str, title: str, detail: str = "",
              universe_id: int | None = None, dedupe_key: str | None = None) -> bool:
    """Insert an alert; returns False when an alert with the same dedupe key exists."""
    cur = conn.execute(
        "INSERT OR IGNORE INTO alerts(ts, kind, severity, universe_id, title, detail, dedupe_key) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (now(), kind, severity, universe_id, title, detail, dedupe_key),
    )
    return cur.rowcount > 0


def db_size_bytes(path: Path) -> int:
    total = 0
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(path) + suffix)
        if p.exists():
            total += p.stat().st_size
    return total
