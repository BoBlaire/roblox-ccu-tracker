# Bot and alt accusations against Roblox's 2025-2026 chart-topping games

Researched 2026-12-10 (local; Roblox API reads at about 2026-12-11 00:05-02:40 UTC). Tiers follow the vault's Research Rules: Tier 1 = Roblox or the developer, Tier 2 = reputable press, Tier 3 = tracker/data sites and blogs, Tier 4 = community posts (pointers only). X/Twitter returned HTTP 402 to every automated read (including the official oEmbed endpoint), so every X post below is a **search-result pointer only, not read**; their dates were decoded from the post IDs (Twitter snowflake timestamps, UTC). Reddit and Discord were not read. YouTube titles, dates and descriptions were read from the raw watch pages.

## Anime Pixel Legends (universe 10774764208, place 127888232241302): is it publicly accused of botting, and is it 16+?

### Takeaway
Yes, it is loudly accused, from 2026-12-07 onward, by community/creator voices (Tier 4): YouTube videos call it "ALT/BOTTED" and "250K BOTS", and X posts (unread, pointers) say it was "botted to over 500,000" and that there are "like 30,000 real players". No Roblox or developer statement and no press article was found; nothing confirms or measures the bot share. The "95% bots" figure was not found on any page, though the unread KreekCraft post (~30k real at ~500k+) would imply roughly 94%. The **16+ rating is false**: Roblox's own age-recommendation API returns "Maturity: Minimal" / "Suitable for everyone" for this universe.

### Cited Findings
- **Roblox's own data (Tier 1), read 2026-12-11 ~00:05 UTC:** `"playing":1236172,"visits":59559320,"maxPlayers":24,"created":"2026-11-05T05:55:17.95Z"`, `"favoritedCount":61017`; votes `"upVotes":74691,"downVotes":4658`. Creator group FairsGames (id 52278791). — [games.roblox.com v1/games](https://games.roblox.com/v1/games?universeIds=10774764208), [votes](https://games.roblox.com/v1/games/votes?universeIds=10774764208)
  - Our calculation (derived, not a source claim): visits per current player = 59.56M / 1.236M ≈ 48; favorites per player ≈ 0.049; upvotes per player ≈ 0.06. For comparison from the same API call: Steal An Egg 12.94B visits / 481k playing ≈ 26,900 visits per player and 22.7 favorites per player; Snipe For Animals ≈ 655 visits and 12.6 favorites per player; Hyper Realistic Ragdoll ≈ 1,850 visits and 5.2 favorites per player.
  - A 24-player server cap at 1.236M CCU means at least ~51,500 live servers (our calculation).
- **Maturity rating (Tier 1):** Roblox's age-recommendation endpoint returns `"displayName":"Minimal"`, `"displayNameWithHeaderShort":"Maturity: Minimal"`, descriptor `"Suitable for everyone"`. So the "16+" claim the owner heard is not true as of 2026-12-11. No page was found that says the game is 16+ or 17+. — [Roblox experience-guidelines API (POST, universeId 10774764208)](https://apis.roblox.com/experience-guidelines-api/experience-guidelines/get-age-recommendation)
- **Who owns it (Tier 1):** The FairsGames group's owner is `"username":"misfitsbsthree"` (verified badge, account created 2026-03-30), and the group has 288,059 members. The **same account owns the group that publishes Steal An Egg** (group 825735094). — [groups API 52278791](https://groups.roblox.com/v1/groups/52278791), [groups API 825735094](https://groups.roblox.com/v1/groups/825735094), [users API](https://users.roblox.com/v1/users/10751598093)
  - Inference: the account name and the shared owner suggest Anime Pixel Legends belongs to the same publisher as Steal An Egg (Misfits Gaming claims Steal An Egg on X; see below). No page states this link outright.
- **YouTube, 2026-12-07 16:25 PST (Tier 4):** video titled "ANIME PIXEL LEGENDS HAS 250K BOTS ON IT & ITS CLAUDE INFESTED!! WHAT IS THIS", channel "zombie", 31,337 views at read time; the description gives no evidence or method. — [YouTube PKZTkCtt8SE](https://www.youtube.com/watch?v=PKZTkCtt8SE)
- **YouTube, 2026-12-08 05:24 PST (Tier 4):** "Anime Pixel Legends is ALT/BOTTED AI SLOP", channel "Balakay", 32,480 views; description: "modern day roblox is so giga fried". No numbers. — [YouTube dYAyXFqu_zw](https://www.youtube.com/watch?v=dYAyXFqu_zw)
- **YouTube, 2026-12-09 01:46 PST (Tier 4, an explainer):** "a 1-MONTH-OLD game just beat every game on Roblox.... people say it's FAKE", channel "allstar". Description: "Anime Pixel Legends just hit number one on Roblox: half a million players at once, about a month after it came out. On the day it got there, creators said those players weren't real." Chapters include "They aren't real" and "We checked"; it cites RoTrends and Roblox's game pages for counts. The video's own verdict was not readable (description only). — [YouTube W9dS-iyP74Y](https://www.youtube.com/watch?v=W9dS-iyP74Y)
- **X posts (pointers only, not read; HTTP 402):**
  - IDK Stats, 2026-12-07 19:32 UTC, per search snippet: "Anime Pixel Legends has reportedly reached 200K concurrent players. However, the unusually high player count raises questions about the legitimacy of its growth." — [x.com/IDKStats/status/2130022665243226412](https://x.com/IDKStats/status/2130022665243226412)
  - IDK Stats, 2026-12-08 14:45 UTC, per snippet: "Anime Pixel Legends has been botted to over 500,000 concurrent players. It is currently the 3rd largest Roblox game." — [x.com/IDKStats/status/2130312849369215463](https://x.com/IDKStats/status/2130312849369215463)
  - KreekCraft, 2026-12-08 15:01 UTC, per snippet: "There's like 30,000 real players. This might be the most botted Roblox game of all time." — [x.com/KreekCraft/status/2130316733789422064](https://x.com/KreekCraft/status/2130316733789422064)
  - NightFoxx, 2026-12-08 21:37 UTC, per snippet: "Anime Pixel Legends (aka BOT Hangout) is now the MOST Popular game on roblox". — [x.com/MrNightfoxx/status/2130416611136098319](https://x.com/MrNightfoxx/status/2130416611136098319)
- **Tracker sites (Tier 3) show the count but say nothing about bots:** Rolimons, read ~2026-12-11: players "1,236,796", all-time peak "1,236,796" "5 minutes ago", favorites "60,970", rating "94.130%"; no bot mention. — [Rolimons](https://www.rolimons.com/game/127888232241302). Baseplate.tools: "1,236,172" playing, "59.56M" visits, earnings "≈ $5.6M" per month (range "≈ $2.3M" to "≈ $14M"); no bot mention. — [baseplate.tools](https://baseplate.tools/en/games/10774764208). Obbyscout: "It peaked at 1,209,525 on Friday, Dec 11 at 02:00 UTC", tracking "since we started tracking on Dec 6"; no bot mention. — [obbyscout](https://obbyscout.com/games/anime-pixel-legends)
  - The count kept **rising after** the accusations (200K on 12-07, "over 500,000" on 12-08, 1.08M in the owner's tracker on 12-10, 1.236M at 12-11 00:05 UTC). No removal, reset or exposure cut was visible as of 2026-12-11.
- **Developer response:** none found. A search summary pointed to a fan wiki saying the owner "SH0Y0_SAN" spoke on Dec 9, but that wiki gives no link and the name doesn't match the group owner the API shows (misfitsbsthree); not used.

### Inferences
- The accusers give no measurement (no server-list sampling, no join test); they rest on the curve's speed and the engagement gap. The Roblox API numbers back the gap strongly: ~48 lifetime visits per current player is far below every other top game, which means most of the 1.2M concurrent accounts either joined very recently and never left, or never generate visits like real sessions. That pattern fits bots/alt farms better than real players, but it is our inference, not a source's finding.
- If KreekCraft's "~30,000 real" were right at ~500k+ CCU, the bot share would be ~94%, which matches the owner's "~95%" rumour; the rumour may trace to that post (unverified, unread).
- The game being rated Minimal (not 16+) removes the "a 16+ game can't hit 1M" argument; nothing public about a 16+ angle was found.
- The game has offline rewards ("💤 Earn rewards even while you're offline" in its own description) and auto battles; that gives an AFK incentive, but AFK humans would still show more visits per CCU than 48.

### Gaps
- No Roblox or developer statement; no press (Dexerto, Game File, PocketGamer.biz, etc.) article found on the accusations as of 2026-12-10.
- X posts unreadable (402), so their exact wording, replies and any evidence images couldn't be checked; Reddit and the game's Discord not read.
- The allstar video's "We checked" section wasn't readable (no transcript fetched).

## Steal An Egg (10563114921 / 107778070777162), Snipe For Animals (10776692342 / 134649509355224), Hyper Realistic Ragdoll (10773618503 / 101277003916102)

### Takeaway
No solid bot accusation was found for any of the three. Steal An Egg had only a speculative X poll (Aug 2026, unread); its Roblox engagement numbers are huge and look like a real mega-hit. Snipe For Animals: nothing at all about bots. Hyper Realistic Ragdoll was taken down (made unavailable) at least twice in Nov-Dec 2026 and came back; every source points to content/age moderation, none to bots.

### Cited Findings
- **Steal An Egg, Roblox data (Tier 1), read 2026-12-11:** `"playing":481456,"visits":12941044094`, `"favoritedCount":10926046`, created `2026-07-25`, maxPlayers 7; votes 4,490,112 up / 434,580 down; maturity "Minimal". Group "and Collect Rare Pets" (825735094), owner misfitsbsthree, 129,478,709 members. — [games API](https://games.roblox.com/v1/games?universeIds=10563114921), [groups API](https://groups.roblox.com/v1/groups/825735094)
- **Steal An Egg peak (Tier 3 relaying an industry report):** OtakuKart, 2026-10-16, Britney Jones: "Steal an Egg recorded 6 billion visits and a peak of 14.2 million concurrent players during Q3 2026." Source chain: "Aream & Co.'s Q3 2026 gaming industry report", which "draws on gaming market data from multiple providers, including Rotrends Stats". No mention of bots. — [OtakuKart](https://otakukart.com/robloxs-steal-an-egg-reaches-6-billion-visits-and-14-2-million-peak-concurrent-players/)
- **Steal An Egg, pointers only (X, not read):** Misfits Gaming, 2026-08-21 12:59 UTC, per snippet: "Steal An Egg reached the top of the entire platform with 371,000 concurrent players." — [x.com/MisfitsGG/status/2090785862632038706](https://x.com/MisfitsGG/status/2090785862632038706). IDK Stats, 2026-08-23 06:06 UTC, per snippet: "do you think Steal An Egg is botted? ... I've seen some people say it's botted." — [x.com/IDKStats/status/2091406586476650737](https://x.com/IDKStats/status/2091406586476650737). That poll came two days after Roblox's bot purge started (below).
- **Snipe For Animals (Tier 1 data):** `"playing":149341,"visits":97790737`, `"favoritedCount":1881809`, created 2026-11-14, maxPlayers 6; 120,846 up / 4,772 down; maturity "Mild" (violence). Group Marde Studios (owner msiri). No bot accusation found in searches (results were all guides and code pages). — [games API](https://games.roblox.com/v1/games?universeIds=10776692342)
- **Hyper Realistic Ragdoll (Tier 1 data):** `"playing":99033,"visits":183078811`, `"favoritedCount":511383`, created 2026-10-29, **maxPlayers 1** (single-player servers), maturity "Moderate" (blood, fear, violence). Group Emo Playworks (owner Dev_Emir). — [games API](https://games.roblox.com/v1/games?universeIds=10773618503)
- **Hyper Realistic Ragdoll takedowns (Tier 3 tracker):** RoStats shows the game's own announcements "⚠️ Game Temporarily Unavailable" (26 days ago, i.e. ~2026-11-14), "Game Temporarily Unavailable" (3 days ago, ~2026-12-07) and "We're Back! 🎉 Hyper Realistic Ragdoll Is Open Again" (32 hours ago, ~2026-12-09); peak "201,015" (~2026-11-14). The words "bot"/"botting" do not appear. — [RoStats](https://rostats.io/games/10773618503). Search results also pointed to YouTube videos ("This Hyper Realistic Ragdoll Game Got BANNED..") and an X post (Valra, 2026-11-16, "Another ragdoll game with 44m visits just got moderated") about a moderation wave on ragdoll games — pointers only, not read.

### Inferences
- Steal An Egg: ~26,900 lifetime visits and ~22.7 favorites per current player is normal-hit engagement, the opposite of Anime Pixel Legends' profile, even though the same account owns both groups. Label it "real" with low-medium confidence (no source says so; our data reading).
- Hyper Realistic Ragdoll's removals look like content moderation (it carries blood/violence descriptors), not bot enforcement. With maxPlayers 1, its CCU equals its server count, which is a useful sanity check but no bot sign.

### Gaps
- No chart-shape analyses for these three were found. No bans for botting.
- The reason for the Hyper Realistic Ragdoll takedowns was not stated by Roblox or the developer on any page read.

## Older 2025 hits: new bot/ban/"fake CCU" evidence since mid-2025 (Grow a Garden, Steal a Brainrot, 99 Nights in the Forest, Dead Rails, Dress to Impress, Sol's RNG)

### Takeaway
Nothing new and solid. No game-specific bot accusation since mid-2025 was found for any of the six. The only platform-level news is Roblox's own August 2026 bot-account purge (below), which named no games.

### Cited Findings
- **Grow a Garden:** Wikipedia still carries the May 2025 TD Cowen allegation and its retraction (refs PC Gamer 2025-05-26, IGN 2025-05-30, Game File, PCGamesN 2025-05-21) and Roblox's line "our preliminary analysis confirms genuine popularity, not artificial inflation" (no citation attached in the article). All of this predates mid-2025 and is already in the owner's earlier research. — [Wikipedia: Grow a Garden](https://en.wikipedia.org/wiki/Grow_a_Garden)
- **Steal a Brainrot:** Wikipedia's only related line: "the game has attracted many cheaters, such as those who use automation scripts for cash collection and stealing" (cites Game Rant, 2025-07-26). No bot-CCU claim; peaks cited 24 million (2025-09-13) and 25.4 million (October 2025, PocketGamer.biz). — [Wikipedia: Steal a Brainrot](https://en.wikipedia.org/wiki/Steal_a_Brainrot)
- Roblox data, read 2026-12-11: Steal a Brainrot 73,777 playing / 74.75B visits; Grow a Garden 19,251 playing / 36.05B visits. — [games API](https://games.roblox.com/v1/games?universeIds=7709344486,7436755782)
- 99 Nights, Dead Rails, Dress to Impress, Sol's RNG: searches returned only player-count snapshots, no bot claims (search summary; nothing read worth citing).

### Inferences
- With no new claims, the earlier labels for these games should stand; the Aug 2026 purge is the one event that could have shifted their counts, and no page tied a drop to any of them.

### Gaps
- Searched only in English via the web search tool; Reddit/X threads about these games after mid-2025 couldn't be read.

## Botting the charts: services, sponsored traffic, Roblox statements and punishments (2025-2026)

### Takeaway
Roblox itself confirmed (Tier 1) a platform-wide bot-account enforcement wave starting the week of 2026-08-19, warning that games' player counts would drop, and a 2026-11-23 follow-up about removing bot follows. Roblox named no games. Community posts (Tier 4) describe bot raids that pushed games onto "Top Playing Now" (May 2026) and claim large bot shares in Murder Mystery 2 and Pet Simulator 99 and among Sponsored Ads traffic. No game was found removed, banned or stat-reset by Roblox **for botting**.

### Cited Findings
- **Roblox (Tier 1), 2026-08-19, DevForum News & Alerts, posted by the official "Roblox" account (staff: true):** "We launched an enforcement wave against bot accounts earlier this week and will continue taking action." and "As part of this platform-wide cleanup, you may notice a decrease in your game's player count and your profile followers as these accounts are removed." — [Actioning Against Bot Accounts On Roblox](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
- **Roblox (Tier 1) follow-up, 2026-11-23, same thread (post 52):** "Over the coming months, we'll also remove follows from additional bot accounts we've identified." and "Some creators may see a larger change if bots followed their accounts or they purchased follows." Then the thread was closed. — [same thread, page 3](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656?page=3)
- **Replies to the purge post (Tier 4), 2026-08-19/20:** Ziscore: "Over 80% of MM2's CCU being bots is crazy"; Nate_O: "Pet Simulator 99's server page has mostly consisted of same-looking accounts". — [same thread](https://devforum.roblox.com/t/actioning-against-bot-accounts-on-roblox/4820656)
- **Press on the purge (Tier 2/3):** ComicBook.com, 2026-08-26, Brian Walton, names no games and gives no Roblox bot share; it says games "may look like ghost towns". — [ComicBook.com](https://comicbook.com/gaming/news/roblox-is-finally-purging-bots-and-it-could-make-fan-favorite-games-unplayable/). Search summaries pointed to blogs claiming MM2 fell from ~1.35M to ~200K CCU (kreativ58.de, lolga.com, mmoexp.com) — not read here; trade/boosting shops, treat as low.
- **Bot raids onto the charts (Tier 4), DevForum 2026-05-02/04:** LIPS1112 says Bomb Troll Tower "went from 0 players for a long time to 20K+ CCU ALL IN ONE HOUR", with usernames "similar and seem auto generated"; then "ALL Of the bots have moved to this game to get it to over 30,000 CCU" (Slayer Infinity), which was "listed on the 'Charts' page in the 'Top Playing Now' category"; later says "they are both games that belong to them". Another user blamed "robux generator scams". No staff reply. — [Roblox game botted with 20 THOUSAND players!?](https://devforum.roblox.com/t/roblox-game-botted-with-20-thousand-players-new-exploit/4614391)
- **Sponsored Ads traffic (Tier 4), DevForum 2026-08-22/24:** CenturyofGaming: "Something like 30-50% of players at a given time from my ads seem to be bots or play super weirdly."; zombi_vadim: "All the top games are crawling with bots." A Roblox staff member posted but the text wasn't in the readable content. — [Sponsored Ads & Botting](https://devforum.roblox.com/t/sponsored-ads-botting/4824752)
- **Botting services:** a search summary pointed to Discord directory listings (discadia) advertising "botting CCU, game likes, game favorites"; the page came back empty to the fetch, so this is unverified.

### Inferences
- Tier 1 confirms bots inflated some games' CCU enough for Roblox to warn about drops, but Roblox gave no per-game numbers, so it can't calibrate a per-game bot share.
- Anime Pixel Legends hit 1.2M **after** the August purge began, and Roblox says enforcement continues; if it is botted, either the detection hasn't caught these accounts or action is pending.

### Gaps
- No Roblox statement on any specific game's bots; no game found punished, removed or reset for botting in 2025-2026.
- No Tier 1/2 source on commercial CCU-botting services or sponsored bot traffic.
