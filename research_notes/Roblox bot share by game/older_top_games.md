# Bot, alt and AFK share in long-running top Roblox games (MM2, Royale High, Adopt Me!, Brookhaven RP, Blox Fruits, PS99, Bee Swarm)

Researched 2026-12-10. Tiers follow `wiki/references/Research Rules.md` (1 = Roblox or the game's developer, 2 = careful press/analysts, 3 = data/tracker sites and unchecked blogs, 4 = community posts). "Our calculation" means a number I derived from Rolimons' embedded history data, not a figure printed on any page.

**How the Rolimons numbers were read.** Each Rolimons game page (`https://www.rolimons.com/game/<root_place_id>`) embeds its whole CCU history as JSON (`<script id="game_history_json">`, keys `timestamps, players, avg_playtime, visits, upvotes, downvotes, favorites`). I downloaded the seven pages on 2026-12-10 (page clock `current_time_sec` 1796956519). The sample interval is **6 hours until 2026-11-10 18:00 UTC, hourly to 2026-12-04, then 10 minutes**, so daily max/min before 10 Nov come from only 4 samples a day and miss short peaks (MM2's history max is 2,181,667; the page's own all-time peak is 2,240,579). Royale High's IDs, checked on Roblox's API: universe **321778215**, root place **735030788** (`apis.roblox.com/universes/v1/places/735030788/universe` returned `{"universeId":321778215}`).

**Platform context (Tier 1).** Roblox's official account posted "Actioning Against Bot Accounts On Roblox" on the DevForum on 2026-08-19 (updated 2026-11-23). It names no games. Its key lines: "Earlier this week, we started actioning against bot accounts on Roblox and will continue to scale this enforcement effort." "Concurrent player counts may fluctuate over the next few weeks. During this time, detected bot accounts might be kicked from game sessions in real-time." "Games with a high share of bot activity may see a bigger shift." "We exclude all known bot engagement from Recommended For You (RFY) and are not making any changes to Discovery ranking as part of this enforcement." The FAQ says: "Growing and popular games can attract bot accounts." — [DevForum JSON](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json). The 2026-11-23 update is only about removing follows from bot accounts. Earlier, in its October 2024 reply to Hindenburg, Roblox said "our DAUs are not a measure of unique individuals accessing Roblox" and that "fraudulent accounts are created by bots to inflate user activity" — [80.lv, 2024-10-10](https://80.lv/articles/roblox-denies-accusations-of-inflated-stats-x-rated-hellscape).

## Q1. MM2: is the "450k to 150k, then back up" drop real? When, how big, how fast, and why?

### Takeaway
Yes, and it is one of several. Rolimons' history shows MM2 was inflated in **four waves** in 2026, and each ended in an overnight crash back to a ~130-210k floor. The crashes came on 18 Aug, 24 Aug, 26 Oct, and 3-4 and 12 Nov 2026. The owner's "450k to 150k, then climbed" matches **early November 2026**: a daily max of 446k on 1 Nov, then 250k max and 129k min on 4 Nov, back up to 607k on 10 Nov, then down to about 130k max and 49k min by 17-19 Nov. The first crash coincides with Roblox's platform bot enforcement, which Roblox confirmed (Tier 1) without naming MM2. The October and November crashes have no Roblox or Nikilis statement. In each wave, CCU rose while favorites did not and average playtime doubled, which is the signature of bots. Today's MM2 (about 145k mean and 197k peak on 2026-12-10, playtime 10.4 min, the same as MM2's pre-bot norm) looks mostly real.

### Cited Findings
- **Current state.** On 2026-12-10, Rolimons showed "Players 163,649 … Average Playtime 10.25 Minutes … All-Time 2,240,579 October 25, 2026 Past 30 Days 514,508 4 weeks ago Past 7 Days 240,304" — [Rolimons MM2](https://www.rolimons.com/game/142823291). Roblox's games API gave `playing` 161,366 the same evening (Tier 1, via `games.roblox.com/v1/games?universeIds=66654135`).
- **Normal MM2 before the bots, from Rolimons history (our calculation).** In Feb-Jun 2026, daily means were 130-200k, daily max 150-260k, average playtime about 10-12 min, and favorites +5-9k a day. In 2024-2025 the monthly max was 140-340k. — [Rolimons MM2](https://www.rolimons.com/game/142823291)
- **Wave 0, an earlier suspect.** From 2025-12-15 to 2026-01-19 the daily mean jumped from about 65k to 150-225k, and playtime from about 10.5 to 20-25 min. Favorites stayed about +1.5-2.5k a day, the same as before the jump. The wave ended abruptly on **2026-01-20** (daily min 61k, playtime 11.9). No public explanation was found. — Rolimons history (our calculation)
- **Wave 1 (July-August 2026).** On 2026-07-23 the 6-hour samples reached 457,800. They rose to 860,537 on 07-27 and 1,343,685 on 08-16, while playtime climbed from 10.9 to 24.5 min. Favorites per day only went from about 12k to 18k while CCU rose about 4x. — Rolimons (our calculation)
  - Elyxir (2026-11-08, an item seller) says there was a "reported record of 1.1 million concurrent players on July 23". Rolimons' 6-hour samples top out at 457,800 that day, so this is **unconfirmed** and probably wrong by date. — [Elyxir](https://www.elyxir.gg/news/murder-mystery-2/murder-mystery-2-bot-concerns-player-spikes-and-falling-ember-prices)
- **Crash 1 (2026-08-18).** At the same hour (06:00 UTC) a day apart, CCU went **985,911 → 211,574 (−78.5%)** (our calculation). At 18:00 UTC on 08-18 it was back to 983,954. — Rolimons
  - Community posts from that day:
    - "Murder Mystery 2 has lost around 500,000 CCUs within 2 hours" — [MM2 Overview on X, 2026-08-18](https://x.com/MM2Overview/status/2089531019422503141)
    - "Over half the players in MM2 were bots.. 🤯 Literally over 500,000 players." — [KreekCraft on X, 2026-08-18](https://x.com/KreekCraft/status/2089532724541374571)
    - "Bots get this disconnection messaging when joining MM2" — [Colbe on X, 2026-08-18](https://x.com/Colbemo/status/2089519048937603456)
    - The rebound was noted the same day: "That didn't last very long, did it" — [Colbe, 2026-08-18](https://x.com/Colbemo/status/2089787832252449208)
    - "Murder Mystery 2 lost 800,000 CCU after Roblox did a bot patch... and it's still full of bots💀 It's at 220,000 CCU right now." — [Lord CowCow on X, 2026-08-18](https://x.com/greenlegocats/status/2089609656188768729)
    - (X posts read through X's official oEmbed endpoint, publish.twitter.com.)
- **Crash 2 (2026-08-24).** CCU bounced back to 904,509 on 08-23 18:00, then fell to **187,089** by 08-24 06:00. Same hour a day apart: 516,471 → 187,089 (−64%). It stayed down; September daily means were 170-330k with playtime of 10-11 min. — Rolimons (our calculation)
- **Aggregators on wave 1.**
  - "From a peak of around 1.35 million to under 220,000". The same article also says "Roblox has not said how large the bot share really was" and marks "More than half of MM2 was bots" as "Not confirmed". — [kreativ58.de, 2026-08-29](https://kreativ58.de/en/news/roblox-bot-konten-mm2-spielerzahlen/) (Tier 3)
  - "over 85% of the game's 'players' were not real people". This article cites no source, and the site sells MM2 items. — [MMOEXP, updated 2026-08-21](https://www.mmoexp.com/News/murder-mystery-2-what-happened-to-1-35-million-players-the-mm2-bot-crisis-explained.html) (Tier 5 per our rules: no source, seller)
- **Wave 2 and crash 3 (October 2026).** CCU climbed from about 375k on 10-18 to 2,181,667 (6-hour sample) on 10-25, with playtime of 22-25 min. Favorites per day were *lower* (about 10-14k) than in the quiet weeks of September. Same hour a day apart: **1,836,693 → 208,239 (−88.7%)**, between 10-26 00:00 and 06:00 UTC. — Rolimons (our calculation)
  - "reached roughly 2.2 million at about 3:50 p.m. Eastern Time" and "approximately 1.6 million players disappeared within an hour" — [Elyxir, 2026-11-08](https://www.elyxir.gg/news/murder-mystery-2/murder-mystery-2-bot-concerns-player-spikes-and-falling-ember-prices)
  - KreekCraft: "MM2 lost 2 MILLION concurrent players 😳". Happy Gamer notes Roblox has not confirmed it. — [Happy Gamer, 2026-10-27](https://happygamer.com/mm2-loses-2-million-concurrent-players-roblox-bot-crackdown-170145/)
- **Waves 3-4 (November 2026).** CCU rose again on 10-28 to 11-02 (daily max 430-562k, playtime 20-26 min) and fell on 11-03/04 (same hour 308,453 → 128,936). It climbed to 607,177 on 11-10 (playtime up to 34.7 min), then crashed between 11-11 18:00 and 11-12 00:00 UTC: 504,592 → 236,145, and 140,353 by 06:00. Same hour a day apart: 407,205 → 140,353 (−65.5%). The low point was 17-19 Nov (daily max about 129-134k, min about 49k). Since then CCU has climbed slowly to a daily max of 197-240k with playtime of 10-11 min. — Rolimons (our calculation). No article or statement about the November crashes was found.
- **Stated causes of the inflation: event and item farming.**
  - Elyxir links the October wave to Halloween candy farming for Ember weapons: "116,800 candies" for the Emberbow track, top accounts with "more than 306,000 candies", and falling Ember item prices. It says none of this proves bots. — [Elyxir, 2026-11-08](https://www.elyxir.gg/news/murder-mystery-2/murder-mystery-2-bot-concerns-player-spikes-and-falling-ember-prices)
  - A DevForum user (Composer title, not staff) wrote: "These games have bots farming for hours at a time just to get rare items to sell in black markets." Another wrote: "Over 80% of MM2's CCU being bots is crazy". — [DevForum replies, 2026-08-19](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json)
- **Developer.** No statement by Nikilis about bots or the crashes was found. Elyxir also found "no Roblox explanation for the October overnight drop".

### Inferences
- If every lost player at the crash hour was a bot, the bot share at that moment was about **79% (18 Aug), 64% (24 Aug), 89% (26 Oct) and 66% (12 Nov)** of CCU (our calculation). These are upper bounds for those hours, not a standing share. Between waves (Sep-mid Oct, and since 17 Nov), MM2's playtime and favorites-per-CCU look like its 2025 norm, so the current count looks mostly real. My rough guess is 0-25% bots now, low confidence.
- The pattern (a slow ramp, playtime doubling, favorites flat, then a cliff in one night that wipes out exactly the extra) fits bot farms being detected and kicked in batches. It does not fit real players leaving, who would drift away over days. A tracker can catch this with three signals:
  - average playtime (`avg_playtime`, or CCU×1440/visits) above about 1.8x the game's own baseline;
  - favorites per CCU-day falling sharply;
  - a crash of more than 50% at the same hour, day over day.
- 30%+ bots is plausible for MM2 during waves and likely too high for today. The game keeps getting re-botted, especially around events with farmable currency.

### Gaps
- Roblox never named MM2 or gave a ban count. The 26 Oct and 3-4/12 Nov crashes have no official cause.
- RoMonitor Stats returned only its page title to WebFetch, so I could not cross-check it. archive.org was not tried; Rolimons' embedded data made it unnecessary.
- No Reddit threads were read (Reddit is not reachable here); YouTube descriptions were not read.

## Q2. Why are bots in these games? Which games have documented farming or trading-bot activity?

### Takeaway
The documented motives are item and currency farming to sell for real money (MM2 event weapons, PS99 huge pets and gems, Adopt Me pets) and AFK-reward farming (Bee Swarm macros, PS99). Hindenburg also argued that bot farms inflate Roblox metrics in Blox Fruits. Every source for motive is Tier 3-4 except Hindenburg (an analyst with its own tests but a short-seller's stake) and Roblox's general admission that bot accounts inflate activity.

### Cited Findings
- **Blox Fruits.** Hindenburg (2024-10-08) found the game "was dominated by traffic from Vietnam". It reported "~37% Of Blox Fruits' Web Traffic Is Dominated By Vietnam and The Philippines" (Semrush data) and Facebook groups selling tools that "run up to 40 Roblox tabs at once". It was "easily able to simultaneously deploy 20 bots in the game Blox Fruits". A former data scientist said Vietnam "inflated a lot of our numbers. Like crazy, insane, in terms of engagement, DAU[s]." — [Hindenburg Research](https://www.hindenburgresearch.com/roblox) (read to 100k of 153k characters)
- **Pet Simulator 99.** Hindenburg quotes a Reddit user who ran "10 accounts operating for three straight days on a game called 'Pet Simulator 99'" and a former employee farming "Pet Simulator on 10 accounts" with scripts on "different virtual machines". Similar pets sold on eBay "for more than $275". — [Hindenburg](https://www.hindenburgresearch.com/roblox)
- **Adopt Me!**
  - The game "has been repeatedly accused by Roblox players of using bots to boost its metrics", and a Change.org petition had 83,211 signatures. Hindenburg did not count bots in this game itself. — [Hindenburg](https://www.hindenburgresearch.com/roblox)
  - Pocket Tactics (updated 2024-10-09) says "Botting allows less-than-savory players to farm for resources, escape bans" and dominate pet trading. It gives no count. — [Pocket Tactics](https://www.pockettactics.com/adopt-me-bot-numbers). MastersInGaming's "over 50k bots" headline is a reprint of this article; its body never supports the 50k. — [MastersInGaming, 2024-10-10](https://mastersingaming.com/2024/10/10/adopt-me-is-breaking-roblox-with-over-50k-bots/)
- **Zombie engagement across Roblox.** Hindenburg monitored "~7,200 unique Roblox games across ~2.1 million unique game servers" (June 2024). It found 0.63% of tokens with 4.8h+ sessions accounting for "~26% of all daily hours engaged". It names Creatures of Sonaria, Sol's RNG and Southwest Florida Beta as the top zombie-hour games, not the games in this brief. — [Hindenburg](https://www.hindenburgresearch.com/roblox)
- **MM2.** Event-currency and item farming (see Q1) — [Elyxir](https://www.elyxir.gg/news/murder-mystery-2/murder-mystery-2-bot-concerns-player-spikes-and-falling-ember-prices); [MMOEXP](https://www.mmoexp.com/News/murder-mystery-2-what-happened-to-1-35-million-players-the-mm2-bot-crisis-explained.html) (both item sellers)
- **Bots moving to small games after the crackdown.** A developer reported: "It appears their joining loads of smaller games to avoid detection" and "we estimate about 60 bots joined". — [DevForum, 2026-08-30](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061.json) (Tier 4)
- **Bee Swarm.** Macroing with Natro Macro (open-source AutoHotkey) is widespread. Dot Esports reportedly says Onett allows macros for gathering and farming. Both Dot Esports and Gamer Journalist returned 403, so this is **unverified (search snippet only)**.

### Inferences
- Trading economies with cash-out markets (MM2 weapons, PS99 huges and gems, Adopt Me pets) create a steady reason to run many accounts. This fits MM2 and PS99 showing the largest bot signatures in the data.

### Gaps
- There is no primary documentation (developer post or ban log) of trading bots in Royale High, Brookhaven or Bee Swarm.

## Q3. What do players, developers and analysts claim per game (percentages, and how they back them)?

### Takeaway
Only MM2 and PS99 have specific bot-share claims, and all come from community or seller sources with no method shown. The best quantitative evidence is the Rolimons history itself.

### Cited Findings
- **MM2: "over half"** — KreekCraft, 2026-08-18 (X). Backed by a CCU chart screenshot only.
- **MM2: "Over 80% of MM2's CCU being bots"** — DevForum reply by Ziscore, 2026-08-19 (Tier 4). No method given.
- **MM2: "over 85%"** — MMOEXP, 2026-08-21. A table of 1.35M peak vs about 200k "estimated real", with no source; the site is an item seller.
- **MM2: "Over half"** is marked "Not confirmed" by kreativ58.de (2026-08-29).
- **PS99: "it is estimated that over 50% of players are bots or alternate accounts (ALTs)"** — [BIG GAMES Pets Leaks (unofficial) on X, 2026-04-27](https://x.com/KacperK28724974/status/2048771484449935839). No method given. The same post estimates cross-trading at "around 25t gems per day".
- **PS99:** "Pet Simulator 99's server page has mostly consisted of same-looking accounts" — [DevForum reply by NateO1078, 2026-08-20](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json). Backed by two screenshots of the server list, described as such in the post.
- **Blox Fruits:** "I opened “Blox Fruits” - it’s crawling with bots" and "blox fruits has had bots and still has bots" — [DevForum replies, 2026-09-04](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061.json) (Tier 4, anecdote)
- **Adopt Me (December 2026).** "approximately 2.07 million concurrent players on December 5, 2026" from "third-party player trackers, including RoTerminal, Livecounts, and Toybox". The article does not mention bots at all. — [Elyxir, 2026-12-10](https://www.elyxir.gg/news/adopt-me/adopt-mes-reported-207-million-player-peak-shows-the-power-of-its-christmas-event)

### Inferences
- The data patterns below (Q5) are more useful for calibration than any of these claims.

### Gaps
- Reddit (r/roblox, r/MurderMystery2, r/AdoptMe, r/RoyaleHigh, r/PetSimulatorX, r/bloxfruits) was not reachable through these tools. YouTube descriptions were not read. Discord is login-walled, and no quoted Discord messages were found.

## Q4. Did any developer or Roblox staff confirm or deny bots in these specific games?

### Takeaway
No. Roblox confirmed platform-wide bot removal (Aug 2026) and said "games with a high share of bot activity may see a bigger shift", but named no game. No statement from Nikilis, Uplift Games, BIG Games, Gamer Robot, Onett, Wolfpaq (Brookhaven) or Callmehbob (Royale High) about bots in their game was found.

### Cited Findings
- The Roblox post names no games, and no later Roblox staff reply in the 54-post thread names one — [DevForum JSON, all posts read](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json)
- Colbe (a community account, not Roblox) paraphrased the Roblox post as being about "games like Murder Mystery 2". That is his framing, not Roblox's — [Colbe on X, 2026-08-19](https://x.com/Colbemo/status/2090215400629838274)
- Searches for Nikilis turned up only an AI-use statement, not one about bots (search snippet, X page not read). Elyxir found no developer statement on the October collapse.

### Gaps
- BIG Games' and Uplift's Discord and X announcements may exist, but none were quoted on a public page I could read.

## Q5. Best-supported label per game now (2026-12-10)

### Takeaway
| Game (universe / root place) | Label now | Confidence | Main basis |
|---|---|---|---|
| Murder Mystery 2 (66654135 / 142823291) | **mixed: currently mostly real, repeatedly botted in waves** (botted during waves) | medium | Rolimons crash pattern ×5 matching Roblox's Tier 1 enforcement timing; playtime is back at the 10 min baseline |
| Adopt Me! (383310974 / 920587237) | **AFK-heavy, with suspected bot surges** (mixed) | low | Playtime rose from 17-18 min (H1 2025) to 40-55 min (2026), and 65-92 min on 1-6 Dec 2026. Favorites per CCU are the lowest of the set (about 7 per 1k mean CCU a day vs MM2 72). Aug 19→20 drop −58% at the same hour. The Dec 5 2.07M peak fell to about 430-480k by 8-10 Dec. No source confirms bots. |
| Pet Simulator 99 (3317771874 / 8737899170) | **AFK-heavy, botted in summer 2026** | medium | Flat daily curve (median min/max 0.8-0.87 in 2026), playtime 60-180 min, about 200 favorites a day at 130-180k CCU in Aug 2026. Aug 19→20 crash 179,187 → 48,970 (−73%). Community claim of 50%+ bots/alts. |
| Brookhaven RP (1686885941 / 4924922222) | **real** | low (one Tier 3 data source, no claims either way) | Normal daily swing (min/max about 0.45-0.55), steady 16-18 min playtime, no change at the Aug 18-24 enforcement, the highest favorites per CCU after MM2. No bot claims found. |
| Blox Fruits (994732206 / 2753915549) | **mixed** | low | Hindenburg 2024 (Vietnam bot farms, 20 bots deployed in test) plus 2026 DevForum anecdotes. Data: no Aug enforcement drop; Nov 2026 playtime rose 18→25 min. |
| Bee Swarm Simulator (601130232 / 1537690962) | **AFK-heavy** | low | Flattest daily curve of the set (min/max 0.85-0.93 every month of 2026) and 20-38 min playtime. Macroing is reportedly allowed by Onett (unverified). Dec 2025-Feb 2026 surge to 258k with favorites per CCU falling about 3x: unexplained. |
| Royale High (321778215 / 735030788) | **real** (small: about 5-10k CCU) | low (absence of evidence) | Normal daily swing (about 0.55), playtime 19-25 min, no enforcement drop, no bot claims found |

### Cited Findings
All numbers below are from the Rolimons history (our calculation): [Adopt Me](https://www.rolimons.com/game/920587237), [Brookhaven](https://www.rolimons.com/game/4924922222), [Blox Fruits](https://www.rolimons.com/game/2753915549), [PS99](https://www.rolimons.com/game/8737899170), [Bee Swarm](https://www.rolimons.com/game/1537690962), [Royale High](https://www.rolimons.com/game/735030788), [MM2](https://www.rolimons.com/game/142823291).

- **Dec 1-10 2026 ratios (10-minute and hourly data, full days).** Visits per day per mean CCU / favorites per day per 1k mean CCU:
  - MM2 141 / 72
  - Brookhaven 87 / 46
  - Royale High 84 / 42
  - Bee Swarm 77 / 30
  - Blox Fruits 65 / 21
  - Adopt Me 25 / 7
  - PS99 23 / 10

  Low values mean long sessions and few new fans per player, which points to AFK or bots.
- **Median daily min/max CCU ratio in 2026** (1.0 = flat, no day-night cycle; computed from 6-hourly samples before 10 Nov, so it is coarse):
  - MM2 0.42-0.75
  - Brookhaven 0.43-0.71
  - Royale High 0.52-0.66
  - Blox Fruits 0.51-0.76
  - Adopt Me 0.60-0.83
  - PS99 0.60-0.87
  - Bee Swarm 0.85-0.93
- **The Aug 18-24 2026 enforcement, by game** (same-hour or daily-mean change):
  - MM2: −78.5% (18th) and −64% (24th)
  - PS99: 2026-08-19 12:00 179,187 → 2026-08-20 12:00 48,970 (−73%). On 2026-08-14 the daily range was only 126,414-129,788.
  - Adopt Me: 386,547 → 163,335 (−58%, 19th→20th 12:00 UTC), with playtime falling 49.8 → 28.9 min.
  - Brookhaven, Blox Fruits, Bee Swarm, Royale High: no visible drop (daily means within ±10%).
- **Adopt Me, December 2026.** Daily max 816k (12-04), then 2,071,959 (12-05), 1,732,119 (12-06), 1,329,716 (12-07), 564k (12-08), 433-482k (12-09/10). Playtime was 63-92 min on 12-01 to 12-07 and 33-43 min after. Favorites +4-9k a day throughout. The page shows "All-Time 2,071,959 5 days ago". The previous record was "1,920,889 concurrent players during the Ocean Egg launch on April 16, 2021" — [Elyxir, 2026-12-10](https://www.elyxir.gg/news/adopt-me/adopt-mes-reported-207-million-player-peak-shows-the-power-of-its-christmas-event). Elyxir presents it as a real event record and does not mention bots.

### Inferences
- Adopt Me's December spike has MM2's bot signature (playtime 4x its 2025 norm, favorites flat, then a fall of about 75% within 3 days). It may also be real event AFK (Christmas advent timers). Treat its ~2.07M record as **suspect, unconfirmed**.
- PS99 and Bee Swarm are AFK-by-design games (long idle farming is part of play, and macros are reportedly allowed in Bee Swarm). Their flat curves don't prove bots, but the PS99 August crash shows bots were a large share of its CCU (about 70%) until 20 Aug 2026.

### Gaps
- No tier 1-2 source labels any of these games. Every label rests on Tier 3 data plus inference.
- Brookhaven's and Royale High's "real" labels rest on the absence of bot signals and claims (Medium at most per our rules).
- RoMonitor, RoTrends and Bloxbiz were not cross-checked (RoMonitor's page body came back empty).
