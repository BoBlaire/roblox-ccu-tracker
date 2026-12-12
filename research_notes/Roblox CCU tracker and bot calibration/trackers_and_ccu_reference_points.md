# Roblox CCU trackers and public total-CCU reference points

Researched 2026-12-10. Tiers follow `wiki/references/Research Rules.md` (T1 = Roblox itself; T2 = established press citing its source; T3 = tracker sites / blogs; T4 = forum posts; snippets are pointers only). Quotes are word-for-word from the page as returned by WebFetch (about 125-character limit), or from local `pdftotext` of Roblox's shareholder-letter PDFs (marked "local read", not re-checked by an auditor). CCU = concurrent users at one moment; DAU = unique daily users. Never compare the two directly.

## 1. How the trackers estimate total online players, and what they publish

### Takeaway
Every tracker whose method could be read computes its "total" as a **sum of the per-game `playing` counts from Roblox's public games API across the games it tracks**, with no extrapolation for untracked games and no stated bot/AFK filtering. They differ mainly in coverage (from ~98k games to "18.0M experiences") and poll interval (5 min to 12 h). Current tracker totals (Dec 2026) sit around 9–16M; none publishes a platform record matching Roblox's 2025 peaks because most started tracking in 2026. RoMonitor Stats and Rolimons could not be read for a method.

### Cited Findings

**RoWatcher (rowatcher.com)** — T3, self-description
- Method: "RoWatcher queries Roblox's public games API for every tracked universe every 5 minutes and sums concurrent players." Current total shown: 11.8M as of 2026-12-10 20:00 UTC; 24-hour range 9.3M–13.9M, average 11.6M; "18.0M Roblox experiences" tracked, ~20K with players online at the snapshot — [RoWatcher Roblox Player Count](https://rowatcher.com/roblox-player-count) (read 2026-12-10)
- Same method in its explainer: "RoWatcher continuously polls Roblox's public web API for live presence across every game it can discover", "summed across the 8.5 million games RoWatcher tracks" (a "June 2026 snapshot") — [How Many People Play Roblox Right Now?](https://rowatcher.com/news/how-many-people-play-roblox-right-now) (undated; "June 2026 snapshot")
- Admits undercount: "treat the platform total as a continuously-updated floor, not a Roblox-official figure", because "Brand-new or unlisted experiences may not be included for a short window." — [same page](https://rowatcher.com/news/how-many-people-play-roblox-right-now)
- No mention of bots, AFK or private servers on either page. No all-time peak or tracking start date published on the player-count page — [RoWatcher Roblox Player Count](https://rowatcher.com/roblox-player-count)
- Note: game-count figures differ between pages (8.5M in the June 2026 article vs 18.0M on the 2026-12-10 live page); likely catalogue growth/different definition, not explained by the site.

**ROLearn (rolearn.dev)** — T3, self-description in its Q3 2026 trend report (dated 4 December 2026)
- Sampling: the 300 largest games about every five minutes, the rest about three times a day; readings start 1 May 2026 — [ROLearn Q3 2026 Market Trends](https://rolearn.dev/trend-reports/q3-2026-market-trends/)
- Total = sum of **monthly averages** (mean of daily means) for games averaging 50+ concurrent players: July 2026 15.03M, August 14.86M, September 13.47M, Q3 average 14.46M (vs 12.08M for May–June) — [same](https://rolearn.dev/trend-reports/q3-2026-market-trends/)
- Explicitly separates CCU from DAU: "A sum of concurrent players is much smaller than a count of daily users and the two cannot be converted into each other." — [same](https://rolearn.dev/trend-reports/q3-2026-market-trends/)
- Covers "only players in public games"; no statement about bots/AFK or undercount — [same](https://rolearn.dev/trend-reports/q3-2026-market-trends/)
- Note: these are averages, not peaks; a validator must not compare them to peak records.

**RoStats (rostats.io)** — T3
- Peaks are "Highest single reading since we started tracking each game (18 Sep 2026 for most)"; games "sampled every 5 minutes to 12 hours by game size"; "Earnings and session length are estimates." No platform-wide total or record on its records page — [RoStats Records](https://rostats.io/records) (data through Dec 9, 2026)

**RBLXDB (rblxdb.com)** — T3
- "From RBLXDB's own hourly readings, tracking since 17 August 2026"; records are "records _in our window_". No platform-wide record published — [RBLXDB Records](https://rblxdb.com/records) (undated page)

**Bloxodes (bloxodes.com)** — T3
- Platform CCU shown as "11.4M" labelled "Latest tracked-game total"; tracked games "97,890" labelled "Public stats index"; scope "Aggregate Roblox activity across games tracked by Bloxodes"; no method or interval stated — [Bloxodes Platform Stats](https://bloxodes.com/stats/roblox-platform) (read 2026-12-10)

**Rolimons (rolimons.com)** — T4 (DevForum post by the site's own account)
- Tracks a curated list, not all games: "To get your game tracked just join our Rolimon’s Developer Community Discord server and ask to have it added." and "Note that we do have a few requirements for adding games" — [Rolimon's Game Analytics DevForum post](https://devforum.roblox.com/t/rolimons-game-analytics-free-statistics-for-roblox-games/491663) (2020-03-22, author "Rolimon")
- Interval: "Most game data is scanned every ten minutes" — [same](https://devforum.roblox.com/t/rolimons-game-analytics-free-statistics-for-roblox-games/491663)
- The author said RTrack tracks every game and Rolimon's has "no plans to follow" that approach (reply 2020-03-22) — [same](https://devforum.roblox.com/t/rolimons-game-analytics-free-statistics-for-roblox-games/491663)
- The current games page (rolimons.com/games) showed only a "Most Playing" sort, no total-online figure, game count or method in what WebFetch could read — [Rolimons games](https://www.rolimons.com/games)

**RoMonitor Stats (romonitorstats.com)** — not readable
- The homepage returned only the site name to WebFetch (renders by script); no about/FAQ/methodology text could be read and searches found no methodology page — [romonitorstats.com](https://romonitorstats.com/)

**Offpath (offpathgames / "Offpath")** — origin of the most-reprinted platform totals
- PocketGamer.biz: "These record figures were highlighted by Roblox strategy consultant James Purell on LinkedIn, using data from Offpath." — [PocketGamer.biz, 2025-08-27](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/)
- Pocket Tactics on the 2024 10M record: "According to a recent report from Roblox analyst 'offpathgames' on social media." — [Pocket Tactics, updated 2024-08-06](https://www.pockettactics.com/roblox/concurrent-users)
- Offpath's own method was not found (see Gaps).

**Older trackers**
- RTrack claimed to track every game (per Rolimon's 2020 reply above); a search snippet said it had "data stored for 60,603 individual Roblox games" — snippet only, not read ([DevForum RTrack thread](https://devforum.roblox.com/t/rtrack-free-roblox-analytics/355382)).

### Inferences
- The common method (sum of `playing` across tracked universes) structurally **undercounts** the true platform CCU: it misses players not attributed to a public game in the API (private/reserved servers depending on API behaviour, unlisted/new games, users in menus/avatar editor/chat on the app). None of the trackers quantifies this gap.
- None of the readable trackers says it filters bots or AFK players; their totals count whatever the API reports.
- Because poll intervals range from 5 minutes (top games) to 12 hours (long tail), a tracker's instantaneous "total" mixes fresh readings for big games with stale readings for small ones.
- For validation, tracker totals in Dec 2026 (RoWatcher 9.3–13.9M over 24 h; Bloxodes 11.4M) are mutually consistent at roughly ±15%, which is a usable sanity band for a new tracker built the same way.

### Gaps
- RoMonitor Stats' method, coverage and poll interval: the site renders by script and no methodology text was found. Ask the owner to look at its About/FAQ page in a browser.
- Rolimons' current game count and whether it shows a platform total: not visible to automated reads.
- Offpath's method (how its 47.4M/32.7M/10.1M totals were computed, games covered): not found; its LinkedIn/X posts were not reachable.
- Bloxbiz/Gamefam reports: not researched within the budget; no Gamefam/Bloxbiz platform-CCU methodology found.
- No tracker publishes how it handles private servers or bots.

## 2. Dated table of public Roblox total-CCU reference points

### Takeaway
Roblox itself publishes no live counter; its only platform CCU figures come in occasional newsroom posts and shareholder letters (June 2025: peak 13.9M in April, 30.6M in June; Q3 2025: "over 45 million concurrent users on August 23, 2025"). Third-party (Offpath) platform figures fill in the rest. No platform record after August 2025 was found, and the 2026 shareholder-letter coverage seen talks about DAU, not CCU.

### Cited Findings

**Platform-wide CCU (all experiences)**

| Date of peak | Figure | Metric | Source (origin) | Tier |
|---|---|---|---|---|
| 2023 (date not given) | "just over 7 million" | prior platform CCU peak | [Pocket Tactics](https://www.pockettactics.com/roblox/concurrent-users), citing offpathgames | T2 relaying T3 |
| Sun 2024-08-04 | 10,128,096 | platform CCU record (first >10M) | [Pocket Tactics, upd. 2024-08-06](https://www.pockettactics.com/roblox/concurrent-users) — "broke new ground on Sunday, August 4, 2024"; origin offpathgames. Exact figure from a search snippet of the same page; the fetched text confirmed only "surpassed 10 million" | T2 relaying T3 |
| Q3 2024 | 10.6M | quarter peak | [PocketGamer.biz 2025-08-27](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/), Offpath via James Purell | T2 relaying T3 |
| April 2025 | 13.9M | monthly peak | Roblox newsroom: "helped double Roblox's peak concurrent player count from 13.9 million in April to 30.6 million in June 2025" — [Roblox, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games) | **T1** |
| June 2025 | 30.6M | monthly peak ("most recently exceeding 30 million concurrent players") | [Roblox newsroom, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games) | **T1** |
| 2025-06-14 | 25,810,202 | "players across all games" | search snippet only (source page not read) | unverified |
| July 2025 | 32.7M | monthly peak | [PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/), Offpath | T2 relaying T3 |
| Sat 2025-08-23 | **"over 45 million"** | platform CCU record | Q3 2025 shareholder letter (2025-10-30): "multiple new records for concurrency, including over 45 million concurrent users on August 23, 2025" — [Q3 2025 Shareholder Letter PDF](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read) | **T1** |
| Sat 2025-08-23 | 47.4M | platform CCU record | "Roblox’s peak concurrent user count has hit a record 47.4 million this month" — [PocketGamer.biz 2025-08-27](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/), Offpath | T2 relaying T3 |
| Sat 2025-08-23, "around 8 AM Pacific Time" | 47.3M | platform CCU record | "47.3 million users were online on August 23" — [Wccftech 2025-08-27](https://wccftech.com/roblox-sets-record-concurrent-users-gaming-platform/), linking Instagram account bloxy.news as source | T3 (social origin) |
| Aug 2025 weekend | "over 45 million" | headline figure | [PC Gamer](https://www.pcgamer.com/games/sim/roblox-had-more-concurrent-players-than-the-entirety-of-steam-over-the-weekend-as-it-reeled-in-over-45-million-users) — headline only readable; body/source not readable | T2, unread |

Steam comparison: Purell "compared Roblox’s new record 47.4m concurrent users to Steam’s 41.2m" — [PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/).

Year-over-year: "up from 10.6m in Q3 2024 to the new record 47.4m in Q3 2025" (347%) — [PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/).

Roblox's Q3 2025 letter also ties concurrency to cost: infrastructure costs rose, "largely driven by third-party cloud infrastructure expenses to support large increases in concurrent players during the quarter" — [Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read).

**Tracker-sum platform figures (sums of tracked games, not records)**

| Date | Figure | Metric | Source |
|---|---|---|---|
| June 2026 snapshot | ~10.8M "right now"; weekly trough ~7M, weekend-evening peak "toward 16 million" | RoWatcher sum | [RoWatcher](https://rowatcher.com/news/how-many-people-play-roblox-right-now) |
| undated snapshot | ~9.3M | RoWatcher sum | [RoWatcher concentration article](https://rowatcher.com/news/half-of-all-roblox-players-are-in-just-100-games) |
| Jul / Aug / Sep 2026 | 15.03M / 14.86M / 13.47M | ROLearn sum of **monthly averages**, games ≥50 avg | [ROLearn, 2026-12-04](https://rolearn.dev/trend-reports/q3-2026-market-trends/) |
| 2026-12-10 20:00 UTC | 11.8M (24 h: 9.3–13.9M, avg 11.6M) | RoWatcher sum | [RoWatcher player count](https://rowatcher.com/roblox-player-count) |
| 2026-12-10 | 11.4M | Bloxodes "Latest tracked-game total" | [Bloxodes](https://bloxodes.com/stats/roblox-platform) |

**Single-game CCU records (single experience, not platform)**

| Date | Game | Figure | Source | Tier |
|---|---|---|---|---|
| March 2025 | Dead Rails | "spiked to 1 million concurrent users" | [Roblox newsroom 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games) | T1 |
| last weekend of May 2025 | Grow a Garden | first game to 10M CCU | [ProGameGuides](https://progameguides.com/roblox/roblox-history-made-grow-a-garden-hits-10-million-concurrent-players-first/) (snippet only; progameguides blocks reads) | unverified |
| by 2025-06-24 | Grow a Garden | "with 21.6 million users playing simultaneously" (Guinness record) | [Roblox newsroom](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games) | T1 |
| June 2025 | Grow a Garden | 21.3M (article) / 21.1M (Purell/Offpath) | [PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/) — the article gives both without reconciling them | T2 |
| July 2025 | Grow a Garden | "nearly 22 million" ("what was then a world record") | [Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read) | T1 |
| 2025-08-23 | Steal a Brainrot | second game past 20M | [PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/) | T2 |
| early Oct 2025 (published 2025-10-07) | Steal a Brainrot | "a record 25.4 million concurrent users" (no source named) | [PocketGamer.biz 2025-10-07](https://www.pocketgamer.biz/robloxs-steal-a-brainrot-becomes-first-game-to-surpass-25m-concurrent-players/) | T2 (source unnamed) |
| "Earlier this month" (Oct 2025) | Steal a Brainrot | "eclipsed 25 million concurrent players" | [Q3 2025 letter, 2025-10-30](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read) | T1 |
| "in September 2025" | Steal a Brainrot | "reached an all time record of 25 million concurrent users" | [Q4 2025 Shareholder Letter PDF](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q4/Q4-2025-Shareholder-Letter.pdf) (local read) — **conflicts in month** with Roblox's own Q3 letter ("earlier this month" = October) | T1, inconsistent |
| 2025-10-11 | Steal a Brainrot | 25,868,678 | search snippet only (Wikipedia-derived) | unverified |
| 2026-09-19 | Steal An Egg and Collect Rare Pets | 14,313,917 (RoStats, 5-min readings) / 12,667,024 (RBLXDB, hourly, no date) | [RoStats](https://rostats.io/records); [RBLXDB](https://rblxdb.com/records) | T3, two trackers disagree by ~13% (sampling interval likely) |

The Q3 2025 letter also says Grow a Garden, Steal a Brainrot and 99 Nights in the Forest "each ... achieved concurrent user peaks which would have exceeded those of our entire platform last year" — [Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read). No numeric 99 Nights peak from Roblox was found.

**Does Roblox publish platform CCU?**
- No live counter or regular metric found. Roblox reports DAU and Hours in earnings; CCU appears only as occasional records (newsroom June 2025; Q3 2025 letter). The Q4 2025 letter (local read) mentions only the Steal a Brainrot single-game record, no platform CCU figure. RoWatcher: "Roblox reports DAU in its official earnings; it is a different metric for a different question." — [RoWatcher](https://rowatcher.com/news/how-many-people-play-roblox-right-now)
- Q3 2026 results: coverage reports DAU 138M (down 9% YoY) and names games entering the top 20 "ranked by concurrent players", but no platform CCU figure was found in that coverage — [GamesBeat](https://gamesbeat.com/roblox-grows-revenues-in-q3-by-16-but-stock-falls-in-after-hours-trading/) (snippet-level; letter itself not found at the guessed IR URL, 404).

### Inferences
- **Tracker vs Roblox on the same peak (2025-08-23):** Roblox says "over 45 million"; Offpath 47.4M, bloxy.news 47.3M. These are not in conflict ("over 45" includes 47.x), but the tracker figure is *higher* than Roblox's rounded floor, so there is no evidence that Offpath undercounted at the record peak. Unit check: both are instantaneous platform CCU on the same day; the exact Roblox number is not public.
- **June 2025:** Roblox's 30.6M June peak vs Offpath's July 32.7M are different months, not comparable as a check.
- Platform CCU has fallen sharply since the August 2025 peak: Dec 2026 tracker sums ~9–14M per day versus 45M+ then, consistent with Roblox's DAU decline to 138M in Q3 2026 (down 9% YoY per GamesBeat). A validator should not use 2025 records as the expected level for late 2026.
- Ratio check for a validator: Roblox's Q3 2025 DAU was 151.5M (Q3 2025 letter) with a quarter peak of 45M+; ROLearn's Q3 2026 monthly-average sum of ~13–15M against 138M DAU. Peak-CCU/DAU and average-CCU/DAU ratios are derived here, not published by anyone.

### Gaps
- No Roblox-published platform CCU for 2024 or 2026 found. The 2026 Q1–Q3 shareholder letters could not be located at the guessed IR URLs (404); their text was not searched for "concurren". Read them from ir.roblox.com by hand to confirm.
- The exact Roblox figure behind "over 45 million" is not public.
- 2024 platform records rely on Offpath via press (one origin). No Roblox confirmation of the 10.1M (Aug 2024) record.
- Earnings-call mention of a "45 million peak concurrency" came from search snippets of transcripts; not read word-for-word (the letter covers the same fact at T1).
- 99 Nights in the Forest numeric peak: not found from a primary source (RoStats lists 2,173,929 on 2026-10-17, which is a 2026 reading, not its 2025 peak).

## 3. Tracker vs official, concentration, and daily pattern

### Takeaway
No published analysis quantifies how much trackers miss versus Roblox. Concentration is consistent across sources: the top 10 games hold ~23–27% and the top 100 ~47–50% of tracked CCU; over 99% of experiences have zero players at any moment. Platform CCU follows a strong weekly cycle: trough Tuesday ~08:00 UTC, peak Saturday ~19:00 UTC, about 2.2× peak-to-trough.

### Cited Findings

**Tracker vs official**
- No article or post comparing tracker totals with Roblox's announced numbers was found. The only same-day pair is 2025-08-23: Roblox "over 45 million" ([Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf)) vs Offpath 47.4M ([PocketGamer.biz](https://www.pocketgamer.biz/robloxs-peak-concurrent-user-count-hits-record-474m-as-steal-a-brainrot-and-grow-a-garden-compete/)).
- Trackers describe themselves as floors: RoWatcher says its figure is "the sum across the games we track rather than an official Roblox figure" but covers "the large majority of the platform" — [RoWatcher concentration article](https://rowatcher.com/news/half-of-all-roblox-players-are-in-just-100-games).

**Concentration**
- RoWatcher snapshot (~9.3M total, ~8.5M games tracked): "The top 100 games hold **half** of all concurrent players (49.8%)." "The top 1,000 hold **79%**." "only about **18,800 had a single live player**" — "99.8% of the catalogue sitting at zero." — [RoWatcher, undated snapshot](https://rowatcher.com/news/half-of-all-roblox-players-are-in-just-100-games)
- RoWatcher June 2026: "The top 10 games hold about 23% of all live players." "Only 12 games have more than 100,000 players right now." — [RoWatcher](https://rowatcher.com/news/how-many-people-play-roblox-right-now)
- ROLearn monthly averages, Jul/Aug/Sep 2026: biggest game 3.6% / 4.5% / 13.4% (Steal An Egg in Sept); top 10 23.7% / 24.3% / 27.3%; top 100 46.5% / 47.1% / 47.7%; games averaging 50+: 9,036 / 8,812 / 8,440; 1,000+: 1,717 / 1,647 / 1,536; 10,000+: 195 / 187 / 163; 100,000+: 14 / 15 / 12 — [ROLearn, 2026-12-04](https://rolearn.dev/trend-reports/q3-2026-market-trends/)
- RoWatcher live page, 2026-12-10: ~20K of 18.0M experiences had players online — [RoWatcher player count](https://rowatcher.com/roblox-player-count)
- Roblox (T1, engagement not CCU): "Engagement in experiences outside the top 10 grew 58% year-over-year in Q3" 2025 — [Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf) (local read)

**Daily / weekly pattern**
- RoWatcher, 89 days of ~5-minute readings averaged into 168 weekday×UTC-hour buckets: busiest "Saturday around 7pm UTC, about 16 million players online"; quietest "Tuesday around 8am UTC, about 7.3 million"; weekends average "12.2 to 12.5 million", weekdays "8.7 to 9.8 million" — [RoWatcher, When Is Roblox Busiest?](https://rowatcher.com/news/when-is-roblox-busiest-we-mapped-every-hour-of-the-week) (undated; window not given). Peak/trough ≈ 2.2× (our calculation).
- "The platform fills up after school and on weekends and empties out in the early-morning hours, every single week." — [RoWatcher](https://rowatcher.com/news/how-many-people-play-roblox-right-now)
- Roblox engineering (T1): "On Friday, additional cloud resources are provisioned to ensure that the platform is prepared for peak weekend usage." and "The surge of millions of users on Saturday can often trigger hundreds of alerts." — [Roblox newsroom, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games)
- Both platform records cited above fell on Saturdays/Sundays (2024-08-04 Sunday; 2025-08-23 Saturday, "around 8 AM Pacific Time" per [Wccftech](https://wccftech.com/roblox-sets-record-concurrent-users-gaming-platform/)).
- A separate RoWatcher article (snippet only, not read) claims Saturday concurrency climbs from 10–11 AM EST and weekends add ~2–4M per hour — [RoWatcher weekend effect](https://rowatcher.com/news/the-roblox-weekend-effect-how-school-bells-shape-a-platform) (unverified).

### Inferences
- A validator comparing a tracker total to a reference must match the time of week: the same tracker can read ~7M on a Tuesday morning UTC and ~16M on Saturday evening UTC. Compare peaks with peaks (Saturday ~15:00–20:00 UTC) and daily averages with daily averages.
- The record peak (2025-08-23 ~08:00 PT = ~15:00 UTC) sits inside the Saturday-afternoon-UTC peak window; event-driven peaks (game updates on Saturdays) stack on the weekly cycle.
- Because the top 100 games hold ~half and the top 1,000 ~80% of tracked CCU, a tracker that covers only the top ~1,000 games would read about 79% of a full-catalogue sum (derived from RoWatcher's snapshot); Rolimons-style curated lists will undercount by more.

### Gaps
- No published estimate of how many players are online outside any public game (menus, private servers), so the size of the structural undercount is unknown.
- No source on bots/AFK share of Roblox CCU was found from any tracker or Roblox.
- RoWatcher's hourly analysis has no date or exact window, so its 7.3M/16M levels may not match the current (Dec 2026) level.
