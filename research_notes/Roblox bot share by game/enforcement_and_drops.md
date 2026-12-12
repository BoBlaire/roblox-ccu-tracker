# Roblox bot/alt enforcement and the CCU drops it caused (2023 to 2026-12-10)

Researched 2026-12-10. Machine-readable rows: `evidence_enforcement_and_drops.json` (22 rows, all from pages read). Tiers follow the vault's Research Rules (1 Roblox, 2 press/analysts, 3 data/blogs, 4 community).

**Main data source:** Rolimons game pages embed each game's full player history (`<script id="game_history_json">`: timestamps, players, visits, favorites, up/down votes). Samples are every 6 hours (00/06/12/18 UTC) up to 2026-11-09 and every 10 minutes from 2026-11-10. 06:00 UTC is roughly the daily trough (US night), 18:00 UTC near the peak. I downloaded the raw pages for MM2, Adopt Me!, PS99, Blox Fruits, Grow a Garden, Steal a Brainrot and Royale High and computed every number below from them (Tier 3: a tracker's own measurements). This is also a free, readable history source for the tracker itself.

## 1. What bot/alt enforcement has Roblox announced or been reported doing (2023 to 2026-12)?

### Takeaway
Roblox's only announced platform-wide bot sweep is the one that began about 2026-08-17/18, announced 2026-08-19 and extended to follows on 2026-11-23. Earlier steps (Ban API alt detection 2024-06-25, the AI account-farming model 2025-01-08) were per-game tools or quiet tests with no visible CCU effect. Roblox has never given a bot share, and its Q3 2026 investor materials don't mention bots at all.

### Cited Findings
Timeline, newest first:
- **2026-11-23: follow cleanup.** The DevForum announcement was edited with an update: Roblox is removing follows from deleted and bot accounts over the coming months. Quotes: "Follower counts will drop for some creators." and "Real followers and engagement aren't affected." (Tier 1) — [Roblox, DevForum 4820656](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
- **2026-11-12, about 00:00-03:00 UTC: third MM2 drop, with no announcement found** (data in Q2). — [Rolimons MM2](https://www.rolimons.com/game/142823291)
- **2026-10-29: Q3 2026 shareholder letter.** It has no mention of bots, fraudulent accounts or bot removal. "In Q3, DAUs were 138 million, down 9% year-over-year, and Hours reached nearly 34 billion, down 15% year-over-year". The Q3 call transcript has no bot mentions either. — [Roblox Q3 2026 letter (SEC)](https://www.sec.gov/Archives/edgar/data/1315098/000162828026068235/ex991-q32026earningsshar.htm); [Motley Fool transcript](https://www.fool.com/earnings/call-transcripts/2026/10/30/roblox-rblx-q3-2026-earnings-call-transcript/)
- **2026-10-26, about 00:00-06:00 UTC: second MM2 drop (about 2.1M to 208k), with no Roblox statement found.** Creator KreekCraft, as printed by HappyGamer on 2026-10-27: "Last night Roblox took action against bots / MM2 lost 2 MILLION concurrent players." The article adds: "Roblox hasn't confirmed the number." (Tier 3 relaying a creator) — [HappyGamer](https://happygamer.com/mm2-loses-2-million-concurrent-players-roblox-bot-crackdown-170145/)
- **2026-08-30: bots move to small games.** A developer reports bots "joining loads of smaller games to avoid detection". "After banning about 20 of them they all left at the same time." "Looking at our CCU we estimate about 60 bots joined". (Tier 4) — [DevForum 4839061](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061)
- **2026-08-19 22:37 UTC: Roblox's announcement, "Actioning Against Bot Accounts On Roblox"** (posted by the "Roblox" account; it says enforcement started "earlier this week"). What it says:
  - "Your game's player count may fluctuate as these accounts are removed."
  - "Follows, pending friend requests, votes, and group joins from these accounts will be rolled back."
  - "Concurrent player counts may fluctuate over the next few weeks."
  - "During this time, detected bot accounts might be kicked from game sessions in real-time".
  - Creator Hub visit data "may shift". Its "If 20 of your 100 visits were bots…" is an illustration, not data.
  - Roblox does not publish its detection methods.
  - The thread has 51 posts and no staff reply with figures; one user says they were "falsely banned". (Tier 1) — [DevForum 4820656](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656) ([page 2 JSON](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json?page=2), [page 3 JSON](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json?page=3))
- **2026-08-18, from about 00:00 UTC: the enforcement shows up first as MM2's CCU collapse** (data in Q2). X posts dated 2026-08-18 01:05-01:59 UTC by Colbe, MM2Overview and KreekCraft describe the drop. KreekCraft followed at 20:25 UTC with "The MM2 bots are already back.. Literally over 500,000 bots rejoined MM2." I could only see these post texts as search-result titles: x.com and its oEmbed endpoint returned 402. The times are decoded from the post IDs.
- **Q2 2026 10-Q (quarter ended 2026-06-30), Special Note on operating metrics.** "…our ability to identify and detect attempts to replicate legitimate user activity, often referred to as botting." "These ongoing refinements to our methodologies and systems impact our user metrics, such as DAUs and hours engaged." "In many cases, fraudulent accounts are created by bots to inflate user activity…" (Tier 1) — [Roblox 10-Q (SEC)](https://www.sec.gov/Archives/edgar/data/0001315098/000162828026051082/rblx-20260630.htm)
- **2026-05-02: a pre-crackdown bot raid.** "This game went from 0 players for a long time to 20K+ CCU ALL IN ONE HOUR". The bots then moved to "Slayer Infinity" (30k+ CCU, on the Top Playing Now chart). (Tier 4) — [DevForum 4614391](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **2025-05-19: TD Cowen (Sell rating)** claimed "circumstantial but strong evidence that the Roblox (RBLX) discovery algorithm is being aggressively manipulated", tied to "illegitimate account creation in the Philippines and Indonesia" and naming Grow a Garden. It also said it was "implausible to us that management is unaware of the issue." (Tier 2, relayed by The Fly) — [TipRanks/The Fly](https://www.tipranks.com/news/the-fly/roblox-algorithm-aggressively-manipulated-by-fake-accounts-says-td-cowen)
  - On 2025-06-09 TD Cowen kept its Sell rating with "concerns over potential overestimation of engagement metrics". — [Investing.com](https://ng.investing.com/news/analyst-ratings/td-cowen-maintains-sell-rating-on-roblox-stock-target-at-40-93CH-1959136)
- **2025-01-08: "Preventing Account Farming and Exploits".** "Account farming, accelerated play, and modified clients are not aligned with our vision for Roblox." Roblox says it tested an AI model in late 2024 "to detect and block abnormal behavior, targeting the responsible accounts and their alts." It says nothing about effects on player counts and nothing about AFK play. (Tier 1) — [DevForum 3360580](https://devforum.roblox.com/t/preventing-account-farming-and-exploits/3360580)
- **2024-06-25: Ban API and alt-account detection.** "New real-time alternate account detection: When you ban a user, suspected alt accounts are also banned in real-time." It is on by default. "Right now, the system is fine-tuned to minimize false positives, but alt accounts may slip through." It is a tool per game, not a sweep of the platform. (Tier 1) — [DevForum 3039740](https://devforum.roblox.com/t/introducing-the-ban-api-and-alt-account-detection/3039740)
- **2023: Hyperion/Byfron anti-tamper.** No page I read ties it to CCU drops. My scan of Rolimons history for the 7 games found no drop lined up with it (see Q2).

### Inferences
- Measured from the CCU curve, the sweep began around 2026-08-18 00:00 UTC, about 45 hours before Roblox's post. Bots returned within about 16 hours, which fits the DevForum report of bots switching tactics.
- The 2026-10-26 and 2026-11-12 MM2 drops look like later rounds of the same enforcement, but no Roblox page says so. Treat them as "probably Roblox enforcement, possibly the developer's own action". KreekCraft suggested in August that the developers might be behind some kicks; I saw that only in a search summary and didn't read it.

### Gaps
- No Roblox statement found for 2026-10-26 or 2026-11-12.
- Not read:
  - X posts, which return 402 to automated reads.
  - Roblox's 2023 Hyperion rollout posts (low value: no CCU link found).
  - The full TD Cowen notes and their reported later revision (search snippet only).
  - Hindenburg's October 2024 report (it's in the sibling note `../Roblox CCU tracker and bot calibration/published_bot_estimates.md`).
- Account-creation rate limits and verification changes as anti-bot steps: no source found in this run.

## 2. Which games' CCU dropped after those events, by how much, and how fast did they recover?

### Takeaway
Murder Mystery 2 is the clear case: three separate bot-removal cliffs in 2026 of about 66-79%, 80-90% and 56-71% of CCU. After each one MM2 fell back to its real level, roughly 200-400k daily peaks in August and about 130-240k by December. Pet Simulator 99 lost about 45-73% the day after Roblox's announcement, cause not stated. Adopt Me!, Blox Fruits, Grow a Garden, Steal a Brainrot and Royale High show no drop that lines up with any enforcement date.

### Cited Findings
**Murder Mystery 2 (66654135 / 142823291)**, all from [Rolimons](https://www.rolimons.com/game/142823291) raw history unless noted:
- **Before the bots (July 2026):** daily peaks 327k-405k, troughs 185k-252k (2026-07-01 to 07-22).
- **Bot inflow from about 2026-07-23..25:** the trough jumps from ~221k to ~467k.
- **Bot-era high (2026-08-16):** a 1,343,685 sample. Same-hour troughs were 985,911 on 2026-08-17 at 06:00 and 211,574 on 2026-08-18 at 06:00 (−79%).
- **Bounce back:** 983,954 at 2026-08-18 18:00, and 904,509 on 2026-08-23 18:00.
- **Settled level:** 187,089 on 2026-08-24 at 06:00, and peaks of ~400k by Aug 25.
- **7-day average daily peak:** 1.155M (Aug 11-17) vs 391k (Aug 25-31), −66%. Troughs 877k vs 181k, −79%.
- **Visits/day:** 52.1M (Aug 17), 32.7M (Aug 19), 27.6M (Aug 25). Favorites/day only fell from ~16-18k to ~13-14k.
- **Second surge, 2026-10-19..25:** from a ~375k peak (Oct 18) to 2,181,667 (Oct 25 18:00 sample). The page's all-time peak is 2,240,579, dated "October 25, 2026".
- **Second drop:** 2,142,585 at Oct 26 00:00, then 208,239 at 06:00. Same-hour: 1,836,693 on Oct 25 06:00 vs 208,239, −89%.
- **The surge's signature:** visits/day of 77.3M on Oct 25 vs 15.5M on Oct 15, while favorites/day went 8.4k → 13.7k.
- **Third surge, 2026-10-27..11-11:** troughs of 430-445k (Oct 30-31) and a peak of 607,177 (Nov 10).
- **Third drop:** 471,168 at Nov 11 23:00, then 234,975 at Nov 12 02:00, then 138,696 at 08:00.
- **After the third drop:** 7-day average peak 384k (Nov 4-10) vs 168k (Nov 13-19). On 2026-12-04..10 daily peaks were 186k-240k and troughs 73k-121k. The page showed 163,649 players when read.
- **Press and blogs:**
  - kreativ58 (2026-08-29, a player's blog): "In Murder Mystery 2 the player count fell from around 1.35 million to a little over 200,000." It labels its peak "Statistics sites, not official", and says the official Roblox interface showed about 282,000 on 2026-08-29. — [kreativ58](https://kreativ58.de/en/news/roblox-bot-konten-mm2-spielerzahlen/)
  - HappyGamer (2026-10-27): KreekCraft's "2 MILLION" claim, flagged by the article itself as unconfirmed. — [HappyGamer](https://happygamer.com/mm2-loses-2-million-concurrent-players-roblox-bot-crackdown-170145/)
  - A January 2025 DevForum guess put MM2 at "MM2: 40 - 75% bots", with no method. (Tier 4) — [DevForum 3360580 #106](https://devforum.roblox.com/t/preventing-account-farming-and-exploits/3360580/106)

**The owner's "~450k → ~150k, then climbed back"**
- The 450k → 150k part matches the **2026-11-12** drop (~471-496k → 139-154k), but that one did **not** climb back: MM2 stayed at ≤240k peaks through 2026-12-10.
- The quick climb-back fits the **2026-08-18** drop instead: about 1M → 211k at the trough, then back to ~984k within about 12 hours, before the final fall on 2026-08-24.
- Rolimons data for both. — [Rolimons MM2](https://www.rolimons.com/game/142823291)

**Pet Simulator 99 (3317771874 / 8737899170)** — [Rolimons PS99](https://www.rolimons.com/game/8737899170)
- Almost flat all day on 2026-08-19 (173,407-179,397).
- Then 48,344 at 2026-08-20 06:00 (−73% overnight).
- Partial recovery to 83k-100k peaks by Aug 25-28. 7-day average peak 136k → 98k (−28%).
- Visits/day fell 1.8M → 0.74M. Favorites/day stayed ~200-300 throughout, tiny for ~170k CCU.
- No page found that gives a cause.
- A January 2025 DevForum guess, "Pet Sim 99: 99.5% bots", with no method. — [DevForum 3360580 #106](https://devforum.roblox.com/t/preventing-account-farming-and-exploits/3360580/106)

**Control games: 7-day average daily peak, Aug 11-17 vs Aug 25-31 2026** (all [Rolimons](https://www.rolimons.com/game/2753915549))
- **Blox Fruits:** 401k → 404k (+1%).
- **Adopt Me!:** 244k → 329k. There was a one-day dip on Aug 20, from 386,547 to 244,781, recovered the next day at 302,505.
- **Grow a Garden:** 38k → 35k (−9%).
- **Steal a Brainrot:** 257k → 225k (−13%), inside its long decline.
- **Royale High:** ~8k → ~8k.
- None of them shows a step on 2026-10-26 or 2026-11-12.
- Pages: [Adopt Me!](https://www.rolimons.com/game/920587237), [Grow a Garden](https://www.rolimons.com/game/126884695634066), [Steal a Brainrot](https://www.rolimons.com/game/109983668079237), [Royale High](https://www.rolimons.com/game/735030788).

**Scan of 2023-2025.** A rolling "next-7-day peak below 60% of the previous 7-day peak" scan of all 7 games from 2023-01-01 flagged only:
- event or hype endings: MM2 2025-10-19 after a one-sample 462k Halloween spike; Grow a Garden 2026-02/03/04; Steal a Brainrot 2025-12-26 (from 7.5M); PS99 2024-01-02 after launch;
- and the 2026 MM2 enforcement drops above.
No enforcement-shaped drop before August 2026. — Rolimons pages above

### Inferences
- **MM2 bot share at each bot peak** (drop ÷ level before the drop): about 66-79% in mid-August 2026, about 80-90% on 2026-10-25, about 56-71% on 2026-11-11. These are lower bounds: they count only the bots Roblox (or the developer) removed.
- **MM2 may have been bot-inflated before the surges too.** After 2026-11-16 the troughs (~49-62k) sit well below early-October troughs (~91-96k). Two possible readings:
  - early October still held ~40-50k bots;
  - real players declined.
  The switch to 10-minute sampling on Nov 10 also lowers measured minima. Unresolved.
- **PS99 looks like AFK/alt farming rather than join-bots.** The evidence is a flat day-long curve, a very low favorites-to-CCU ratio, and an overnight drop the day after the announcement. Timing points at Roblox's sweep, but no source confirms it, so treat the 45-73% as an upper-bound share of accounts that could be removed.
- **The other five games:** the bots Roblox detected in August-November 2026 were not in them in large numbers. That says nothing about AFK players or undetected bots.
- **Recovery pattern:** MM2's bots came back within hours after the first purge and twice more within weeks. Every drop then landed at about the same real floor. A tracker should therefore treat a game's post-purge floor, not its peak, as the human baseline.

### Gaps
- No Roblox Tier-1 game figures. MM2's developer (Nikilis) said nothing that I found.
- earnaldo.com's "median 769,512 before / 308,025 after (Aug 20-27)" and its claim that the Summer Event ended Aug 23 were seen only in a search snippet; the page failed to load (SSL error). The event-end date matters, because the 2026-08-24 fall may be partly real players leaving after the event.
- Royale High's universe id was not checked.
- Grow a Garden 2 is said to have dropped to 50-60k after the bot action, but only on MMOExp (Tier 5, a gold-selling site), which I didn't read.

## 3. Did platform-wide CCU drop after any crackdown, and by what share?

### Takeaway
No platform-wide CCU figure from before and after the August-November 2026 sweeps was found. Roblox publishes DAU, not CCU, and its Q3 2026 DAU fall (−9% YoY, but +12% QoQ per a search summary) was not attributed to bots. No public source gives a platform bot share from an enforcement drop.

### Cited Findings
- Roblox's Q3 2026 letter: DAU 138M, −9% YoY. No bot mention. — [SEC](https://www.sec.gov/Archives/edgar/data/1315098/000162828026068235/ex991-q32026earningsshar.htm)
- Roblox says bot detection refinements "impact our user metrics, such as DAUs and hours engaged" but gives no size. — [10-Q Q2 2026](https://www.sec.gov/Archives/edgar/data/0001315098/000162828026051082/rblx-20260630.htm)
- On the DevForum thread, a user quoted ~7.2M "total in the 'most popular' category" (2026-08-21). It is a single snapshot, not a before/after comparison. (Tier 4) — [DevForum 4820656 page 2](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json?page=2)

### Inferences
- From MM2 alone: the August purge removed about 0.8-1.0M concurrent accounts, and the October purge about 1.6-1.9M. Against a platform of roughly 20-30M concurrent (sibling notes), each MM2 cliff alone is roughly 3-8% of platform CCU. That's a rough lower bound on what one sweep removed, not a platform bot share. Our calculation; the platform size is not re-checked here.

### Gaps
- RoMonitor's platform page and its MM2 page returned only a title (the data loads by script). Rolimons game pages have no platform total.
- Rolimons' X post of 2026-08-19 about MM2's chart could not be read (402).
- One page (terabox "hub", Tier 5) claims platform peak CCU fell from 26M to about 23M. It wasn't read, and it attributes the fall to several causes including age checks.

## 4. What did players and developers say: "the bots got banned" versus other explanations?

### Takeaway
Creators, fans and blogs uniformly read the MM2 cliffs as bot removal; Roblox's own post supports that. The alternative explanations raised were:
- MM2's Summer Event ending (2026-08-23, unverified);
- the developer, not Roblox, kicking bots;
- in 2025, organic hype rather than bots for Grow a Garden.

### Cited Findings
- **"The bots got banned"** (X posts, read only as search-result titles; pointers, not evidence):
  - KreekCraft, 2026-08-18: "Over half the players in MM2 were bots.. Literally over 500,000 players."
  - MM2Overview: "lost around 500,000 CCUs within 2 hours."
  - Colbe (2026-08-19) on Roblox's statement: "soon, MM2's CCU and statistics should reflect real accounts instead of bots."
- **The blog view:** kreativ58 says Roblox "confirmed this on 19 August 2026 in its own developer forum" and that bots "are turned away at the door when they try to enter a game." — [kreativ58](https://kreativ58.de/en/news/roblox-bot-konten-mm2-spielerzahlen/)
- **HappyGamer's doubt:** it asks "Were those players even real?" and "Treat it as a report, not a final count". — [HappyGamer](https://happygamer.com/mm2-loses-2-million-concurrent-players-roblox-bot-crackdown-170145/)
- **Developers on the DevForum:**
  - bots moving to small games; — [DevForum 4839061](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061)
  - a false-positive ban: "I was detected as a bot and have been terminated for a couple days"; — [DevForum 4820656 page 3](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656.json?page=3)
  - in the 2026-05-02 raid thread, a user first said Roblox excludes botted games from the algorithms, then retracted it ("I guess I was wrong then about Roblox fixing this issue"). — [DevForum 4614391](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Grow a Garden in 2025:**
  - GameDiscoverCo (2025-05-27): "There seem to have been rumors of bots especially swelling Grow A Garden's numbers - but we don't see it." Its evidence is Offpath hours-played estimates; a reader asked "how does an "hours played" graph prove the lack of bots in the game?" — [GameDiscoverCo](https://newsletter.gamediscover.co/p/what-grow-a-gardens-89-million-ccu)
  - Against that, TD Cowen's manipulation claim (above).
  - KreekCraft's June 2025 "no proof" post is seen only in search summaries.

### Inferences
- The Grow a Garden-era bot accusations (2025) are untested by enforcement. By August 2026 the game was too small (~35k) for the sweep to say anything about 2025.

### Gaps
- Reddit and the MM2 community Discord were not read: Reddit is pointer-only, and Discord is login-walled with no public quotes found.

## 5. Third-party detection: published methods or results for estimating bots per game?

### Takeaway
No tracker or researcher found in this run publishes a per-game bot estimate from enforcement drops. Two signals measured here from Rolimons' public history separate the MM2 bot surges cleanly from real updates:
- visits per favorite;
- the size of the day-night swing.
They are candidate detectors for the tracker.

### Cited Findings
- **Visits per favorite:**
  - real-player days: ~1,850-2,100 (Oct 1: 15.7M/8.1k; Oct 15: 15.5M/8.4k; Nov 13: 13.1M/6.2k);
  - MM2's bot days: ~2,800-5,650 (Aug 16: 51.5M/18.5k; Oct 25: 77.3M/13.7k; Nov 10: 24.5M/5.8k).
  — [Rolimons MM2](https://www.rolimons.com/game/142823291) (our calculation)
- **Adopt Me!'s 2,071,959 sample on 2026-12-05** came with visits and favorites rising together (7.1k favorites/day vs ~4k before). That's the opposite of MM2's bot surges, where favorites lagged. — [Rolimons Adopt Me!](https://www.rolimons.com/game/920587237) (our calculation)
- **Flatness:** PS99 on 2026-08-19 held 173-179k all day, a max/min of ~1.03. MM2's real-player day-night ratio in July was ~1.9. — Rolimons (our calculation)
- **Signals from the 2026-05-02 raid thread:** detection there was by look-alike auto-generated usernames, and the step was 0 → 20k CCU in one hour. — [DevForum 4614391](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Earlier methods:** Hindenburg's server-sampling method (2024) and other estimates are in the sibling notes `../Roblox CCU tracker and bot calibration/published_bot_estimates.md` and `detection_signals.md`. Not repeated here.

### Inferences
- Rolimons' embedded history (players + visits + favorites) is enough to backfill the tracker. Visits per favorite combined with flatness would have flagged all three MM2 bot surges and PS99's AFK block, while leaving Adopt Me's December update alone.
- The thresholds are guesses from one game: a visits-per-favorite ratio above about 2.5× the game's own baseline, and a day-night max/min below about 1.2 for a large game.

### Gaps
- The "Rolimons game_history_json" format is undocumented, and its sampling changes over time (6-hourly to 10-minute on 2026-11-10). Check the format before relying on it.
- No independent researcher's per-game bot method was found in this run beyond the sibling notes.
