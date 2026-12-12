"""Command line: ``ccu <command>`` (or ``python -m ccutracker <command>``).

  start            run the tracker in this terminal (Ctrl+C stops it cleanly)
  stop             ask a running tracker to stop cleanly (from another terminal)
  gui              open the dashboard
  status           is it running, last poll, coverage, alerts
  top [N]          the N biggest games right now (default 25)
  game <id>        one game: players, score, signals, evidence
  estimate         platform estimate with ranges and the published comparison
  recalibrate      reload research evidence, refit weights, rescore
  export [--days N]  CSV export to data/exports (snapshots of the last N days too)
  backup           consistent database backup to data/backups
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime

from . import __version__, db
from .config import load_config


def _fmt(n) -> str:
    if n is None:
        return "-"
    n = float(n)
    for unit, div in (("M", 1e6), ("k", 1e3)):
        if abs(n) >= div:
            return f"{n / div:.2f}{unit}" if unit == "M" else f"{n / div:.1f}{unit}"
    return f"{n:.0f}"


def _when(ts) -> str:
    if not ts:
        return "never"
    age = time.time() - ts
    rel = f"{age:.0f}s" if age < 120 else f"{age / 60:.0f} min" if age < 7200 else f"{age / 3600:.1f} h"
    return f"{datetime.fromtimestamp(ts):%Y-%m-%d %H:%M} ({rel} ago)"


def _conn(cfg, write=False):
    if not cfg.db_path.exists():
        sys.exit("No database yet. Run 'ccu start' first.")
    return db.init_db(cfg.db_path) if write else db.connect(cfg.db_path, readonly=True)


# -- commands --------------------------------------------------------------------
def cmd_start(cfg, args) -> int:
    from .logs import setup_logging
    from .runtime import Tracker
    cfg.ensure_dirs()
    db.init_db(cfg.db_path).close()
    setup_logging(cfg, "tracker")
    return Tracker(cfg).run()


def cmd_stop(cfg, args) -> int:
    from .runtime import request_stop, running_pid
    pid = running_pid(cfg)
    if not pid:
        print("The tracker isn't running.")
        return 0
    print(f"Asking the tracker (PID {pid}) to stop cleanly...", flush=True)
    if request_stop(cfg, wait=args.wait):
        print("Stopped. A backup was written to data/backups.")
        return 0
    print(f"Still finishing after {args.wait:.0f}s; it will stop on its own. Check 'ccu status'.")
    return 1


def cmd_gui(cfg, args) -> int:
    from .logs import setup_logging
    from .server import serve
    cfg.ensure_dirs()
    db.init_db(cfg.db_path).close()
    setup_logging(cfg, "gui", to_db=False)
    return serve(cfg, open_window=not args.no_open, port=args.port)


def cmd_serve(cfg, args) -> int:
    """Tracker and dashboard in one process, for a server panel (PufferPanel)."""
    from .logs import setup_logging
    from .runtime import Tracker
    from .server import start_background
    cfg.ensure_dirs()
    db.init_db(cfg.db_path).close()
    setup_logging(cfg, "tracker")
    dash = start_background(cfg, host=args.host, port=args.port)
    try:
        return Tracker(cfg, watch_stdin=True).run()
    finally:
        dash.stop()


def cmd_status(cfg, args) -> int:
    from .runtime import running_pid
    conn = _conn(cfg)
    pid = running_pid(cfg)
    hb = db.get_meta(conn, "tracker.heartbeat", {}) or {}
    print(f"Roblox CCU Tracker {__version__}")
    print(f"  Tracker:        {'RUNNING (PID %s)' % pid if pid else 'stopped'}"
          + (f", heartbeat {_when(hb.get('ts'))}" if pid else ""))
    sess = conn.execute("SELECT * FROM run_sessions ORDER BY id DESC LIMIT 1").fetchone()
    if sess:
        print(f"  Last session:   started {_when(sess['started_at'])}"
              + (f", ended {_when(sess['ended_at'])} ({sess['end_reason']})" if sess["ended_at"] else ""))
    games = conn.execute("SELECT COUNT(*), SUM(active), SUM(cur_playing > 0) FROM games").fetchone()
    new24 = conn.execute("SELECT COUNT(*) FROM games WHERE first_seen > ?", (time.time() - 86400,)).fetchone()[0]
    print(f"  Games tracked:  {games[0]:,} ({games[1] or 0:,} active, {games[2] or 0:,} with players); "
          f"{new24:,} found in the last 24h")
    cyc = conn.execute("SELECT * FROM poll_cycles ORDER BY slot_ts DESC LIMIT 1").fetchone()
    if cyc:
        print(f"  Last poll:      {datetime.fromtimestamp(cyc['slot_ts']):%H:%M} slot, {cyc['status']}, "
              f"{cyc['games_polled']:,} games, {_fmt(cyc['total_counted'])} players counted")
    est = conn.execute("SELECT * FROM platform_estimates ORDER BY slot_ts DESC LIMIT 1").fetchone()
    if est:
        print(f"  Estimate:       {_fmt(est['est_total'])} online (range {_fmt(est['est_low'])}-{_fmt(est['est_high'])}),"
              f" coverage {est['coverage'] * 100:.0f}%")
        print(f"  Suspected bots: {_fmt(est['bot_mid'])} (range {_fmt(est['bot_low'])}-{_fmt(est['bot_high'])}), estimated")
    st = db.get_meta(conn, "crawler.state", {}) or {}
    countries = db.get_meta(conn, "crawler.countries") or []
    combos = max(1, len(countries) * len(cfg.get("crawler", "devices")))
    kw = conn.execute("SELECT COUNT(*), SUM(last_searched IS NOT NULL) FROM keywords").fetchone()
    print(f"  Crawler:        explore {st.get('combo_index', 0) % combos:,}/{combos:,} country-device combos "
          f"(sweep {st.get('sweeps', 0) + 1}), keywords searched {kw[1] or 0:,}/{kw[0]:,}")
    size = db.db_size_bytes(cfg.db_path)
    print(f"  Database:       {size / 1024 / 1024:,.1f} MB")
    al = conn.execute("SELECT * FROM alerts ORDER BY ts DESC LIMIT 5").fetchall()
    if al:
        print("  Recent alerts:")
        for a in al:
            print(f"    [{a['severity']}] {datetime.fromtimestamp(a['ts']):%m-%d %H:%M} {a['title']}")
    return 0


def cmd_top(cfg, args) -> int:
    conn = _conn(cfg)
    rows = conn.execute(
        "SELECT g.universe_id, g.name, g.cur_playing, g.playing_1h, s.bot_score, s.afk_score, s.evidence_label "
        "FROM games g LEFT JOIN game_scores s USING(universe_id) WHERE g.active = 1 "
        "ORDER BY g.cur_playing DESC NULLS LAST LIMIT ?", (args.n,)).fetchall()
    print(f"{'#':>3}  {'players':>9}  {'1h':>6}  {'bot':>4}  {'afk':>4}  {'universe':>12}  name")
    for i, r in enumerate(rows, 1):
        ch = ""
        if r["playing_1h"]:
            ch = f"{(r['cur_playing'] - r['playing_1h']) / r['playing_1h'] * 100:+.0f}%"
        bot = f"{r['bot_score']:.2f}" if r["bot_score"] is not None else "-"
        afk = f"{r['afk_score']:.2f}" if r["afk_score"] is not None else "-"
        tag = f" [{r['evidence_label']}]" if r["evidence_label"] else ""
        print(f"{i:>3}  {r['cur_playing'] or 0:>9,}  {ch:>6}  {bot:>4}  {afk:>4}  {r['universe_id']:>12}  "
              f"{(r['name'] or '?')[:48]}{tag}")
    return 0


def cmd_game(cfg, args) -> int:
    conn = _conn(cfg)
    g = conn.execute("SELECT * FROM games WHERE universe_id = ? OR root_place_id = ?",
                     (args.id, args.id)).fetchone()
    if not g:
        print("Not tracked. Give a universe ID or a place ID.")
        return 1
    uid = g["universe_id"]
    print(f"{g['name']}  (universe {uid}, place {g['root_place_id']})")
    print(f"  by {g['creator_name']} · {g['genre_l1'] or g['genre'] or '?'} · created {(g['created'] or '?')[:10]}"
          f" · updated {(g['updated'] or '?')[:10]}")
    print(f"  Players now {g['cur_playing'] or 0:,} · 1h ago {g['playing_1h'] if g['playing_1h'] is not None else '-'}"
          f" · 24h ago {g['playing_24h'] if g['playing_24h'] is not None else '-'} · 24h peak {g['peak_24h'] or '-'}")
    n = lambda v: "-" if v is None else f"{v:,}"
    print(f"  Visits {n(g['visits'])} · favorites {n(g['favorites'])} · "
          f"likes {n(g['up_votes'])} / dislikes {n(g['down_votes'])}"
          + ("  (votes are fetched once an hour)" if g["up_votes"] is None else ""))
    s = conn.execute("SELECT * FROM game_scores WHERE universe_id = ?", (uid,)).fetchone()
    if s:
        print(f"  Suspected bots: score {s['bot_score']:.2f} → {s['bot_ccu_low']:,}-{s['bot_ccu_high']:,} players "
              f"(mid {s['bot_ccu_mid']:,}), estimated · AFK-like score {s['afk_score']:.2f}")
        reasons = json.loads(s["reasons"] or "{}")
        if reasons.get("two_signal_cap"):
            print("  (capped: fewer than two independent bot signals)")
    for r in conn.execute("SELECT * FROM signal_values WHERE universe_id = ? ORDER BY score * confidence DESC",
                          (uid,)):
        print(f"    {r['signal']:<18} {r['score']:.2f} (conf {r['confidence']:.2f})  {r['detail']}")
    ev = conn.execute("SELECT kind, claim, source_url, source_date, confidence FROM research_evidence "
                      "WHERE universe_id = ?", (uid,)).fetchall()
    if ev:
        print("  Research evidence:")
        for e in ev:
            print(f"    [{e['kind']}, {e['confidence']}, {e['source_date']}] {e['claim']}\n      {e['source_url']}")
    return 0


def cmd_estimate(cfg, args) -> int:
    from .research import sanity_check
    conn = _conn(cfg)
    est = conn.execute("SELECT * FROM platform_estimates ORDER BY slot_ts DESC LIMIT 1").fetchone()
    if not est:
        print("No complete poll cycle yet.")
        return 1
    print(f"Platform estimate for the {datetime.fromtimestamp(est['slot_ts']):%Y-%m-%d %H:%M} poll")
    print(f"  Counted:          {est['counted']:,} players across {est['games_polled']:,} games")
    print(f"  Estimated total:  {est['est_total']:,} (range {est['est_low']:,} - {est['est_high']:,})")
    print(f"  Coverage:         {est['coverage'] * 100:.1f}% of the estimated total is in tracked games")
    print(f"  Suspected bots:   {est['bot_mid']:,} (range {est['bot_low']:,} - {est['bot_high']:,}), estimated")
    print(f"  Real players:     {est['est_total'] - est['bot_mid']:,} (range {est['est_total'] - est['bot_high']:,}"
          f" - {est['est_total'] - est['bot_low']:,}), estimated")
    print(f"  AFK-like (not counted as bots): about {est['afk_mid']:,}")
    tot = est["est_total"] or 1
    sc = sanity_check(conn, est["bot_mid"] / tot, est["bot_low"] / tot, est["bot_high"] / tot)
    print(f"\n  Published comparison: {sc['status']}\n  {sc['message']}")
    return 0


def cmd_recalibrate(cfg, args) -> int:
    import threading

    from . import research
    from .api import RobloxClient
    from .logs import setup_logging
    from .scoring import calibrate, engine
    from .scoring.signals import load_signals
    setup_logging(cfg, "recalibrate")
    conn = _conn(cfg, write=True)
    imp = research.import_evidence(conn, cfg.root)
    print(f"Evidence: {imp['files']} files, {imp['rows']} rows, {imp['added']} new.")
    fixed = research.resolve_missing_ids(conn, RobloxClient(cfg, threading.Event()))
    added = research.ensure_labelled_games_tracked(conn)
    print(f"Resolved {fixed} place IDs; {added} labelled games added to tracking.")
    research.seed_reference_points(conn)
    sigs = load_signals()
    res = calibrate.run_calibration(conn, cfg, sigs, trigger="recalibrate")
    for note in res["notes"]:
        print("  " + note)
    labs = res["metrics"]["labels"]
    print(f"Labelled games: {len(labs)} "
          f"({', '.join(f'{k} {sum(1 for v in labs.values() if v['label'] == k)}' for k in ('botted', 'real', 'afk', 'mixed'))})")
    if conn.execute("SELECT 1 FROM poll_cycles WHERE status = 'complete' LIMIT 1").fetchone():
        engine.score_games(conn, cfg, sigs)
        print("Rescored all games with the new weights.")
    print("\nFor fresh evidence, ask Claude Code to run /deep-research (or /autoresearch-deep) and save new "
          "evidence_*.json files in a new research_notes/<title>/ folder, then run 'ccu recalibrate' again.")
    return 0


def cmd_export(cfg, args) -> int:
    conn = _conn(cfg)
    out = cfg.export_dir / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    queries = {
        "games": "SELECT * FROM games",
        "platform_estimates": "SELECT datetime(slot_ts, 'unixepoch') AS time_utc, * FROM platform_estimates",
        "game_scores": "SELECT * FROM game_scores",
        "research_evidence": "SELECT * FROM research_evidence",
        "alerts": "SELECT datetime(ts, 'unixepoch') AS time_utc, * FROM alerts",
        "run_sessions": "SELECT * FROM run_sessions",
        "ccu_hourly": "SELECT datetime(hour_ts, 'unixepoch') AS hour_utc, * FROM ccu_hourly",
    }
    if args.days:
        queries["ccu_snapshots"] = (f"SELECT datetime(slot_ts, 'unixepoch') AS slot_utc, * FROM ccu_snapshots "
                                    f"WHERE slot_ts >= {int(time.time() - args.days * 86400)}")
    for name, q in queries.items():
        cur = conn.execute(q)
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([d[0] for d in cur.description])
            n = 0
            for row in cur:
                w.writerow(row)
                n += 1
        print(f"  {name}.csv  {n:,} rows")
    print(f"Exported to {out}")
    return 0


def cmd_backup(cfg, args) -> int:
    from .maintenance import backup
    _conn(cfg).close()
    p = backup(cfg, reason="manual")
    print(f"Backup written: {p}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ccu", description="Roblox CCU tracker")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start", help="run the tracker in this terminal")
    p = sub.add_parser("stop", help="stop a running tracker cleanly")
    p.add_argument("--wait", type=float, default=90)
    p = sub.add_parser("gui", help="open the dashboard")
    p.add_argument("--no-open", action="store_true", help="serve without opening a window")
    p.add_argument("--port", type=int, default=None)
    p = sub.add_parser("serve", help="tracker + dashboard in one process (for a server panel)")
    p.add_argument("--host", default=None)
    p.add_argument("--port", type=int, default=None)
    sub.add_parser("status", help="tracker status")
    p = sub.add_parser("top", help="biggest games now")
    p.add_argument("n", nargs="?", type=int, default=25)
    p = sub.add_parser("game", help="one game in detail")
    p.add_argument("id", type=int)
    sub.add_parser("estimate", help="platform estimate")
    sub.add_parser("recalibrate", help="reload evidence, refit weights, rescore")
    p = sub.add_parser("export", help="CSV export")
    p.add_argument("--days", type=float, default=0, help="also export raw snapshots for the last N days")
    sub.add_parser("backup", help="database backup")
    args = ap.parse_args(argv)
    cfg = load_config()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return globals()[f"cmd_{args.cmd}"](cfg, args) or 0


if __name__ == "__main__":
    sys.exit(main())
