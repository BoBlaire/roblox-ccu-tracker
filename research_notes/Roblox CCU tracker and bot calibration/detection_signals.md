# Detection signals for bot-inflated player counts (Roblox first, then Steam and Twitch)

Researched 2026-12-10. Sources were checked against the vault's Research Rules: tiers, word-for-word quotes and a search for each claim being wrong. Roblox Creator Docs quotes come from the local copy at `E:\Reference\creator-docs` (commit 7cbffff, 2026-11-10) and are given with their create.roblox.com paths. DevForum threads were read as JSON. A post counts as staff only when it carries the "Roblox Staff" title or comes from the official `Roblox` account (staff: true, user_id 1311).

**Main finding.** No source publishes a validated threshold for any of the requested signals on Roblox aggregate data. The evidence is:
- Roblox staff saying what *they* do (ML on account-level signals, plus rollbacks), Tier 1.
- One staff-confirmed case of a vote-bot attack, Tier 1.
- Anecdotal DevForum raids (Tier 4).
- Steam and Twitch case histories and vendor heuristics (Tier 2–3).
- One old academic diurnal baseline (Tier 1, different platform).

All thresholds have to come from the tracker's own data (method suggestions are under "Inferences").

## Which signals have documented cases, and what evidence shows they work or fail?

### Takeaway
The best-documented patterns are these:
- **A sudden spike in a dormant or small game, often followed by a synchronized cliff.** It appears in Roblox anecdotes and in Steam press cases.
- **Engagement that doesn't match traffic.** Votes jumped while visits and CCU stayed flat, and Roblox staff confirmed it was a bot attack.
- **Unnaturally steady audiences.** Twitch analytics vendors name this, without published thresholds.

I found no documented case at all for these signals:
- server-level patterns (full servers, uniform fps or ping, identical per-server counts)
- step jumps in multiples of server size
- favorites-to-CCU ratios

### Cited Findings

**Spike in a dormant or small game (Roblox, Tier 4 anecdotes only)**
- A tower obby with no players for months went from about 0 to 20,000+ CCU within an hour. The poster says the bots had auto-generated names and moved on to a second game (Slayer Infinity, 30,000+ CCU). The raid put the game in "Top Playing Now", and real players followed. No staff reply. Quote: "went from 0 players for a long time to 20K+ CCU ALL IN ONE HOUR" (2026-05-02) — [DevForum 4614391](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Synchronized exit (a spike-then-cliff variant).** Quote: "After banning about 20 of them they all left at the same time. Looking at our CCU we estimate about 60 bots joined". The same poster says bots are "joining loads of smaller games to avoid detection" and, in a later reply, that they stay briefly to look like real players (2026-08-30 and 2026-09-04). No staff reply. — [DevForum 4839061](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061)
- **A one-minute CCU spike with a like burst (2019).** The poster's CCU went from about 2,300 to about 3,700 within a minute, then back to about 2,500. Likes rose from about 9,400 (the poster's estimate) to 10,000 in about two minutes. Quotes: "I was averaging about let’s say 2,300 Concurrent Players around this time" and "Strange how it was mostly entirely Computer Players." No staff reply. — [DevForum 315954](https://devforum.roblox.com/t/suspicious-jump-in-statistics/315954)

**Spike in a small game (Steam, Tier 2 press)**
- **UBERMOSH:OMEGA.** About 37 peak CCU the previous September, then 174,886 on SteamDB on October 12, back to the thousands the next day. It coincided with Steam Trading Cards being added; AUTOMATON raised card-farming bots as the cause.
- **Artifact Classic (July 2026).** It usually has dozens to a few hundred CCU and surged to 10,000 "without any notable update or promotion".
- **Older cases.** Capcom Arcade Stadium went from 18 to 480,000+ CCU in about 10 hours (Ars Technica named card bots). Geneshift reached about 210,000 CCU during a giveaway; the developer said over 200,000 bots were idling.
- The article's own conclusion: relying only on CCU is "clearly incomplete".
- Source: Inven Global, 2026-10-14 — [Inven Global](https://www.invenglobal.com/articles/27160/are-steam-concurrent-player-counts-true-proof-of-success)

**Removal cliffs: ground truth that a drop can be enforcement, not decline**
- **Lost Ark (January 2023).** Global Steam CCU fell, and Amazon Games said this was the result of a massive bot-account ban wave. — [Inven Global](https://www.invenglobal.com/articles/27160/are-steam-concurrent-player-counts-true-proof-of-success). The exact before/after numbers (834k to about 250k) appear only in search snippets I didn't read; see Gaps.
- **Roblox (2026-08-19).** Roblox itself warned: "Concurrent player counts may fluctuate over the next few weeks." and "During this time, detected bot accounts might be kicked from game sessions in real-time". — [Roblox DevForum announcement 4820656](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)

**Engagement that doesn't match traffic (Roblox, staff-confirmed)**
- A developer saw −506 downvotes against 7 upvotes on one day (June 20, 2026) against a near-zero baseline. Quote: "Visits/CCU on June 20 were normal, so there’s no traffic that could explain 500+ ratings in one day".
- A Roblox Staff member replied on 2026-11-05: "I confirmed your experience was affected by a bot attack." and "I’ve removed 300 affected downvotes so far and am continuing to remove additional votes."
- Source: [DevForum 4730883](https://devforum.roblox.com/t/experience-received-506-botted-downvotes-in-one-day-june-20-2026-fraudulent-votes-not-scrubbed-and-still-counted-in-ratings/4730883)
- This is the only Roblox case I found where staff confirmed a bot attack that was spotted from aggregate stats. It is a vote attack, not CCU inflation.

**Unnaturally steady audience, or flatness (Twitch, Tier 3 vendor)**
- Streams Charts says "unnaturally steady viewership can also be a clear indicator of fraudulent activity." It also says "Sudden or unnatural spikes in viewership are suspicious." It treats spikes that can be explained by a raid as legitimate ("cannot be explained by something like a Twitch Raid").
- Thresholds: none published.
- Sample: channels with 50+ average viewers, Q2 2025. About 41,000 Twitch channels were suspicious at least once, and bots made about 0.6% of watch time. The full method is in a whitepaper that returned 403.
- Source: 2025-10-23 — [Streams Charts FAQ](https://streamscharts.com/news/viewbotting-whitepaper-faq)

**Indirect evidence that bots flatten curves (Twitch, Tier 3)**
- After Twitch's August 2025 detection change, sitewide viewership fell by an amount that "fluctuated with time of day" but "remained between 5% and 22%". The figures come from analyst Zach Bussey on X, method not stated. Twitch disputed third-party reports as "misinformation" and said "We haven't rolled back any of our viewbot tools or removal efforts." — [Tubefilter, 2025-08-27](https://www.tubefilter.com/2025/08/27/twitch-viewbot-crackdown-zach-bussey/)

**Ratio of engaged or authenticated audience to total (Twitch, Tier 3)**
- Esports Charts on the authorized-to-all viewer ratio: "the lower the percentage, the higher the likelihood that the broadcast is filled with bots". A low ratio, under 30%, also occurs for legitimate front-page-promoted creators.
- The caveat for ratios above 100%: "An inflated ratio can also be seen among streamers who host giveaways a lot or are included in Twitch Drops campaign(s)."
- Source: 2023-10-07 — [Esports Charts](https://streamscharts.com/news/how-spot-cheating-streamer)

**Academic work on livestream viewbots**
- FLOCK (Shah, arXiv 1610.01096, 2016-10-04) is "a principled and unsupervised method which efficiently and effectively identifies botted broadcasts". It reports over 98% precision on botted broadcasts across 16M+ views and 92k broadcasts. — [arXiv](https://arxiv.org/abs/1610.01096)
- The abstract doesn't say whether it uses per-view records or aggregates. I read only the abstract, so I can't say whether it applies to aggregate-only data.

**Session length / "zombie hours" (Roblox, Tier 2, short seller with its own data)**
- Data collection: a consultant "monitored ~7,200 unique Roblox games across ~2.1 million unique game servers" (June 14–24, 2024; 297.7M rows, players tracked by token ID).
- Finding: "obvious bot accounts remained in-game for more than 24 hours straight". The top zombie-hour games were Creatures of Sonaria, Sol's RNG and Southwest Florida Beta.
- Concentration: "This small portion of total unique token IDs collected each day accounted for a massive ~26% of all daily hours engaged". That portion was about 0.63% of tokens, with sessions of 4.8 hours or more.
- On bot deployment: "We tested this out ourselves and were easily able to simultaneously deploy 20 bots in the game Blox Fruits."
- Source: Hindenburg Research, 2024-10-08 — [Hindenburg Research](https://www.hindenburgresearch.com/roblox)
- Counter-evidence: Roblox said "We totally reject the claims made in the report". I saw this only in search results, not on Roblox's own page. Coverage says Roblox admitted fighting bots. Hindenburg held a short position.
- The token-per-server method no longer works, because player tokens and avatars are no longer exposed on server pages.

**Chart-shape accusations that failed or were unproven (Steam)**
- Delta Force was accused of botting because its Steam curve held up while others declined. The evidence was mostly a reader comment.
- The game director answered: "Those numbers are real".
- The article's author said the curve has a normal daily surge and drop, and that rising numbers are "also not unusual".
- Source: 2025-08-18 — [MP1st](https://mp1st.com/news/delta-force-botted-player-counts-on-steam-allegations-addressed-by-team-jade)

**Server-level signals (full servers, fps, ping, identical counts)**
- None found. The only pointer is a 2019 DevForum post on how place botting works. It quotes a botting service, "Robot does not wrap the Roblox client, it just mimics its network implementation.", and says bots don't spawn characters (Tier 4, 2019, possibly outdated). — [DevForum 343101](https://devforum.roblox.com/t/place-botting-explanation-ways-to-combat-it/343101/1)
- A search on Roblox bot-farm servers turned up only community reports (for example, The Forge mining bots filling whole servers). None mentioned ping or region.

### Inferences
- **Spikes and cliffs.** The strongest signal is a spike with no trigger in a small or dormant game, plus a cliff: a large rise within one or two snapshots, then a synchronized fall. Several independent cases support it (Roblox anecdotes, Steam press). None gives a threshold.
- **Bots now spread out.** Bots reportedly spread thinly over many small games (DevForum 4839061), which defeats per-game spike detection at low levels. Cross-game correlation may catch it instead: many small games rising and falling in the same 15-minute window. That is my suggestion; no source tests it.
- **Votes versus traffic.** "Votes or favorites delta with no visits or CCU delta" is the only aggregate signal with a staff-confirmed Roblox case. The tracker can compute it directly from 15-minute up/down vote deltas against visit deltas.
- **Flatness.** No source gives a threshold. If bots are a constant block, the bot share is highest at the human trough. That fits the Twitch drop varying by time of day (5–22%), but it's an inference from one analyst's numbers.
- **Server-level signals.** These are untested anywhere I could find. Treat them as exploratory, not evidence.

### Gaps
- No published Roblox, Steam or Twitch validation, with precision and recall, of any aggregate-only signal.
- The Streams Charts whitepaper (method and thresholds) returned 403 and wasn't read.
- Lost Ark's before/after numbers (834k to about 250k) come from search snippets only; the GamesRadar and Wccftech pages weren't read.
- PC Gamer's Task Bar Hero article came back headline-only. A search snippet cited about 487,000 CCU against 4,072 reviews, used as a review-to-CCU red flag, but I couldn't read it on the page.
- I found no documented case for step jumps in multiples of server size, for fps or ping uniformity, or for many servers with identical counts.

## What are typical numeric values for real games (diurnal ratio, visits per CCU-hour, like ratio)?

### Takeaway
Very few numbers have been published.
- A single-region game showed an almost 5-fold trough-to-peak swing (WoW, 2007, Tier 1 academic).
- Roblox platform-wide CCU swings about 2.2× across the week (RoWatcher, Tier 3).
- No per-game Roblox diurnal, visits-per-CCU-hour or like-ratio baselines are published. Roblox's own genre benchmarks are private, inside Creator Analytics.

### Cited Findings
- **WoW realm (2007).** "we see an almost 5-fold increase in the number of players from the lowest point (at 4AM MST) to the highest point". This was one US realm measured April 13 to May 20, 2007. The same paper: "over 90% of the sessions were less than 200 minutes (or 3 hours)", and half of all sessions were 10 minutes or less. — [Pittman & GauthierDickey, NetGames 2007](https://www.cs.du.edu/~chrisg/publications/pittman-netgames07.pdf) (read locally with pdftotext)
- **Roblox platform-wide (RoWatcher).** Summed CCU across RoWatcher's tracked games, sampled about every 5 minutes over 89 days.
  - Peak about 16M (Saturday about 7pm UTC); low about 7.3M (Tuesday about 8am UTC), so the peak is "more than double" the low.
  - Weekday averages are "closer to 8.7 to 9.8 million"; weekend averages are 12.2–12.5M.
  - No within-day ratio is given, and the page is undated.
  - Source: [RoWatcher](https://rowatcher.com/news/when-is-roblox-busiest-we-mapped-every-hour-of-the-week)
- **Roblox session length (Hindenburg's sample).** Accounts averaged about 22.3 minutes per session. Roblox reports about 2.4 hours per DAU. — [Hindenburg Research](https://www.hindenburgresearch.com/roblox) (Tier 2; contested)
- **Roblox counts bot joins as visits.** "If 20 of your 100 visits were bots, you might see visits drop to ~90 first, then to ~80 as we remove more." So bots do create visits, and Creator Hub visit numbers are corrected afterwards. — [Roblox, 2026-08-19](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
- **Bot-free counts in one ads rule.** For immersive-ads eligibility (2,000 unique visitors a month), "Bots are not included in visitor counts." That applies to that eligibility count, not necessarily the public visits counter. — [Creator Docs: immersive ads](https://create.roblox.com/docs/production/monetization/immersive-ads)
- **Roblox's own benchmarks are private.** Creator Analytics shows benchmarks for "games with similar players", by genre, or for all experiences, drawn from games with at least 100 DAU. They aren't public. — [Creator Docs: analytics dashboard](https://create.roblox.com/docs/production/analytics/analytics-dashboard)
- **Like ratio.** Only Tier 4 anecdotes, such as a ratio falling from 70–80% to 37% after a visit spike, or from 85% to 60% within an hour. These are search-result pointers from DevForum threads; I didn't read the pages. — [DevForum search pointer](https://devforum.roblox.com/t/how-do-you-know-if-your-game-is-dislike-botted/1579301)

### Inferences
- **Visits per CCU-hour (my calculation, not a published value).** For real traffic it's roughly 60 ÷ mean session length in minutes, if each session is one visit. At Hindenburg's 22 minutes that's about 2.7 visits per CCU-hour; at a 3-hour session it's about 0.33. A long-lived bot or AFK session makes one visit and then many CCU-hours. So a low ratio flags long sessions (bot *or* AFK human), not bots as such. Short-hopping bots that join many games briefly (DevForum 4839061) would push the ratio *up*, not down.
- **Diurnal amplitude depends on audience geography.** A single-region game swings about 5× (WoW). A global aggregate swings much less (about 2.2× weekly on Roblox). Games with a global or Southeast Asian audience will look flatter without any bots. Hindenburg's web-traffic data for Blox Fruits showed about 24% Vietnam, 13% Philippines and 8% US.
- **Deriving thresholds from our own data:**
  - For every game, compute the amplitude over a rolling 7-day window, (p95 − p5) ÷ median of the 15-minute CCU, and Δvisits ÷ (mean CCU × hours).
  - Bucket by CCU size and genre. Flag only the extreme tail, for example below the 1st–5th percentile of the size bucket.
  - Re-check the flags against known events: the 2026-08-19 enforcement drops, and games the press or staff confirmed as botted.
  - Calibrate on games whose curve changed sharply right after 2026-08-19 (a natural experiment: Roblox removed bots then).

### Gaps
- No source defines exactly when Roblox's public visits counter increments: per join, per user per day, or bot-filtered. I found no definition in the Creator Docs.
- No published per-game Roblox diurnal amplitudes, favorites-per-visit or votes-per-visit baselines.
- RoWatcher's game list and date range aren't stated.

## What are the known failure modes and how did others reduce false positives?

### Takeaway
The main false positives are:
- AFK humans and macro farmers in AFK or idle games, which Roblox's incentives encourage, according to a contested Tier 2 report.
- Globally spread audiences, which flatten curves.
- Legitimate spikes: updates, events, raids, front-page or chart placement, giveaways or drops, and a bot raid that then draws real players.
- Enforcement drops that look like a game dying.

Others reduced false positives with these methods:
- size floors (Streams Charts' 50-viewer floor)
- explaining spikes by known triggers (raids)
- comparing against the same game's own history (Twitch's caps use a creator's non-botted history)
- needing several signals at once
- controlling for day-of-week effects (Gamesight)

### Cited Findings
- **The idle timeout makes long human sessions deliberate.** "Roblox automatically disconnects players that have been idle for at least 20 minutes". Multi-hour sessions therefore need a game-side AFK feature or input-simulating tools, which humans use too. — [Creator Docs: Player.Idled](https://create.roblox.com/docs/reference/engine/classes/Player#Idled)
- **AFK games by design (allegation).** "Roblox seems to be incentivizing developers to create AFK games, which artificially increases engagement in the games." Separately, a YouTuber described macro-playing Southwest Florida with Tiny Task to earn pay per minute. — [Hindenburg Research](https://www.hindenburgresearch.com/roblox) (Tier 2, contested)
- **Roblox discounts long play in its own ranking.** On RFY ranking: "There is a maximum of 60 minutes per user, per game, per day." A "qualified play" "filters out accidental clicks or quick bounces." — [Creator Docs: Discovery](https://create.roblox.com/docs/discovery)
- **Front-page promotion lowers ratios legitimately.** Low authorized-viewer ratios also occur for legitimate front-page-promoted creators. Giveaways and Drops inflate the ratio. Shared IPs make authorized counts exceed counted viewers. — [Esports Charts, 2023-10-07](https://streamscharts.com/news/how-spot-cheating-streamer)
- **Raids explain spikes.** Streams Charts excludes spikes that a raid explains, and set a floor of 50 average viewers to "reduce statistical noise from smaller channels". — [Streams Charts FAQ](https://streamscharts.com/news/viewbotting-whitepaper-faq)
- **Day-of-week controls.** Gamesight measured the Twitch crackdown's effect and "Controlled for seasonality and day-of-week effects". They found sharper declines in games with fewer creators, the steepest drops on weekends, and "Certain communities appear to be more subject to bot traffic." — [Gamesight, 2025-08-29](https://blog.gamesight.io/is-everyone-viewbotting/) (Tier 3)
- **Penalties against a channel's own history.** Twitch's May 2026 penalty caps concurrent viewers using "historical data regarding that creator's non-viewbotted traffic". This is from search-result coverage of Clancy's announcement; I didn't read the page. — [Tubefilter, 2026-05-08](https://www.tubefilter.com/2026/05/08/twitch-new-viewbot-policy-dan-clancy-announcement/)
- **Ban waves catch real players.** Lost Ark's bot bans also hit inactive real players, and Smilegate worked on reversing the "false bans". Seen in search results only. — [GamesRadar](https://gamesradar.com/lost-ark-is-actively-working-on-reversing-false-bans-that-mistakenly-banished-lapsed-players)
- **Bots draw real players.** After the 20k bot raid, hundreds of real players joined because of the inflated count (Tier 4). — [DevForum 4614391](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Chart shape alone failed as evidence.** Delta Force: "Those numbers are real". — [MP1st](https://mp1st.com/news/delta-force-botted-player-counts-on-steam-allegations-addressed-by-team-jade)
- **CCU alone can't separate idlers.** Public data has "no data distinguishing between accounts actively playing the game" from idling card farmers. — [Inven Global](https://www.invenglobal.com/articles/27160/are-steam-concurrent-player-counts-true-proof-of-success)

### Inferences
- **Labels.** A flat curve or a low visits-per-CCU-hour ratio should read "long-session / AFK-like", not "botted". AFK humans and bots look the same in aggregate data.
- **Compare with the game's own history and its genre** (AFK, idle, RNG or farming games against each other), not only with similar-size games.
- **Combine signals.** Ask for two or more independent signals, for example a spike with no trigger plus a votes or favorites gap plus a cliff.
- **Handle enforcement dates.** Annotate the 2026-08-19 onward enforcement period and any later Roblox waves, so cliffs then aren't read as organic decline.

### Gaps
- No source measures how often AFK-heavy legitimate Roblox games trip flatness or low-visit-rate rules.
- Roblox's rebuttal of Hindenburg was seen only through press snippets.

## What do Roblox staff say about how Roblox itself detects and filters bots?

### Takeaway
Roblox detects bots with account-level signals the tracker can't see ("integrity signals and machine learning"). It kicks detected bots from sessions and rolls back their follows, friend requests, votes and group joins. It corrects visits in Creator Hub analytics afterwards and excludes known bot engagement from Recommended For You (RFY). It says Discovery ranking was not changed as part of the August 2026 enforcement. Favorites are not on the rollback list.

### Cited Findings
- **Announcement by the official `Roblox` account (2026-08-19, updated 2026-11-23).** — [DevForum 4820656](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
  - On detection: "we work continuously to detect them using sophisticated integrity signals and machine learning".
  - On rollbacks: "Follows, pending friend requests, votes, and group joins from these accounts will be rolled back."
  - On ranking: Roblox will "exclude all known bot engagement from Recommended For You (RFY)" and is "not making any changes to Discovery ranking as part of this enforcement."
  - The 2026-11-23 update says follow removals continue "over the coming months".
- **Charts and sorts (staff post, 2024-05-02).** "We apply safety filters, Daily Active User (DAU) thresholds and other signals to select qualified experiences". The post doesn't say how "Top Playing Now" is ranked. — [DevForum 2954676](https://devforum.roblox.com/t/testing-an-enhanced-discover-page-top-charts-and-new-sorts/2954676)
- **Creator Rewards.** "We actively monitor for and discount inauthentic user activity." It prohibits "Using bots, automated tools, browser extensions, plugins, or manipulating teleports to artificially generate visits, referrals, or engagement time". — [Creator Docs: Creator Rewards](https://create.roblox.com/docs/creator-rewards)
- **Ads.** "Roblox uses advanced detection methods for bots and other fraudulent activities". Campaigns are analyzed 14 days after they end. — [Creator Docs: reporting and billing](https://create.roblox.com/docs/production/promotion/reporting-and-billing)
- **A staff fix of a specific case.** A Roblox Staff member removed 300+ botted downvotes after confirming a bot attack (2026-11-05). — [DevForum 4730883](https://devforum.roblox.com/t/experience-received-506-botted-downvotes-in-one-day-june-20-2026-fraudulent-votes-not-scrubbed-and-still-counted-in-ratings/4730883)

### Inferences
- **Charts may not filter bots.** "Top Playing Now" is public CCU-driven and was reached by a bot raid in May 2026 (Tier 4). Staff haven't said the chart filters bots, so the tracker should not assume CCU on public charts is bot-filtered.
- **Retroactive corrections.** Because Roblox corrects visits and votes afterwards, the tracker should store raw snapshots and expect public visits, votes and follows to *decrease* at times. A decrease in a cumulative counter is itself a marker of enforcement against that game.
- **Favorites may keep bot inflation.** They aren't on the rollback list, so favorite ratios may still carry bot inflation. That's from an absence in the post: Medium at most.

### Gaps
- No staff statement on how "Top Playing Now" or "Hot Right Now" treat bots or AFK sessions.
- No statement on whether the public `playing` count or the visits counter on games.roblox.com is bot-filtered in real time.
- The 4820656 thread has 51+ posts; only the first 20 were in the JSON page I read, so later staff replies may exist.
