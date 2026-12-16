# Roblox CCU Tracker

Tracks how many people are playing Roblox games, estimates the total number online, and flags games with likely bot traffic. It uses only the Python standard library and has a local dashboard.

## What it does

- **Finds games by itself** (Explore pages for every country and device, plus keyword search) and polls their player counts every 15 minutes.
- **Estimates the platform total** from the rank curve, with a range. Its first test gave 11.7M against a public tracker's 11.8M.
- **Scores each game for suspected bots and AFK players** using 11 signals, with weights fitted to research-labelled games.
- **Live dashboard:** an overview, a searchable list of 10,000+ games, a page per game, and alerts.
- **Imports past daily history** from RoWatcher's public API (CC BY 4.0).

Every number is an estimate with a range, and bot numbers are always "suspected".

**Built with:** Python standard library, SQLite (WAL), a plain JavaScript dashboard, uPlot

## Quick start (Python 3.11+, no pip packages)

```
.\ccu start     # runs the tracker; Ctrl+C stops it cleanly
.\ccu gui       # opens the dashboard at http://127.0.0.1:8787
```

Tests: `python -m unittest discover -s tests -v`

## Rules it keeps

Public Roblox endpoints only: no login, no proxies, every rate limit respected, and a plain User-Agent. The data stays on your own PC for personal use.

## More

- [DETAILS.md](DETAILS.md): every command, the dashboard, how the estimates and bot scores work, and running it on a server
- [reports/](reports/): the research behind the bot estimates
