# Labelled Roblox games for bot-suspicion calibration (as of 2026-12-10)

Machine-readable copy: `evidence_games.json` (22 rows, one per game and source). Tiers follow the vault's Research Rules (1 = primary, 2 = careful secondary, 3 = unchecked, 4 = pointer only). IDs were checked on 2026-12-10 against `apis.roblox.com/universes/v1/places/<placeId>/universe` and `games.roblox.com/v1/games` (User-Agent `ccu-tracker-research/0.1`, 3 s apart, no 429s).

**Main finding up front:** no source anywhere gives a bot percentage for any named game. Every `bot_pct` field is null. The evidence is labels (accused, AFK by design, a raid reported), not measured shares. The strongest platform-level fact comes from Roblox itself, in its 10-K: bots are created "to inflate user activity for a particular developer's content". Since August 2026 Roblox has excluded known bot engagement from Recommended For You, and it warned that concurrent counts "may fluctuate" as it purges bots.

### ID table (checked 2026-12-10)

| Game | Universe ID | Root place ID | Label(s) | Playing / visits at check |
|---|---|---|---|---|
| Grow a Garden | 7436755782 | 126884695634066 | accused, then retracted; real_game (medium) | 15,369 / 36.05B |
| Steal a Brainrot | 7709344486 | 109983668079237 | real_game (medium) | 83,501 / 74.75B |
| 99 Nights in the Forest | 7326934954 | 79546208627805 | real_game (low) | 131,419 / 30.90B |
| Dead Rails | 7018190066 | 116495829188952 | real_game (low) | 27,287 / 6.70B |
| Dress to Impress | 5203828273 | 15101393044 | real_game (low) | 48,446 / 11.47B |
| Blox Fruits | 994732206 | 2753915549 | botted (short-seller, low) | 226,459 / 65.97B |
| Adopt Me! | 383310974 | 920587237 | botted (petition via short seller, low) | 403,614 / 45.74B |
| Creatures of Sonaria | 1831550657 | 5233782396 | afk_heavy (low) | 20,794 / 2.34B |
| Sol's RNG | 5361032378 | 15532962292 | afk_heavy (low) | 45,178 / 2.36B |
| Southwest Florida | 1769712451 | 5104202731 | afk_heavy (low; ID matched by name) | 5,227 (search API) |
| Race Clicker | 3476371299 | 9285238704 | afk_heavy (low) | 701 / 0.98B |
| Pet Simulator 99 | 3317771874 | 8737899170 | afk_heavy via alts (low) | 107,817 / 2.78B |
| AFK For UGC | 10096246276 | 75569392260914 | afk_heavy by design (high) | 23 / 7.5M |
| AFK and Hangout for UGC | 3523399285 | 9441564428 | afk_heavy by design (high) | 0 / 38K |
| Bomb Troll Tower | 8025655576 | 100968577029137 | botted raid (Tier 4, low) | 0 / 2.5M |
| Slayer Infinity | 7708609368 | 106400761287342 | botted raid (Tier 4, low) | 0 / 3.4M |
| Developer Hub | 3394199146 | 9008985963 | botted, disputed (Tier 4, low) | 16 / 6.4M |
| The Forge | 7671049560 | 76558904092080 | farming bots (Tier 3, low) | 13,425 / 1.08B |

The "playing" figures are one API snapshot from 2026-12-10, a winter weekday. They are not peaks.

## Which games have public evidence of heavy botting or CCU inflation?

### Takeaway
None of the named big 2025 hits has an upheld botting finding. Grow a Garden's accusation, from analyst TD Cowen, was revised as "unwarranted" within a day, and Roblox told Game File the stats were "legit". No press-level accusations were found against Steal a Brainrot, 99 Nights in the Forest or Dead Rails. Concrete botting evidence exists only for small games hit by raids (Tier 4 DevForum reports) and for older top games named in a 2024 short-seller report (one-sided).

### Cited Findings
- **Grow a Garden: the accusation.** On 2025-05-20, TipRanks/TheFly reported a TD Cowen note claiming "circumstantial but strong evidence that the Roblox (RBLX) discovery algorithm is being aggressively manipulated". It said the game rose through "significant unusual user activity in 'Philonesia'" and "illegitimate account creation in the Philippines and Indonesia". Tier 2, a report of an analyst note. — [Yahoo Finance / TipRanks, 2025-05-20](https://finance.yahoo.com/news/roblox-algorithm-aggressively-manipulated-fake-134602163.html)
- **Grow a Garden: the rebuttal.** On 2025-05-21 Investing.com reported that the note's "stance they have since revised": "the initial conclusion about algorithm manipulation was deemed unwarranted", while "the engagement data remains relevant". — [Investing.com, 2025-05-21](https://ng.investing.com/news/analyst-ratings/td-cowen-maintains-sell-rating-on-roblox-stock-40-target-93CH-1931406)
- **Grow a Garden: Roblox's position.** Game File's subtitle reads: "Its stats are so stunning that some observers called foul, but Roblox says they're legit." The article body with the spokesperson's words was not readable. — [Game File, Nicole Carpenter, 2025-05-21](https://www.gamefile.news/p/grow-a-garden-roblox-interview)
- **Blox Fruits (Hindenburg).** "We tested this out ourselves and were easily able to simultaneously deploy 20 bots in the game Blox Fruits." Also: "Roblox’s 2nd most visited game, Blox Fruits, was dominated by traffic from Vietnam, where we found numerous Facebook groups". The Semrush web-visitor shares were ~24% Vietnam and ~8% US; those are website visitors, not players. A short seller, Tier 3, one-sided. — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Adopt Me! (Hindenburg relaying a Change.org petition with 83,211 signatures).** The petition alleged "that the proliferation of bots on the game occasionally “breaks” the Roblox platform". These are likely trading/scam bots, so this is weak evidence of CCU inflation. — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Roblox's response to Hindenburg (Tier 1).** "The financial claims made by Hindenburg are misleading. The authors are short sellers and have an agenda". The statement then quotes its 10-K: "In many cases, fraudulent accounts are created by bots to inflate user activity for a particular developer's content on our platform, thus making the developer's experience ... or other content appear more popular than it really is." The PDF shows no date; it refers to the coming 2024-10-31 earnings call, and I read it locally with pdftotext. — [Roblox statement PDF (hosted by WTOL)](https://interactive.wtol.com/pdfs/hindenburg-statement-final.pdf)
- **Bomb Troll Tower to Slayer Infinity bot raid (Tier 4).** "This game went from 0 players for a long time to 20K+ CCU ALL IN ONE HOUR". Then: "UPDATE: ALL Of the bots have moved to this game to get it to over 30,000 CCU". The poster says the usernames "seem auto generated" and that the game reached the Charts page. One reply says "the game will be removed from the algorithm for stuff like this". That is a user's opinion, not staff. — [DevForum 4614391, 2026-05-02](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Bots spreading across small games after detection (Tier 4).** First post: "Looking at our CCU we estimate about 60 bots joined". This is the poster's own unnamed game. A later post names Developer Hub, "this is happening right now to Developer Hub", and the rebuttal came the same day: "I checked the game and it looks there are no bots". — [DevForum 4839061, 2026-08-30 / 2026-09-04](https://devforum.roblox.com/t/roblox-bots-using-smaller-games-to-bypass-newly-rolled-out-bot-detection/4839061)
- **The Forge (farming bots, Tier 3).** "Fresh accounts—level 10 to 15—are showing up with default avatars, mining nonstop". The article names no sources. — [Roonby, 2025-12-11](https://roonby.com/2025/12/11/the-forge-is-facing-a-serious-botting-problem/)

### Inferences
- Shape signatures for the model, from the Tier 4 raid reports: a jump from about 0 to 20K CCU within an hour, then the whole crowd moving to a second game. Those patterns would be caught by step-change and cross-game-transfer detectors. Tune the detector on that shape; don't weight the labels heavily.
- Grow a Garden should be a positive (real) example with an "accused then retracted" flag. Labelling it botted would teach the model to flag organic viral growth.
- Hindenburg's game-level claims show that botting and AFK are possible and present. They don't show what share they make up.

### Gaps
- **No bot % for any named game.** I found none in press, Roblox statements or the short-seller report. Hindenburg's "36% of the unique daily token IDs ... only seen once" is platform-level, and it doesn't call those IDs bots.
- **Steal a Brainrot, 99 Nights in the Forest, Dead Rails:** I found no press or creator accusation of botting (searched 2026-12-10). One DevForum user named Steal a Brainrot and Blox Fruits in a bot thread (2026-09-04), but I didn't capture the exact words.
- **Speaker unverified:** "our preliminary analysis confirms genuine popularity, not artificial inflation". Wikipedia credits it to Roblox via PC Gamer, but PC Gamer's article body didn't load, so I can't confirm who said it.
- **Unread pointer:** a search summary mentioned a DevForum post about a botting service ("Nexus Services", about 30,000 bot accounts). I didn't read the page, so it's not used (thread 3768546 is a guess at where it came from).
- I couldn't read Bloomberg's 2025-05-30 Grow a Garden "underground fruit economy" piece directly. I saw search snippets only, so I didn't use it.

## Which games are AFK-heavy (CCU inflated by idle humans or scripted alts)?

### Takeaway
"AFK for UGC" games say in their own Roblox descriptions that they pay for idle time, so labelling them is high confidence. Larger games named as AFK or "zombie" heavy all come from Hindenburg's 2024 session tracking (low confidence, one-sided). Roblox itself admitted, when launching Creator Rewards in June 2025, that its old payout model rewarded "long, passive, or AFK sessions".

### Cited Findings
- **AFK For UGC** (universe 10096246276). Its own description: "Earn 1 Point per Second you AFK in the Game" and "Stay AFK in game to automatically earn points or participate in events!" Created 2026-04-28. — [Roblox games API, read 2026-12-10](https://games.roblox.com/v1/games?universeIds=10096246276)
- **AFK and Hangout for UGC** (universe 3523399285). Its own description: "Welcome to AFK and Hangout for UGC, where users can collect coins by waiting throughout timers and earn free UGC Limiteds Items, this is a semi AFK game". — [Roblox games API, read 2026-12-10](https://games.roblox.com/v1/games?universeIds=3523399285)
- **Creatures of Sonaria and Sol's RNG.** "The top games attracting obvious zombie activity from our test included “Creatures of Sonaria”, followed by “Sol’s RNG”". — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Southwest Florida.** "The Game With The 3rd Highest Zombie Engagement Hours, Per Our Testing, Is Easy To Play AFK" (a section heading). I matched the IDs by name through Roblox's search API. — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Race Clicker.** "Race Clicker had the longest "zombie" sessions in our sample, with two players remaining in the game for 50 hours". Also: "The game has a built-in feature that allows players to join the game in AFK or Away From Keyboard mode." The game's 2026-12-10 description doesn't mention AFK. — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Pet Simulator 99 (alt farming).** "by using 10 accounts operating for three straight days on a game called “Pet Simulator 99”". — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Hindenburg's general claim:** "Roblox seems to be incentivizing developers to create AFK games, which artificially increases engagement in the games." — [Hindenburg Research, 2024-10-08](https://www.hindenburgresearch.com/roblox)
- **Roblox's own admission (Tier 1).** The Creator Rewards FAQ says that under the old Engagement-Based Payouts, "experiences encouraging long, passive, or AFK sessions could capture a disproportionate share of earnings". It also says "experiences that previously had unusually long session times may see reduced earnings." — [DevForum, Roblox account, 2025-06-24](https://devforum.roblox.com/t/introducing-creator-rewards-earn-more-by-growing-the-community/3777628)
- **The new payout rule.** It pays per user who "spends at least 10 minutes in their experience over the course of the day", effective "All creators begin earning Daily Engagement Rewards starting July 24, 2025." It also prohibits "Using bots, automated tools, browser extensions, plugins, or manipulating teleports to artificially generate visits". — [Creator Hub docs, Creator Rewards (last_updated 2026-12-10)](https://create.roblox.com/docs/creator-rewards.md)

### Inferences
- Since 2025-07-24, the payout reason to keep long AFK sessions running is mostly gone: rewards now hinge on a 10-minute daily threshold for active spenders. So AFK-heavy CCU after mid-2025 may come more from in-game reward loops (UGC for time, offline/AFK farming, item resale) than from payouts. That is my inference.
- AFK-heavy games should have flat diurnal curves: CCU that stays high overnight in their main regions. That's a hypothesis to test, not a sourced finding.

### Gaps
- I found no source on PLS DONATE or other booth/idle games inflating CCU, even though the design suggests it.
- I found no idle-share estimate for any game.

## Has Roblox removed or penalised games for artificial engagement, and what has it said about bots in CCU and charts?

### Takeaway
Roblox has said three things on record. Bots inflate developer content (10-K, quoted 2024). It runs bot and alt detection (January 2025). And on 2026-08-19 it began a bot-account enforcement wave: rolling back follows, votes and group joins, excluding "all known bot engagement" from Recommended For You, and warning that "Concurrent player counts may fluctuate". I found no Roblox statement naming a game removed or penalised for botting.

### Cited Findings
- **2026-08-19, Roblox account on the DevForum (Tier 1).** "We launched an enforcement wave against bot accounts earlier this week and will continue taking action." "Follows, pending friend requests, votes, and group joins from these accounts will be rolled back." "We exclude all known bot engagement from Recommended For You (RFY)". "Concurrent player counts may fluctuate over the next few weeks." "detected bot accounts might be kicked from game sessions in real-time". It also says it is "not making any changes to Discovery ranking as part of this enforcement". Its example "If 20 of your 100 visits were bots ..." is an illustration, not a measured rate. — [DevForum 4820656, 2026-08-19](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
- **2025-01-08, Roblox account (Tier 1).** "Account farming, accelerated play, and modified clients are not aligned with our vision for Roblox." It says Roblox "made significant improvements to our bot detection systems" and is "hard at work improving our automatic alt-detection service". No games are named. — [DevForum 3360580, 2025-01-08](https://devforum.roblox.com/t/preventing-account-farming-and-exploits/3360580)
- **Roblox 10-K DAU caveat (Tier 1).** "our DAUs are not a measure of unique individuals accessing Roblox", and "if undetected, fraud and unauthorized access to our platform may contribute, from time to time, to an overstatement of DAUs." — [Roblox statement PDF quoting its 10-K](https://interactive.wtol.com/pdfs/hindenburg-statement-final.pdf)
- **Discovery docs.** Recommendation signals use only organic Recommended-for-You joins ("Each signal is based on users who organically joined from the Recommended for You sort on Home."). Playtime is capped: "There is a maximum of 60 minutes per user, per game, per day." The docs don't mention bots. — [Creator Hub, Discovery](https://create.roblox.com/docs/discovery)
- **The June 2026 discovery post** (Chief Growth Officer John Ciancutti) has no sentence on bots or manipulation. — [Roblox Newsroom, 2026-06-15](https://about.roblox.com/newsroom/2026/06/optimizing-discovery-great-games-reach-millions-players-roblox)

### Inferences
- CCU data from before and after 2026-08-19 may not be comparable for games with heavy bot traffic: drops in late August and September 2026 could be purge effects, not lost players. Mark that window in the tracker.
- The 60-minute cap per user per day on the RFY playtime signal means AFK hours barely help recommendation ranking. That points to the "AFK for UGC" incentive being on-game rewards, not discovery. This is my inference.

### Gaps
- I found no Roblox statement naming a specific game removed or penalised for botting. DevForum threads about takedowns exist, but they're Tier 4 and the reasons are unclear.
- I found no statement on whether the public `playing` count (the games API and Charts) excludes detected bots. The 2026-08 post only says counts "may fluctuate".

## Which games have good evidence of being mostly real players (comparison group)?

### Takeaway
The best-evidenced positives are Grow a Garden (accusation retracted, Roblox vouched, records cited in an investor letter) and Steal a Brainrot (Bloomberg-reported ~US$64M of real-money purchases per RoMonitor, plus an investor-letter record). 99 Nights in the Forest, Dress to Impress and Dead Rails have only Roblox's own figures and no accusations found, so they're weak positives. Independent proof that a big game is mostly human is rare. Most "real" evidence is the absence of accusations plus company statements.

### Cited Findings
- **Grow a Garden.** From the investor letter: "In July, Grow a Garden set what was then a world record for the most concurrent videogame players at nearly 22 million." — [Roblox Q3 2025 Shareholder Letter, 2025-10-30](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf). Also Roblox says the stats are legit ([Game File, 2025-05-21](https://www.gamefile.news/p/grow-a-garden-roblox-interview)), and the accuser retracted ([Investing.com, 2025-05-21](https://ng.investing.com/news/analyst-ratings/td-cowen-maintains-sell-rating-on-roblox-stock-40-target-93CH-1931406)). The Roblox newsroom says it "recently broke the Guinness World Records® achievement for most concurrently played video game" at about 21.6M ([Roblox Newsroom, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games)).
- **Steal a Brainrot.** It "has earned an estimated US$64mil (RM252mil) in real money from in-game purchases" (per RoMonitor), with "as many as 24 million simultaneous players". — [Bloomberg via The Star, 2026-03-25](https://www.thestar.com.my/tech/tech-news/2026/03/25/robloxs-hit-game-steal-a-brainrot-battles-its-many-imitators). And: "Earlier this month, Steal a Brainrot eclipsed 25 million concurrent players." — [Roblox Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf)
- **99 Nights in the Forest.** "...witnessed the rise of two new viral experiences: Steal a Brainrot and 99 Nights in the Forest. Each of these experiences achieved concurrent user peaks which would have exceeded those of our entire platform last year." — [Roblox Q3 2025 letter](https://s27.q4cdn.com/984876518/files/doc_financials/2025/q3/Q3-2025-Shareholder-Letter.pdf)
- **Dress to Impress, with Grow a Garden.** They "helped double Roblox's peak concurrent player count from 13.9 million in April to 30.6 million in June 2025." — [Roblox Newsroom, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games)
- **Dead Rails.** "Dead Rails spiked to 1 million concurrent users." That was March 2025, and it used all available CPU. — [Roblox Newsroom, 2025-06-24](https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games)

### Inferences
- Roblox's own CCU figures are Tier 1 for "what Roblox counted", not for "humans". Roblox's 10-K says undetected bots can inflate counts. So the company letters raise confidence only modestly: Roblox would be unlikely to feature a record in an investor letter if it had found it botted.
- For the model, treat "real" positives as: no upheld accusation, plus big real-money spending (Steal a Brainrot), or an accuser's retraction with a platform statement (Grow a Garden). Long-running games named in the Hindenburg report (Blox Fruits, Adopt Me!) belong in a "mixed" bucket: real large audiences, with some bot or alt presence alleged.

### Gaps
- I found no independent audit (for example a third-party human-verification study) for any game.
- I didn't check long-running "normal daily wave" games (Brookhaven, Jailbreak and similar) against sources this run. Their diurnal curves could be checked from the project's own CCU history instead.
- The positive group leans on Roblox-published figures. Independent revenue evidence was found only for Steal a Brainrot, and that is a tracker estimate.
