"""Research evidence: load the deep-research JSON into the database, keep the
public CCU reference points, validate our totals against them, and
sanity-check the platform bot estimate against the published range.

New research: run /deep-research (or /autoresearch-deep) in Claude Code and
have it write ``evidence_*.json`` files with the same keys into a new folder
under ``research_notes/``. ``recalibrate`` loads every such file.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from . import db

log = logging.getLogger("research")

KIND_LABEL = {"botted_game": "botted", "real_game": "real", "afk_heavy_game": "afk"}

COLUMNS = ["kind", "label", "game_name", "universe_id", "root_place_id", "publisher", "publisher_stake",
           "signal", "metric", "claim", "quote", "method", "source_url", "source_title", "source_date",
           "source_tier", "confidence", "bot_pct_low", "bot_pct_high", "supports", "typical_values",
           "false_positive_risks", "rebuttal", "notes", "origin_file", "loaded_at"]

# Public reference points for total CCU, from the 2026-12-10 research report
# (reports/Roblox CCU tracker and bot calibration.md). ts is set when the time
# of day is known.
REFERENCE_POINTS = [
    # date, ts (UTC) or None, scope, metric, value, source, url, notes
    ("2025-04", None, "platform", "monthly peak CCU", 13_900_000, "Roblox newsroom",
     "https://about.roblox.com/newsroom", "Roblox's own figure (Tier 1)."),
    ("2025-06", None, "platform", "monthly peak CCU", 30_600_000, "Roblox newsroom",
     "https://about.roblox.com/newsroom", "Roblox's own figure (Tier 1)."),
    ("2025-08-23", None, "platform", "record CCU", 45_000_000, "Roblox Q3 2025 shareholder letter",
     "https://ir.roblox.com", "'over 45 million concurrent users' (Tier 1). A floor, not exact."),
    ("2025-08-23", "2025-08-23T15:00:00Z", "platform", "record CCU", 47_400_000, "Offpath (via press)",
     "https://www.pocketgamer.biz", "Press figure traced to Offpath; Wccftech gives 47.3M at about 8 AM Pacific."),
    ("2026-12-10", "2026-12-10T20:00:00Z", "tracker", "tracked total (floor)", 11_800_000, "RoWatcher",
     "https://rowatcher.com", "RoWatcher 5-minute polls of 18.0M experiences; it calls the total a floor. "
     "24h range that day 9.3-13.9M."),
    ("typical", None, "tracker", "weekly high (Sat ~19:00 UTC)", 16_000_000, "RoWatcher",
     "https://rowatcher.com", "Busiest hour over 89 days of RoWatcher data (Tier 3)."),
    ("typical", None, "tracker", "weekly low (Tue ~08:00 UTC)", 7_300_000, "RoWatcher",
     "https://rowatcher.com", "Quietest hour over 89 days of RoWatcher data (Tier 3)."),
]


def import_evidence(conn, root) -> dict:
    """Load every research_notes/*/evidence_*.json and labels_*.json file. Rows already
    loaded are kept. A labels file holds current labels (see CURRENT_LABEL)."""
    notes = root / "research_notes"
    files = sorted(notes.glob("*/evidence_*.json")) + sorted(notes.glob("*/labels_*.json"))
    added, seen, bad = 0, 0, 0
    ts = db.now()
    with db.tx(conn):
        for f in files:
            try:
                rows = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                log.warning("could not read %s: %s", f, e)
                bad += 1
                continue
            for r in rows if isinstance(rows, list) else []:
                is_label = f.name.startswith("labels_")
                if not isinstance(r, dict) or not (r.get("kind") or is_label):
                    bad += 1
                    continue
                seen += 1
                rec = {c: r.get(c) for c in COLUMNS}
                rec["label"] = KIND_LABEL.get(r.get("kind"))
                if is_label:
                    rec = current_label_row(r, rec)
                    if rec is None:
                        bad += 1
                        continue
                rec["origin_file"] = f"{f.parent.name}/{f.name}"
                rec["loaded_at"] = ts
                if rec["kind"] == "published_estimate":
                    rec["game_name"] = None
                rec["source_url"] = rec["source_url"] or ""
                rec["claim"] = rec["claim"] or ""
                cur = conn.execute(
                    f"INSERT OR IGNORE INTO research_evidence({','.join(COLUMNS)}) "
                    f"VALUES ({','.join('?' * len(COLUMNS))})", [rec[c] for c in COLUMNS])
                added += cur.rowcount
        db.set_meta(conn, "research.last_import", {"ts": ts, "files": len(files), "rows": seen,
                                                   "added": added, "bad": bad})
    return {"files": len(files), "rows": seen, "added": added, "bad": bad}


CURRENT_LABEL = "current_label"
LABELS = ("botted", "real", "afk", "mixed")


def share_value(v) -> float | None:
    """A stated bot share: 0-1, or a percent above 1 (up to 100). Anything else is invalid."""
    if v is None or isinstance(v, bool):
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if 1 < v <= 100:
        v /= 100
    return v if 0 <= v <= 1 else None


def current_label_row(r: dict, rec: dict) -> dict | None:
    """A labels_*.json row: {universe_id, game_name, label, confidence, as_of, reason}.
    It says what a game is like NOW, so weight fitting compares it with the game's
    recent signals. It only tunes the weights; it never sets the game's own score.

    Optional (v6): bot_share (0-1 or a percent), bot_share_low / bot_share_high,
    bot_share_confidence (defaults to the label's) and bot_share_source. A stated share
    only helps fit the score-to-share curve; it never sets that game's own estimate."""
    if r.get("label") not in LABELS or not r.get("universe_id") or not r.get("as_of"):
        return None
    if r.get("bot_share") is not None:
        mid = share_value(r["bot_share"])
        lo = share_value(r.get("bot_share_low", mid))
        hi = share_value(r.get("bot_share_high", mid))
        if mid is None or lo is None or hi is None or not lo <= mid <= hi:
            return None
        rec.update({"bot_pct_low": round(lo * 100, 3), "bot_pct_high": round(hi * 100, 3),
                    "typical_values": json.dumps({
                        "bot_share": mid,
                        "bot_share_confidence": r.get("bot_share_confidence") or r.get("confidence") or "low",
                        "bot_share_source": r.get("bot_share_source")})})
    rec.update({"kind": CURRENT_LABEL, "label": r["label"], "game_name": r.get("game_name"),
                "universe_id": int(r["universe_id"]), "confidence": r.get("confidence") or "low",
                "source_date": str(r["as_of"])[:10], "notes": r.get("reason"),
                # unique per game, date and label: a changed label is a new row
                "source_url": f"labels:{r['universe_id']}",
                "claim": f"{r['universe_id']} is {r['label']} as of {str(r['as_of'])[:10]}"})
    return rec


def seed_reference_points(conn) -> int:
    n = 0
    with db.tx(conn):
        for date, iso, scope, metric, value, source, url, notes in REFERENCE_POINTS:
            ts = int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()) if iso else None
            n += conn.execute(
                "INSERT OR IGNORE INTO reference_points(ts, date, scope, metric, value, source, source_url, notes) "
                "VALUES (?,?,?,?,?,?,?,?)", (ts, date, scope, metric, value, source, url, notes)).rowcount
    return n


def validate_totals(conn, interval_s: int) -> list[dict]:
    """Compare our estimate with every timed reference point that falls inside our data.
    Logs the gap once per reference point."""
    out = []
    for ref in conn.execute("SELECT * FROM reference_points WHERE ts IS NOT NULL").fetchall():
        row = conn.execute(
            "SELECT slot_ts, est_total, counted FROM platform_estimates WHERE slot_ts BETWEEN ? AND ? "
            "ORDER BY ABS(slot_ts - ?) LIMIT 1",
            (ref["ts"] - 2 * interval_s, ref["ts"] + 2 * interval_s, ref["ts"])).fetchone()
        if not row:
            out.append({"reference": dict(ref), "status": "no overlap"})
            continue
        gap = (row["est_total"] - ref["value"]) / ref["value"] * 100
        note = (f"Our estimate {row['est_total']:,} (counted {row['counted']:,}) vs {ref['source']} "
                f"{ref['value']:,}: {gap:+.1f}%")
        with db.tx(conn):
            conn.execute("INSERT OR REPLACE INTO validation_log(ts, reference_id, our_value, ref_value, gap_pct, note) "
                         "VALUES (?,?,?,?,?,?)", (db.now(), ref["id"], row["est_total"], ref["value"], gap, note))
        log.info("validation: %s", note)
        out.append({"reference": dict(ref), "status": "compared", "gap_pct": gap, "note": note})
    return out


def published_range(conn) -> dict:
    rows = conn.execute(
        "SELECT publisher, publisher_stake, metric, bot_pct_low, bot_pct_high, source_date, source_url, "
        "confidence, claim FROM research_evidence WHERE kind = 'published_estimate' AND "
        # Only full ranges of a user share (DAU/CCU/accounts); an hours-inflation
        # figure is a different unit and is shown in the research panel instead.
        "bot_pct_low IS NOT NULL AND bot_pct_high IS NOT NULL AND metric IN ('DAU', 'CCU', 'accounts')"
    ).fetchall()
    ests = [dict(r) for r in rows]
    lows = [r["bot_pct_low"] for r in ests if r["bot_pct_low"] is not None]
    highs = [r["bot_pct_high"] for r in ests if r["bot_pct_high"] is not None]
    return {"estimates": ests, "low": min(lows) if lows else None, "high": max(highs) if highs else None}


def sanity_check(conn, bot_share_mid: float | None, bot_share_low=None, bot_share_high=None) -> dict:
    """Compare our platform bot share with the published range and explain any gap."""
    pr = published_range(conn)
    if bot_share_mid is None or pr["low"] is None:
        return {"status": "unknown", "message": "Not enough data for a comparison yet.", "published": pr}
    ours = bot_share_mid * 100
    lo, hi = pr["low"], pr["high"]
    units = sorted({e["metric"] for e in pr["estimates"]})
    why = ("The only published figure is Hindenburg's short-seller estimate (October 2024): DAU would be "
           "20-30% lower without alts. That is daily users including alt accounts, not players online, and "
           "it predates Roblox's real-time bot kicking (from 2026-08-19).")
    if ours < lo * 0.5:
        status = "below"
        msg = (f"Our estimate ({ours:.1f}% of players online) is far below the published {lo:g}-{hi:g}% "
               f"({'/'.join(units)}). Likely reasons: different units (CCU vs DAU incl. alts); Roblox now kicks "
               "detected bots in real time; our signals only see bots that leave visible patterns. " + why)
    elif ours > hi * 1.5:
        status = "above"
        msg = (f"Our estimate ({ours:.1f}%) is far above the published {lo:g}-{hi:g}%. Check whether AFK-heavy "
               "games are being scored as bots, or a raid is in progress. " + why)
    else:
        status = "within"
        msg = f"Our estimate ({ours:.1f}%) is near the published {lo:g}-{hi:g}% ({'/'.join(units)}). " + why
    return {"status": status, "message": msg, "ours_pct": ours,
            "ours_low_pct": bot_share_low * 100 if bot_share_low is not None else None,
            "ours_high_pct": bot_share_high * 100 if bot_share_high is not None else None,
            "published": pr}


def resolve_missing_ids(conn, client) -> int:
    """Look up universe IDs for evidence rows that only have a root place ID."""
    rows = conn.execute("SELECT DISTINCT root_place_id FROM research_evidence WHERE universe_id IS NULL "
                        "AND root_place_id IS NOT NULL").fetchall()
    fixed = 0
    for (pid,) in rows:
        try:
            data = client.get_json("games", f"https://apis.roblox.com/universes/v1/places/{int(pid)}/universe")
        except Exception as e:  # noqa: BLE001 - logged, never fatal
            log.warning("could not resolve place %s: %s", pid, e)
            continue
        uid = data.get("universeId") if isinstance(data, dict) else None
        if isinstance(uid, int):
            with db.tx(conn):
                fixed += conn.execute("UPDATE research_evidence SET universe_id = ? WHERE root_place_id = ? "
                                      "AND universe_id IS NULL", (uid, pid)).rowcount
    return fixed


def ensure_labelled_games_tracked(conn) -> int:
    """Labelled games must be tracked even if discovery never finds them."""
    ts = db.now()
    n = 0
    with db.tx(conn):
        for r in conn.execute("SELECT DISTINCT universe_id, root_place_id, game_name FROM research_evidence "
                              "WHERE universe_id IS NOT NULL").fetchall():
            cur = conn.execute(
                "INSERT OR IGNORE INTO games(universe_id, root_place_id, name, first_seen, last_seen) "
                "VALUES (?,?,?,?,?)", (r[0], r[1], r[2], ts, ts))
            if cur.rowcount:
                n += 1
                conn.execute("INSERT OR IGNORE INTO discovery_sources(universe_id, source_type, source_key, "
                             "first_seen, last_seen) VALUES (?, 'research', 'evidence', ?, ?)", (r[0], ts, ts))
    return n


def iso(ts: int | None) -> str | None:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None
