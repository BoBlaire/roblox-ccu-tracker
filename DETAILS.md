# Roblox CCU Tracker

A tracker for your own PC that:
- finds Roblox games by itself and polls how many people are playing each one every 15 minutes;
- stores everything in SQLite;
- estimates the total number of players online, with a range;
- estimates how many of them are **suspected bots**;
- shows it all in a local dashboard.

It runs only when you start it, from a terminal. There is no scheduled task, no service and no auto-start.

Everything it reports is an **estimate with a range**. Bot numbers are always "suspected". Nothing here is a confirmed count.

## Setup

1. Install Python 3.11 or newer (3.13 tested). Nothing else: the tracker uses only the standard library, and the chart library (uPlot) is already in `ccutracker/web/vendor/`. See `requirements.txt`.
2. Open this folder in VS Code.
3. Optionally edit `config.toml`. Every setting has a comment, and anything you remove falls back to the default.

## Commands

Run these in the VS Code terminal from this folder. `.\ccu <command>` and `python -m ccutracker <command>` do the same thing.

| Command | What it does |
|---|---|
| `.\ccu start` | Runs the tracker in this terminal: discovery crawler, CCU poller, server sampler, hourly scoring and maintenance. **Ctrl+C** stops it cleanly. |
| `.\ccu stop` | From another terminal: asks a running tracker to stop cleanly and waits up to 90 s (`--wait N` to change). |
| `.\ccu gui` | Opens the dashboard in its own Edge window at http://127.0.0.1:8787. Closing the window stops the dashboard server. `--no-open` only serves it. |
| `.\ccu status` | Running or not, last poll, estimate, crawler progress, database size, recent alerts. |
| `.\ccu top [N]` | The N biggest games right now (default 25), with 1h change, bot and AFK scores, and research labels. |
| `.\ccu game <id>` | One game in detail (universe ID or place ID): players, votes, score, every signal, research evidence. |
| `.\ccu estimate` | Platform estimate: counted, estimated total, suspected bots and real players (all with ranges), coverage, and the published comparison. |
| `.\ccu recalibrate` | Reloads research evidence, resolves place IDs, refits the signal weights and rescores every game. |
| `.\ccu export [--days N]` | CSV files in `data/exports/<time>/`: games, estimates, scores, evidence, alerts, sessions, hourly roll-ups, plus raw snapshots of the last N days. |
| `.\ccu backup` | A consistent copy of the database in `data/backups/`, made safely even while the tracker runs. |

VS Code also has a task for each command (**Terminal → Run Task → CCU: …**) and debug configurations (`.vscode/launch.json`, which needs the Python Debugger extension).

The dashboard can start and stop the tracker too. Its Start button opens the tracker in a new console window, and its Stop button asks for the same clean stop as `ccu stop`.

## Stopping and restarting safely

- Every write is a short SQLite transaction in WAL mode. A stop (Ctrl+C, `ccu stop`, the dashboard button, or closing the window) lets the current write finish.
- On a clean stop the tracker then:
  1. ends its run session;
  2. checkpoints the WAL;
  3. writes a backup to `data/backups/` (the newest 10 are kept);
  4. removes its PID file.
- **Restarting resumes:**
  - a poll in progress continues from the last game it reached;
  - a snapshot is stored once per game per 15-minute slot, so a restart never creates duplicates;
  - the crawler continues its country, device and keyword sweep where it stopped.
- Time when the tracker wasn't running shows as hatched "Tracker offline" bands in every chart. It is never filled in.
- If the PC crashes, the next start closes the crashed session and carries on. SQLite's journal keeps the file consistent.

## The dashboard

`.\ccu gui` opens it. It uses a dark theme by default; switch to light in the sidebar, or set `gui.theme` in `config.toml`. It updates live whenever a poll lands.

- **Overview:**
  - headline numbers: players online, suspected bots, real players (each estimated, with a range) and coverage;
  - a main chart of the estimated total with its range, the counted sum and real players;
  - a suspected-bots chart with its range, and coverage over time;
  - the comparison with published figures, alerts, the biggest games, and the biggest moves in the last hour.
- **Games:** every tracked game, searchable (name, creator or ID) and sortable, with filters. The table only draws the rows on screen, so 10k+ games scroll smoothly. Each row has:
  - the icon, players, and 1h and 24h change arrows;
  - a 24h sparkline;
  - a bot suspicion badge, an AFK badge and a research badge.
- **Game page:**
  - players over the chosen range (with low/high bands from the roll-ups over long ranges);
  - bot and AFK score rings, and the estimated bot range for this game;
  - each signal with its score, confidence, explanation and documented evidence;
  - research evidence with quotes and links;
  - the latest server sample, how the crawler found the game, and alerts.
- **Suspicious:** games ranked by bot score or AFK score, with the reasons.
- **Research:**
  - our bot share against the published range, with an explanation of the gap;
  - the labelled games and how we score them now;
  - prior and fitted weights per signal;
  - published estimates, reference totals against our numbers, and every detection-signal source.
- **Crawler and health:**
  - discovery per hour, the keyword sweep, live rate limits per endpoint and requests per endpoint;
  - poll cycles, warnings and errors, sessions, table sizes, and database size with a warning level.
- **Alerts:**
  - a game growing 10× within an hour;
  - the platform total dropping 20% or more (measured over the same games);
  - vote or visit rollbacks (Roblox enforcement), counted only when the count stays down: since 0.8.2 a single bad reading that bounces back is ignored;
  - API responses changing shape;
  - failed polls and database size.

Time ranges are 1h, 24h, 7d, 30d and All. Long ranges read hourly and daily roll-ups, so they stay fast after months of data.

## How it works

### Finding games (crawler)
- **Explore sorts:** every sort page for every country × device. Roblox offers 251 countries and 8 devices, so a full sweep covers 2,008 combinations.
- **Search:** keyword searches alternate with the explore pages. They start from 40 seed words, and the keyword list is rebuilt every 12 h from the names of tracked games.
- **Keyword weighting:** keywords that keep finding new games are searched more often.
- **Never drops a game:** a game that stops responding is marked inactive after 5 missed polls and is still kept.
- **First start:** the tracker also loads the 1,382 games from the probe, plus every game named in the research evidence.

### Polling CCU (poller)
- **Each 15-minute slot:** every busy game, 50 IDs per request, 20 requests a minute (`games.roblox.com/v1/games`). The headers advertise 300 a minute, but 30 a minute drew steady 429s in testing.
- **Poll budget (v2):** each poll covers at most `poll_budget` games (14,000), so it ends inside its 15 minutes however many games the crawler finds. There are three tiers:
  - **busy** games, every slot. These are the biggest games, down to a cutoff that starts at 20 players (`quiet_ccu`) and rises until the poll fits. On 2026-12-10 it came to about 50 players.
  - **quiet** games (some players, under the cutoff now and at their 24-hour peak), every 4th slot (`quiet_every_n_cycles`).
  - **empty** games (no players now or in 24 hours), every 16th slot, so every 4 hours (`empty_every_n_cycles`).

  New games are always polled once. The rotating tiers are staggered by ID, so each poll carries an even share. A skipped game's last value is carried for up to 3 slots in totals, charts and scoring; an empty game's is 0 anyway. Each poll's log line names its cutoff.
- **Stored per snapshot:** playing, visits, favorites, max players, created and updated dates.
- **Votes:** likes and dislikes for each game once an hour. Since v7 each poll fetches a quarter of the games (`votes_every_n_cycles` = 4, picked by universe ID), mixed in between the player-count batches. Before, every game was fetched in one poll an hour, which made that poll take about 30 minutes and skip the next 15-minute slot.
- **Zero player counts:** a 0 → 0 snapshot isn't stored, to keep the database small.
- **Rate limits:** every endpoint's `x-ratelimit-*` headers are read and respected. A 429 or 5xx backs off exponentially (15 s, 30 s, 60 s … up to 10 min, plus jitter), and `retry-after` is honoured.
- **Failed polls:** if more than half of a poll's batches fail, the poll is marked failed and an alert is raised.

### Server sampler
- Every hour it reads one page (up to 100 servers) of the public server list for the 30 biggest games.
- From each page it records fill, full share, ping and FPS spread, and how often servers share the same player count.
- This endpoint allows only 3 requests a minute in total and returns a partial list, so these numbers are a sample.

### Estimating the total
- **A sum is a floor.** Summing `playing` over the games we know gives the floor every public tracker reports.
- **Fitting the curve:** a power law is fitted to the rank curve of the biggest games (ranks 20–200). The tracker finds the rank where our coverage stops being complete: the local slope breaks away from the head's.
- **Extending the tail:** the curve is extended from that rank to the number of games with anyone in them, assumed at **20k / 36k / 60k** (low / mid / high).
  - The assumption comes from RoWatcher: 99.8% of about 18M experiences are empty at any moment.
  - That assumption is where the range comes from. Change it under `[estimate]`.
- **First test:** on the probe data this gave 11.71M (11.31–12.06M), against RoWatcher's 11.8M ten minutes later.
- **Validation:** totals are checked against the reference points in `research.py`, and the gap is logged (Research view).

### Suspected bots (scoring)
- **Signal plugins:** each signal is a file in `ccutracker/scoring/signals/`, and each returns a score (0–1) and a confidence (0–1) per game:

  | Signal | Looks for |
  |---|---|
  | `diurnal_flatness` | no day/night cycle |
  | `visits_rate` | new visits per player-hour |
  | `engagement_ratio` | favorites and likes for the game's size |
  | `step_jumps` | sudden steps and cliffs |
  | `server_pattern` | uniform servers |
  | `spike_small_new` | spikes in small or new games |
  | `vote_gap` | votes moving without traffic, and rollbacks |
  | `co_movement` | crowds leaving one game for another |
  | `afk_design` | games built for idling |

- **Two models:** a logistic **bot** model and a separate **AFK** model, so AFK farms aren't called bots. A bot score above 0.45 needs at least two independent bot signals to agree.
- **Weights:**
  - The weights start from priors based on the research.
  - They are fitted to the research-labelled games (botted, real or AFK-heavy) with a pull back toward the priors.
  - Evidence counts less as it ages (one-year half-life), and much less when it has been rebutted.
- **Refitting:** happens on `ccu recalibrate` and automatically when enough new labelled data arrives.
- **Score to bot players:** a score becomes a share of that game's players as a range (low / mid / high, at most 60% at a score of 1.0). The ranges are summed across games, plus a 0–3% background of bots no signal can see.
- **Sanity check:** the platform total is compared with the published range. The only published figure is Hindenburg, 20–30% of *daily users including alts*, and the dashboard explains the gap.

### Adding a signal
- Copy any file in `ccutracker/scoring/signals/` and change it.
- It needs:
  - a `Signal` subclass with a name, label (`bot` or `afk`), title, description, evidence note and prior weights;
  - a `compute(ctx, game)` method returning `SignalResult(score, confidence, detail, values)`;
  - a module-level `SIGNAL = YourSignal()`.
- It is loaded automatically, starts at its prior weight, and joins the next refit.

### Fresh research
- `recalibrate` can't search the web.
- To add evidence, ask Claude Code to run `/deep-research` (or `/autoresearch-deep`) with the same evidence JSON format. Save the new `evidence_*.json` files in a new `research_notes/<title>/` folder, then run `.\ccu recalibrate`.
- **Current labels (v3):** a `labels_*.json` file in a research folder says what a game is like *now*: `{"universe_id", "game_name", "label": "botted" | "real" | "afk" | "mixed", "confidence", "as_of", "reason"}`. For weight fitting, a game's newest current label replaces the label combined from its evidence. The fit compares labels with the last 3 days of signals, so it needs the present, while evidence often describes the past; MM2 had five bot waves in 2026 but looks real today. A current label fades with age like evidence. Like evidence, it **never sets a game's score**; scores come only from the game's own data. When a game changes (a new bot wave starts), add a row with a newer `as_of`. The first file is `research_notes/Roblox bot share by game/labels_current.json`.
- **Stated bot shares (v6):** a current label may add `"bot_share"` (0-1, or a percent), optional `"bot_share_low"` / `"bot_share_high"`, `"bot_share_confidence"` (defaults to the label's) and `"bot_share_source"`. A bot score becomes a share of a game's players through a curve, `max × score^exponent`, which starts at `max_bot_fraction` (0.6) × score². Recalibrate fits the two numbers once **3 games** state a share; games labelled real count as mostly human (2%), and the starting curve still counts a little, so labels move it partway. With fewer than 3 the starting curve stays: tested on the server's scores, one game alone pushed the platform estimate from about 1% to 15-33%, because almost every game scores close to the others. Fitting can raise the top of the curve to 100%, so there is no fixed ceiling any more. A stated share **never sets that game's own estimate**. The research page shows the curve and the stated shares.
- The current research is `reports/Roblox CCU tracker and bot calibration.md`, with its notes and evidence files in `research_notes/`.

## Past history from RoWatcher (v4)

The tracker only knows what it has polled itself. For the months before it started, it imports each game's **daily** average, lowest and highest player count from [RoWatcher](https://rowatcher.com/developers), whose public API is free with credit (CC BY 4.0). Its terms allow automated use of the documented API within its rate limits, and that is all this does:

- One request every ~3 minutes, at most 450 a day (RoWatcher allows 500 per IP), and a full stop until midnight UTC if it ever answers 429.
- Labelled games first, then the 2,000 biggest, up to 730 days back. The first run takes about 4–5 days. After that each game is fetched again every 14 days (only the recent weeks), so RoWatcher's days and ours overlap and can be compared.
- The data goes in its own tables (`ext_daily`, `ext_imports`), never mixed with our own measurements. On a game's chart (30d, 1y or All) it fills the days before our own data, with a credit line under the chart.
- **It's the second source (v5).** In the scores, RoWatcher's days count 0.7× our own at best. On days both cover, the tracker compares the daily averages: within 10% they keep 0.7, and the further apart they are the less they count, down to 0.14 at 50% or more. Until three shared days exist it counts 0.45. Wherever we have a well-polled day of our own, ours is used instead. The game page says how well the two agree.
- **Two signals use it (v5):**
  - *Above the floor of its last overnight drop* (bot). It finds days a game lost half its players and stayed down, after a level that had held for several days. That's how Roblox's bot removals look: MM2's waves, PS99 on 19 Aug. It then scores how far above that floor the game sits now (1.3× → 0, 3× → full). One-day event spikes and quick recoveries don't count, and old drops count less (90-day half-life). Since 0.8.3 a drop is measured against the whole platform: big games all fall about 25% every Monday and more when a holiday ends, so only the part beyond the day's median drop counts. Days a game was offline (lowest count near 0: a takedown or outage) don't count either. On 407 big games' history this cut drops from 68 games to 23.
  - *Flat days for weeks* (AFK). The median of each day's low ÷ high over 30 days. PS99 and Bee Swarm, both AFK-heavy, were the flattest.
- Turn it off with `[history] enabled = false` in `config.toml`.

## Past history from Rolimons (v8)

Rolimons' terms forbid scraping, so the owner asked first. Rolimons answered by email (2026-12-13) that this personal tracker may use some of their data, read slowly from their game pages, since there is no API. The import stays inside what was asked for:

- **Which games:** the labelled games plus the 500 biggest, once each. Then it stops for good. Games that join the top 500 later aren't added.
- **How fast:** one page every 45 seconds (about 6.5 hours in all). A 403 or 429 stops it for a day. Three pages in a format it doesn't know stop it until the next restart.
- **What it keeps:** only the player counts from the last 183 days (about 6 months), as daily average, lowest and highest. That's every 6 hours for older days, hourly for the last month, every 10 minutes for the last week. Nothing else on the page is stored.
- **Never republished.** It sits in its own tables (`roli_daily`, `roli_imports`) inside `data/`, which isn't in git. The game page credits it.
- **It's a second source, like RoWatcher.** It gets the same agreement check against our own polls and counts 0.7× ours at best. Where both outside sources cover a day, the one that agrees better with our polls is used. The overnight-drop signal ignores a drop that falls on a switch from one source to the other.
- Turn it off with `[rolimons] enabled = false` in `config.toml`.

## Running it on BoboServ (PufferPanel)

`main.py` runs the tracker and the dashboard in one process (`ccu serve`), so one PufferPanel server holds both. It needs Python 3.11+ and nothing from pip.

**First upload**
1. Stop the tracker on your PC (`.\ccu stop`). A clean stop folds everything into `data/tracker.db`.
2. In PufferPanel, make a new server from the same "discord.py Bot" template as Mimic. Its pip step may fail (Ubuntu blocks pip into the system Python); that's fine, nothing needs installing.
3. Unzip `dist/ccu-tracker-v8.zip` into the server's folder, so `main.py` sits at the top.
4. To keep your data, make a `data` folder there and upload your PC's `data/tracker.db` into it. Without it, the tracker starts fresh.
5. Start the server. The console shows `dashboard at http://<your server's Tailscale IP>:8787/` and `tracker started`.
6. Open `http://boboserv:8787` on any of your own Tailscale devices. Friends' Tailscale keys can't reach it.

**Stopping:** PufferPanel's Stop button, or type `stop` in its console. Both finish the current write and make a backup. The dashboard's Start/Stop button is hidden in this mode.

**Updating later:** replace `ccutracker/`, `research_notes/` and `main.py` from the new zip. Keep `config.toml` and `data/`.

**Server settings** (in the zip's `config.toml`): `[gui] host` is BoboServ's Tailscale address and `allowed_hosts` lists the names the dashboard answers to. Requests under any other host name are refused, which blocks DNS-rebinding tricks. If Tailscale isn't up yet after a reboot, the dashboard keeps retrying every 15 s while the tracker runs.

**Don't run both.** If the tracker also runs on your PC, both poll Roblox and the two databases split. Use one.

## Data and storage

```
config.toml              settings
ccu.cmd                  .\ccu <command>
ccutracker/              the program (Python, standard library only)
  web/                   the dashboard (HTML, CSS, JS, vendored uPlot)
  scoring/signals/       one file per bot/AFK signal
research_notes/          research notes, evidence_*.json and labels_*.json (loaded into research_evidence)
reports/                 the cited research report
tests/                   unit tests:  python -m unittest discover -s tests -v
data/                    created on first start (git-ignored)
  tracker.db             SQLite database
  backups/  logs/  exports/
```

- **Retention:** full-resolution snapshots for 30 days, hourly averages for a year, and daily averages forever. Data is rolled up before anything is deleted.
- **Logs** rotate at 5 MB × 5 files in `data/logs/`. Warnings and errors are also shown in the dashboard.
- **Database size** is shown in `status` and the dashboard, with a warning past 2 GB (`storage.db_warn_mb`).
- **Free disk space** (v8) is checked every minute and shown on the health page. Below 20 GB (`storage.disk_warn_gb`) it raises a warning alert, below 5 GB a critical one, and says so in the log once an hour. A full drive stops every write. (On 2026-12-13 SQLite answered "database or disk is full" with plenty of disk free: PufferPanel gives each server a 50 MB `/tmp`, and SQLite kept its scratch files there. Since 0.8.1 it keeps them in memory.)
- **API changes:** if Roblox changes an endpoint's response shape, the tracker logs it, raises an alert and keeps going with the fields it still understands.

## Rules it keeps

- **Public endpoints only:** no cookies, no login, no proxies, and every rate limit respected. The User-Agent is a plain `ccu-tracker/0.1` with no personal details.
- **Terms of Use:** §9.2 forbids harvesting and machine learning on data gathered from Roblox, and §4.3 requires respecting rate limits. This tool keeps its data on your PC for personal use and fits only a handful of weights. Don't publish its data or run it as a service.

## What's still weak

- **Few labels:** the calibration rests on about 20 labelled games, mostly from news and DevForum posts. Most are labelled "mixed" (botted and real reports at once), so the fitted weights stay close to the priors for now.
- **The bot share can't be checked against anything solid:** the only published figure measures something else (DAU including alts, 2024). Roblox has kicked bots in real time since 2026-08-19, so bots that leave no visible pattern are invisible to us. The 0–3% background is a guess.
- **The total depends on one assumption:** the active-games count (20k–60k) comes from a single tracker (RoWatcher). The estimate also moves as coverage grows: 11.7M on the probe's 1,382 games, 13.5M on 3,500 and 12.9M on 8,400 (82% coverage). Give it a day of crawling before trusting the level.
- **Scores need history:** most signals compare a game with its own past, so expect about a day of polls before scores mean anything.
- **Server lists:** the public list is partial (59% of players in one test) and limited to 3 requests a minute. Roblox may also put it behind a login one day.
- **Visits:** what the visits counter counts isn't documented, so the visits-per-player-hour signal has low confidence.
- **Poll pace:** 20 requests a minute is about 1,000 games a minute, so the 14,000-game budget leaves room for a few 429 back-offs. As the crawler finds more games, the busy cutoff rises, and small games' numbers get older (up to 45 minutes; empty games, up to 4 hours). If the log warns that a poll can't fit even with no busy games, raise `empty_every_n_cycles` or the interval.
