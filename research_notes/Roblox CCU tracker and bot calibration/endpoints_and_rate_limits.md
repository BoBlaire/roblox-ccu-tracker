# Roblox public web endpoints for a CCU tracker, and how to poll them politely (as of 2026-12-10)

Method: live tests on 2026-12-10 between 14:03 and 14:16 local time, Python stdlib `urllib`, User-Agent `ccu-tracker-research/0.1`, no cookies, no login, no proxies, at least 3.5 s between requests, stop on 429. About 75 requests in total. Every live claim below is a single run from one home IP on one day (Tier 1 for "what the server returned today", but one sample). The spec claims come from Roblox's own OpenAPI file in the local Creator Docs clone (`E:\Reference\creator-docs\content\en-us\reference\cloud\openapi.json`, repo commit `7cbffff`, 2026-11-10), cited below by its public copy at https://create.roblox.com/docs/cloud/openapi.json. Scratch scripts: `C:\Users\Bobla\AppData\Local\Temp\claude\s\340849442309\scratchpad\t1.py` to `t8.py`.

## Quick reference: which endpoints and how fast (live, 2026-12-10)

### Takeaway
Every endpoint now sends `x-ratelimit-limit / -remaining / -reset` headers, so the poller can read its budget instead of guessing. The limits differ a lot per endpoint: thumbnails 1200/min, games 300/min, votes and favorites 200/min, explore 50/min, omni-search 4 per second, and the server list only **3 per minute**.

### Cited Findings
| Endpoint (GET, no auth) | Batch / page | `x-ratelimit-limit` seen | Works today |
|---|---|---|---|
| `https://apis.roblox.com/explore-api/v1/get-sorts?sessionId=<uuid>[&device=][&country=][&sortsPageToken=]` | 6 sorts per page, 5 pages | `50, 50;w=60` | yes |
| `https://apis.roblox.com/explore-api/v1/get-sort-content?sessionId=<uuid>&sortId=<id>[&device=][&country=]` | whole sort (≤ ~100 games), no paging | `50, 50;w=60` | yes |
| `https://apis.roblox.com/search-api/omni-search?searchQuery=<q>&sessionId=<uuid>&pageType=all[&pageToken=]` | 40 games/page | `4, 4;w=1` | yes |
| `https://games.roblox.com/v1/games?universeIds=<≤50>[&fields=]` | 50 ids | `300, 300;w=60` | yes |
| `https://games.roblox.com/v1/games/votes?universeIds=<≤100>` | 100 ids | `200, 200;w=60` | yes |
| `https://games.roblox.com/v1/games/{universeId}/favorites/count` | 1 id | `200, 200;w=60` | yes |
| `https://thumbnails.roblox.com/v1/games/icons?universeIds=<≤100>&size=&format=&isCircular=false` | 100 ids | `1200, 1200;w=60` | yes |
| `https://games.roblox.com/v1/games/{placeId}/servers/Public?limit=10\|25\|50\|100[&sortOrder=Asc\|Desc][&excludeFullGames=][&cursor=]` | 100 servers/page | `3, 3;w=60` | yes, but 3/min |
| `https://games.roblox.com/v2/games/{placeId}/servers/Public?...` | 100 | `3, 3;w=60` (separate bucket) | yes |
| `https://apis.roblox.com/universes/v1/places/{placeId}/universe` | 1 | not recorded | yes, returns `{"universeId":383310974}` |

- Header values above were read off the live 200 responses, e.g. explore: `'x-ratelimit-limit': '50, 50;w=60', 'x-ratelimit-remaining': '49', 'x-ratelimit-reset': '46'`; games/v1/games: `'300, 300;w=60'`; votes: `'200, 200;w=60'`; thumbnails: `'1200, 1200;w=60'`; omni-search: `'4, 4;w=1'`; servers v1 and v2: `'3, 3;w=60'` — live tests, [explore](https://apis.roblox.com/explore-api/v1/get-sort-content), [games](https://games.roblox.com/v1/games), [votes](https://games.roblox.com/v1/games/votes), [icons](https://thumbnails.roblox.com/v1/games/icons), [omni-search](https://apis.roblox.com/search-api/omni-search), [servers](https://games.roblox.com/v1/games/920587237/servers/Public) (2026-12-10).
- Every response also carries `x-terms-message: Terms apply https://rblx.co/TOU.`, which 301-redirects to the Roblox Terms of Use — live test (2026-12-10), [rblx.co/TOU](https://rblx.co/TOU).
- The header format matches what Roblox documents for Open Cloud: "`x-ratelimit-limit` | The total number of requests allowed within the rate limit window. This may include multiple limit values for different time windows." — [Rate limits, Creator Docs](https://create.roblox.com/docs/cloud/reference/rate-limits) (local clone 2026-11-10). That page is about Open Cloud (API-key / OAuth) limits; it does not list limits for the cookie/legacy web APIs.

### Inferences
- The windows behave like fixed 60 s windows: `x-ratelimit-reset` counts down and `remaining` resets to full after it (servers: remaining 2 → 1 → 2 → 1 across windows at 21 s spacing).
- Budget for a poller (one IP, unauthenticated): 50 explore calls/min is ample (a full explore sweep is 5 `get-sorts` pages); `games/v1/games` at 300/min × 50 ids = up to 15,000 universes/min in theory; a polite target of ≤ 1 request/s per host keeps far under every limit except omni-search (4/s) and the server list (3/min).
- Our earlier probe's "~11 rapid requests then 429 for ~30 s, no Retry-After" does not match any limit seen today on these endpoints (the only 429s today came from the server list, and they *did* carry `retry-after: 5`). Either a limit changed, or that 429 came from a different endpoint. Treat the headers, not a fixed number, as the truth.

### Gaps
- Whether these limits are per IP, per edge node, or global per client was not tested (we saw two edges, `c077` / `c086` / `c088`, in `x-roblox-edge`). Couldn't test from a second IP.
- Limits were read once; Roblox can change them without notice (see the deprecations question).

## Votes and favorites: `games/v1/games/votes`, favorites count

### Takeaway
`/v1/games/votes` works unauthenticated, takes up to **100** universe IDs (101 → HTTP 400 "Invalid input."), and returns `{data:[{id, upVotes, downVotes}]}`. Favorites are in `games/v1/games` as `favoritedCount` (50 per call), so the single-id `/favorites/count` endpoint isn't needed.

### Cited Findings
- 100 ids → 200 with 100 items; 101 ids → 400, body `Invalid input.` — live test, [votes](https://games.roblox.com/v1/games/votes) (2026-12-10 14:03:50 / 14:03:53).
- Sample item: `{'id': 383310974, 'upVotes': 9701532, 'downVotes': 1519122}` — live test, [votes](https://games.roblox.com/v1/games/votes) (2026-12-10).
- Spec: operation `Voting_MultiGetGameVoteStatus`, param `universeIds` (array of int64), response `GameVoteResponse` with `id`, `upVotes`, `downVotes`; security `[{}, {'roblox-legacy-cookie': []}]` (the empty `{}` means auth is optional). The single-id `/v1/games/{universeId}/votes` is marked `EXPERIMENTAL` with `x-roblox-recommended-alternatives` pointing at `/v1/games/votes` — [Roblox OpenAPI document](https://create.roblox.com/docs/cloud/openapi.json) (local copy 2026-11-10).
- `GET /v1/games/{universeId}/favorites/count` → `{'favoritesCount': 10920525}` unauthenticated — live test, [favorites count](https://games.roblox.com/v1/games/10563114921/favorites/count) (2026-12-10). Spec marks it `EXPERIMENTAL`; errors `400 3: The universe's root place is invalid`, `404 2: The requested universe does not exist` — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json).
- `games/v1/games` full field list today includes `favoritedCount` (also: `allowedGearCategories, allowedGearGenres, canonicalUrlPath, copyingAllowed, createVipServersAllowed, created, creator, description, genre, genre_l1, genre_l2, id, isAllGenre, isCommunityLicensed, isContentRestricted, isFavoritedByUser, isGenreEnforced, isOfficiallyLicensed, maxPlayers, name, playing, price, rootPlaceId, sourceDescription, sourceName, studioAccessToApisAllowed, universeAvatarType, untranslated_genre_l1, updated, visits`) — live test, [games](https://games.roblox.com/v1/games?universeIds=383310974) (2026-12-10).
- Explore and omni-search items already carry `totalUpVotes` / `totalDownVotes` — live test (2026-12-10), see the explore and search questions.

### Inferences
- For a tracker, votes come free with discovery (explore/search items). Use `/v1/games/votes` (100 per call) only for universes being tracked that weren't seen in a sort this cycle.
- The two votes calls 3 s apart gave slightly different numbers (4488373 vs 4488352 upvotes for one game), so votes are live, not cached daily.

### Gaps
- Votes for universes with voting disabled or for private games weren't tested.

## Game icons: `thumbnails.roblox.com/v1/games/icons`

### Takeaway
Up to **100** universe IDs per call (101 → 400 code 1 "There are too many requested Ids."). Sizes allowed: `50x50, 128x128, 150x150, 256x256, 420x420, 512x512`; formats `Png, Jpeg, Webp` (also `Ico, Icns`). Items are `{targetId, state, imageUrl, version}`; all 95 tested were `state: Completed`.

### Cited Findings
- Spec param enums: `size` "enum": ["50x50", "128x128", "150x150", "256x256", "420x420", "512x512"], default "50x50"; `format` ["Png", "Jpeg", "Webp", "Ico", "Icns"], default "Png"; `returnPolicy` ["PlaceHolder", "ForcePlaceHolder", "AutoGenerated", "ForceAutoGenerated"] (default PlaceHolder; 403 code 9 "User not authorized to use AutoGenerated or ForceAutoGenerated return policies."); `isCircular`. Marked `STABLE`. Errors: "1: There are too many requested Ids. 2: The requested image format is invalid… 3: The requested size is invalid." — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json) (local copy 2026-11-10).
- Live: 100 ids → 200 with 100 items; 101 → `{'errors': [{'code': 1, 'message': 'There are too many requested Ids.'}]}`; `size=100x100` → 400 code 3 "The requested size is invalid…" — live test, [icons](https://thumbnails.roblox.com/v1/games/icons) (2026-12-10 14:03:28–14:04:01).
- Sample item: `{'targetId': 66654135, 'state': 'Completed', 'imageUrl': 'https://tr.rbxcdn.com/180DAY-3ac5af325970a745b0156a5358174169/150/150/Image/Png/noFilter', 'version': 'TN3'}`; Webp 512 works (`.../512/512/Image/Webp/noFilter`) — live test (2026-12-10).
- Items are **not** returned in request order (the first returned was the 5th requested id) — live test (2026-12-10). Match by `targetId`.
- Other `state` values used by a maintained wrapper: `Completed, InReview, Pending, Error, Moderated, Blocked` — [ro.py `thumbnails.py`](https://raw.githubusercontent.com/ro-py/ro.py/main/roblox/thumbnails.py) (repo not archived, last push 2025-09-02; Tier 2).

### Inferences
- The `180DAY-` prefix in the CDN URL suggests the image URL is valid for a long time; cache the URL with the icon `version` and re-fetch only when a game's `updated` changes or every few days.
- Retry items whose state is `Pending` later; store a placeholder for `Blocked` / `Moderated` / `Error`.

### Gaps
- The `state` enum isn't in Roblox's spec (response schema is just "OK"); only `Completed` was seen live. "180DAY" lifetime is our reading of the URL, not documented.

## Server list: `games/v1/games/{placeId}/servers/{serverType}`

### Takeaway
Still public and unauthenticated today, but limited to **3 requests per 60 s** (v1 and v2 counted separately), `limit` must be 10, 25, 50 or 100, and a 429 carries `retry-after: 5`. The list is incomplete: for a 3,000-CCU game it ended after 4 pages with 271 unique servers holding 1,785 players (59% of `playing`). Roblox announced in Sept 2025 it was testing "Limiting the server list API to logged-in users only", so this endpoint is the most likely to disappear. Don't build CCU on it.

### Cited Findings
- `limit=200` → 400 `{"errors":[{"code":0,"message":"Allowed values: 10, 25, 50, 100","field":"limit"}]}`; `limit=30` → same 400 — live test, [servers](https://games.roblox.com/v1/games/920587237/servers/Public?limit=30) (2026-12-10 14:07:06, 14:09:39).
- 429 response headers: `'x-ratelimit-limit': '3, 3;w=60', 'x-ratelimit-remaining': '0', 'x-ratelimit-reset': '46', 'retry-after': '5', 'x-retry-after-coverage': '/v1/games/{placeId}/servers/{serverType}/'`; body `{"errors":[{"code":0,"message":""}]}`. The 4th request in a window was refused even for a different placeId — live test (2026-12-10 14:06:06, 14:07:16, 14:09:47). So the bucket is per path template, not per place.
- `/v2/games/{placeId}/servers/Public` and `/v1/public-server-browser-service/games/{placeId}/servers/Public` both work unauthenticated and returned 200 inside a window where v1 was exhausted; v2 shows its own `'3, 3;w=60'` — live test (2026-12-10 14:08:24–14:12:51).
- Spec: v1 params `serverType` enum [0, 1] (path; `Public` and `0` both work live), `sortOrder` enum [1, 2], `limit` int32, `cursor`, `excludeFullGames` (default false); v2 replaces `sortOrder` with `orderBy` enum [0, 1, 2, 3, 4] (meanings not given). Response `GameServerResponsePageResponse {previousPageCursor, nextPageCursor, data[]}`, item fields `id (uuid), maxPlayers, playing, playerTokens, players, fps, ping, languageMatchCount, pingSignalLevel, friendCount, name, vipServerId, accessCode, owner` — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json) (local copy 2026-11-10).
- Live item today: `{"id": "1c0d0e48-…", "maxPlayers": 35, "playing": 34, "playerTokens": [], "players": [], "fps": 59.837795, "ping": 71}` — only 7 keys are returned unauthenticated — live test (2026-12-10 14:08:31).
- `sortOrder=Asc` returned servers with 1 player each; `Desc` and `2` returned 35/35 (full) servers; `excludeFullGames=true` with Desc returned 34/35 servers — live test (2026-12-10). So `Asc`=1, `Desc`=2, and the default is Desc.
- Cursor is base64 JSON starting `{"startIndex":100,"discriminator":"placeId:920587237serverType:…`, about 200 characters; `previousPageCursor` was null on page 1 — live test (2026-12-10).
- Completeness test, "Mallard Creek" (universe 10776925441, place 105508668336133, `maxPlayers` 12): `games/v1/games` said `playing` 3008 before, 3025 after; the server list (limit=100, default order, 21 s between pages) ended after 4 pages / 343 entries with only **271 unique** server ids (page 2 had 52 new of 100), summing **1,785 players** — live test (2026-12-10 14:15–14:16). Single run.
- Roblox's Sept 2025 announcement: "Over the next few months, we will be testing some changes to the server list page: Limiting the number of servers a user can browse on the server list page Limiting the server list API to logged-in users only Providing additional ways to sort and filter servers These changes will impact both the server list UI as well as the underlying API for fetching the servers: games.roblox.com/v1/games/{placeId}/servers/Public." — [[Test] Updates to Server List Page, DevForum](https://devforum.roblox.com/t/test-updates-to-server-list-page/3966648) (2025-09-29, posted in the Announcements category, id 36, signed "Roblox User Team"; the author's JSON shows no Roblox Staff title, so role is unverified by badge; the topic is now closed). No staff follow-up was found among its 67 posts.
- June 2025: a user reported the website showing only part of a game's servers ("only showing 32 servers which hold 10 players max", for a game with over 6.4k players); a staff reply said "due to privacy reasons we don't show all users in each server. The Server List isn't meant to be used for finding specific individuals." — [DevForum 3674182](https://devforum.roblox.com/t/roblox-limiting-how-many-servers-a-user-can-scroll-through-on-a-games-page/3674182) (2025-06-02, reply by skpm_plz with `user_title` "Roblox Staff"). The user report is Tier 4.

### Inferences
- At 3 requests/min with 100 servers per page, a 400k-CCU game (~11,400 servers of 35) would need ~114 pages ≈ 38 minutes per full scan, and the list is cut short anyway. Use the server list only for small spot-checks (fps/ping/fill ratio of top servers), never for totals.
- `games/v1/games` `playing` covers the whole universe (all places, private servers); the server list is one place's public servers, cut and shifting while paged. The 59% gap mixes those effects with the browse limit; we can't separate them from one run.
- Duplicates across pages mean the order changes while paging; dedupe by `id`.

### Gaps
- How deep cursors go before the list is cut for huge games (the "browse limit") wasn't measured; at 3/min it would take hours. Couldn't confirm when, or whether, the "logged-in only" change will ship; it hasn't for this endpoint as of 2026-12-10.
- Meanings of v2 `orderBy` 0–4 are not in the spec and weren't tested.

## Search: `search-api/omni-search`

### Takeaway
Works without a sessionId (sessionId is optional here, unlike explore), pages via `nextPageToken` (base64 `{"start":40,"count":40,"endOfPage":false}`), 40 games per page, and went 12 pages (~454 results for "obby") without ending. Its limit is **4 requests per second**.

### Cited Findings
- No `sessionId` → 200 with keys `['searchResults', 'nextPageToken', 'filteredSearchQuery', 'vertical', 'sorts', 'paginationMethod', 'sdui']` — live test, [omni-search](https://apis.roblox.com/search-api/omni-search?searchQuery=obby&pageType=all) (2026-12-10 14:10:47).
- 12 pages for "obby" with one sessionId: 40 items per page except page 8 (14); token offsets 40, 80, … 414; `nextPageToken` still present after page 12 — live test (2026-12-10 14:10:50–14:11:31).
- Token decodes to `{"start":40,"count":40,"endOfPage":false}`; `paginationMethod: Scroll`; `vertical: Game` — live test (2026-12-10 14:11:46).
- `pageType=games` also returned 200 with 40 items — live test (2026-12-10 14:11:49).
- Item fields: `ageRecommendationDisplayName, canonicalUrlPath, contentId, contentMaturity, contentType, creatorHasVerifiedBadge, creatorId, creatorName, defaultLayoutData, description, emphasis, isSponsored, minimumAge, name, nativeAdData, playerCount, primaryWideVideoAssetId, rootPlaceId, totalDownVotes, totalUpVotes, universeId` — live test (2026-12-10).
- `'x-ratelimit-limit': '4, 4;w=1', 'x-ratelimit-remaining': '3'` — live test (2026-12-10).
- Community description of the move: "Search api has moved to this endpoint; https://apis.roblox.com/search-api/omni-search?searchQuery=KEYWORD&sessionId=SESSIONID The session id is a guid likely for analytic purposes." — [DevForum 3483783](https://devforum.roblox.com/t/robloxs-games-api/3483783) (2025-02-17, community, Tier 4). Not in Roblox's OpenAPI document (no `omni`/`explore` paths found in it).

### Inferences
- Reuse one sessionId per query's pagination (the token itself carries no session, so a new UUID per query is fine). Search gives a long tail beyond explore's ~900 universes: many seed words × several pages each.
- `contents` can include non-game groups for some queries (`contentGroupType`); filter to `contentType == "Game"`.

### Gaps
- The maximum depth per query wasn't reached (stopped at 12 pages to be polite). Other `pageType` values weren't enumerated. Undocumented endpoint: no stability promise.

## Explore sorts: other sortIds, paging, device/country/age

### Takeaway
`get-sorts` **does** paginate the list of sorts: `nextSortsPageToken` → `&sortsPageToken=<token>` gives 5 pages, 28 sorts, about 904 unique universes from one sweep with default filters (vs 5 sorts on page 1). Within a sort there is no paging (each holds ≤ ~100 games). `get-sort-content` requires `sessionId`.

### Cited Findings
- Page 1 keys `['header', 'sorts', 'nextSortsPageToken']`; token decodes as `{"start":6,"count":6,"session_id":"…","page_config_name":"with_alpha_location_filter_all"}`; `sortsPageToken` advances it (pages 2–5) — live test, [get-sorts](https://apis.roblox.com/explore-api/v1/get-sorts) (2026-12-10 14:04:27–14:05:35).
- All 28 sorts seen (sortId, games): filters_v5 (filters), top-trending 96, up-and-coming 95, top-playing-now 95, fun-with-friends 88, top-revisited 91, top-earning 91, top-paid-access 74, top-rated 98, most-popular 97, music-top-100 (contentType Songs, 0 games), trending-music-experiences 18, trending-in-rpg 26, trending-in-sports-and-racing 30, trending-in-shooter 33, trending-in-action 50, trending-in-adventure 28, trending-in-entertainment 26, trending-in-obby-and-platformer 28, trending-in-party-and-casual 29, trending-in-puzzle 29, trending-in-roleplay-and-avatar-sim 29, trending-in-shopping 30, trending-in-simulation 100, trending-in-strategy 29, trending-in-survival 43, more-when-you-subscribe 94, learning-and-explore 58; all `gameSetTypeId` 23 — live test (2026-12-10 14:05:20–14:05:35). 904 unique universes.
- `get-sort-content` without `sessionId` → 400 `'errors': {'sessionId': ['The SessionId field is required.']}` — live test (2026-12-10 14:04:39).
- `get-sort-content&sortId=top-earning` works and returns `'appliedFilters': 'device=computer,age=all,country=us'` — live test (2026-12-10 14:04:43). So the server's defaults are computer / all ages / US, and an `age` dimension exists.
- `get-sort-content&sortId=trending-in-rpg` returned 27 games (26 in the get-sorts embed) and no page token — live test (2026-12-10 14:11:53).
- `&age=13` on top-playing-now returned 95 games and no `appliedFilters` key — live test (2026-12-10 14:05:39). Not shown to change content.
- Filters sort: `device_filter_v1` 8 options (`all, low_end_phone, high_end_phone, low_end_tablet, high_end_tablet, computer, console, vr`), `country_filter_v3` 251 options — live test (2026-12-10), matching our earlier probe.
- Community request (Nov 2025) for paging within get-sort-content because "only 100 experiences are displayed on each category" — [DevForum 4040481](https://devforum.roblox.com/t/api-feature-that-allows-for-infinite-scrolling-on-front-page-pagination-for-apisrobloxcomexplore-apiv1get-sort-content/4040481) (2025-11-02, no replies; Tier 4).

### Inferences
- A full explore sweep is 5 `get-sorts` calls per (device, country) combination. Our earlier 20 countries × 4 devices sweep only read page 1; paging sorts will add the genre and earning/rated sorts and likely many more universes per combination.
- Today's single comparison did NOT show device/country changing top-playing-now: jp/computer and the default (no params) gave the same top 5 (Steal An Egg, Adopt Me!, Brookhaven RP, Blox Fruits, Murder Mystery 2) and 95 games each. Our earlier 20-country × 4-device sweep did keep adding universes (~30-60 per country), so the long tail differs even if the head doesn't.

### Gaps
- Valid `age` values and its parameter name weren't found (the `age=13` test was inconclusive). Whether `sortsPageToken` pages vary by country/device wasn't tested. Whether device/country change the head of a sort needs more than one comparison.

## Rate limits, User-Agent, terms, and bans

### Takeaway
Roblox documents rate-limit headers and 429 handling only for Open Cloud; the legacy web APIs now send the same headers. No published User-Agent rule was found. The Terms of Use (effective 2026-11-01) forbid harvesting data "for any purpose" and exceeding "any API rate, call, or other usage limits", so politeness is also a terms matter. No evidence of documented IP bans was found.

### Cited Findings
- "We strive to be as transparent as possible about rate limits, but additional, undocumented limits may apply, including for DDoS protection and service stability. Always ensure your application handles HTTP 429 rate limit responses." — [Rate limits, Creator Docs](https://create.roblox.com/docs/cloud/reference/rate-limits) (local clone 2026-11-10).
- "When rate limited, check the `retry-after` response header as a guideline for when to retry. If there is no `retry-after` response header present, implement an exponential backoff retry strategy." — same page.
- "Legacy APIs use cookie-based authentication, can incorporate breaking changes without notice, and have minimal stability guarantees. We don't recommend them for production applications." — [Cloud API reference index](https://create.roblox.com/docs/cloud) (local clone 2026-11-10).
- Creator Terms §4.3: "You will not … access or use the APIs in any way that: is not in accordance with the applicable Documentation; … or exceeds any API rate, call, or other usage limits we set in our sole discretion or that we believe constitutes excessive or abusive usage." — [Roblox Terms of Use](https://en.help.roblox.com/hc/en-us/articles/115004647846-Roblox-Terms-of-Use) ("Effective Date: November 1, 2026"; read 2026-12-10 via curl).
- User Terms §9.2: "access the Services using any means (for example, through data mining, robots, crawlers, scrapers or other automated data gathering and extraction tools) in connection with the training, development, or use of machine learning models or AI; harvest any Content or data on the Services for any purpose including in connection with the training, development, or use of machine learning models or AI;" — same page. The "harvest … for any purpose" clause reads broadly; the ToS also says Roblox APIs are covered by the Creator Terms.
- The 2025 server-list announcement is the only Roblox statement found that names an unauthenticated endpoint used for counts — [DevForum 3966648](https://devforum.roblox.com/t/test-updates-to-server-list-page/3966648) (2025-09-29). A user in it described scrapers using "multiple proxies using this API" for place player counts (post #33, Tier 4).
- Community reports of sudden undocumented 429s (in-game `GetRankInGroup`, July 2026), not web-API polling — [DevForum 4721029](https://devforum.roblox.com/t/http-request-ratelimit-changed-wo-notice/4721029) (Tier 4).

### Inferences
- Polite poller rules from the above: one IP, no proxies (proxy rotation is what the server-list thread calls out); read `x-ratelimit-remaining` and pause until `x-ratelimit-reset` when it hits 0; on 429 honour `retry-after`, else back off exponentially from 30–60 s; ≤ 1 request/s per host; identify with a plain non-personal User-Agent; cache icons and static game fields; poll `games/v1/games` (50 ids) for CCU rather than the server list.
- Whether a public CCU tracker counts as "harvesting" under §9.2 is a legal reading for the owner, not something this research can settle. Flag it.

### Gaps
- No Roblox statement on User-Agent requirements for web APIs was found. No Roblox statement, and no credible report, of IP bans for read-only polling was found (searches turned up none); "none found" is not "none happen".

## Deprecations (2024–2026) and Open Cloud alternatives

### Takeaway
`games/v1/games/list` and `games/v1/games/sorts` now return **404**. Discovery moved to the undocumented `explore-api` and `search-api/omni-search`. `games/v1/games/multiget-place-details` needs a login (401). Open Cloud has no player-count field, so it isn't a better route for CCU.

### Cited Findings
- `/v1/games/list?...` → 404 `{"errors":[{"code":0,"message":""}]}`; `/v1/games/sorts` → 404 same body — live test, [games/list](https://games.roblox.com/v1/games/list), [games/sorts](https://games.roblox.com/v1/games/sorts) (2026-12-10 14:04:50–14:04:54).
- `/v1/games/multiget-place-details?placeIds=920587237` → 401 `{"code":9002,…"message":"Authentication token is missing"}` — live test (2026-12-10 14:04:58).
- `/v1/games/recommendations/game/383310974?MaxRows=6` → 200 but `{"games":[],"nextPaginationKey":null}` (empty unauthenticated) — live test (2026-12-10 14:05:05).
- Community: "Explore (discovery) api has moved to this endpoint: https://apis.roblox.com/explore-api/v1/get-sorts?sessionId=SESSIONID&device=computer&country=all" — [DevForum 3483783](https://devforum.roblox.com/t/robloxs-games-api/3483783) (2025-02-17, Tier 4). The old per-host `/docs` Swagger pages were replaced by the Creator Hub legacy reference, per the same thread (Tier 4).
- Open Cloud `GET /cloud/v2/universes/{universe_id}` needs an API key or OAuth (`security [{'roblox-api-key': []}, {'roblox-oauth2': []}]`, 100/min per key owner) and its `Universe` has no player-count field (`path, createTime, updateTime, displayName, description, user, group, visibility, …, rootPlace`) — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json) (local copy 2026-11-10). No `concurrent` field exists anywhere in the spec (grep).
- Legacy endpoints that accept an API key "have the same beta stability guarantees as the Open Cloud APIs" — Creator Docs include `cloud/legacy-note.md` (local clone 2026-11-10). The games/votes/servers endpoints list only cookie auth (`roblox-legacy-cookie`) or none.

### Inferences
- The public data a CCU tracker needs (playing, visits, votes, favorites, icons, discovery) exists only on cookie-class legacy/undocumented endpoints, with no stability guarantee. Plan for breakage: shape checks plus alerts.

### Gaps
- No official 2024–2026 deprecation post for `games/list` or `games/sorts` was found (the "Official List of Deprecated Web Endpoints" thread snippets don't name them); the 404s are the evidence.

## Response-shape change detection

### Takeaway
Check a small set of fields that every consumer depends on, per endpoint, and alert (don't crash) if they vanish or change type. The spec marks `games/v1/games` and the votes/favorites single endpoints `EXPERIMENTAL`, the thumbnails endpoints `STABLE`, and explore/search aren't in the spec at all.

### Cited Findings
- Stability tags in the spec: `/v1/games` EXPERIMENTAL; `/v1/games/{universeId}/favorites/count` EXPERIMENTAL; `/v1/games/{universeId}/votes` EXPERIMENTAL; `/v1/games/votes` untagged; thumbnails `/v1/games/icons` STABLE; servers v1/v2 untagged — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json) (local copy 2026-11-10).
- `games/v1/games` supports `fields=` ("Optional comma-separated list of field names to include in the response. When omitted, all fields are returned."); live `fields=id,playing,visits` returned `id, rootPlaceId, playing, visits, isContentRestricted` (two extra fields always included) — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json); live test (2026-12-10 14:04:04).
- `games/v1/games` errors: "8: The universe IDs specified are invalid. 9: Too many universe IDs were requested." and 429 "4: Too many requests have been made." — [OpenAPI](https://create.roblox.com/docs/cloud/openapi.json).
- Explore game item keys today: `ageRecommendationDisplayName, contentMaturity, genreL1, isSponsored, minimumAge, name, nativeAdData, playerCount, rootPlaceId, totalDownVotes, totalUpVotes, universeId` (`ageRecommendationDisplayName`, `contentMaturity`, `nativeAdData` are new since our earlier probe's list) — live test (2026-12-10 14:03:06).
- The server list already lost data: `playerTokens` and `players` are present but empty — live test (2026-12-10); spec still lists them.

### Inferences
- Suggested checks: explore → `sorts[].sortId`, `sorts[].games[].{universeId:int, playerCount:int}`, `nextSortsPageToken`; omni-search → `searchResults[].contents[].{universeId, playerCount}`, `nextPageToken`; games → `data[].{id, playing:int, visits:int, maxPlayers, updated}`; votes → `data[].{id, upVotes, downVotes}`; icons → `data[].{targetId, state, imageUrl}`; also alert if `x-ratelimit-limit` changes or a known sortId disappears. Use `fields=id,playing,visits,maxPlayers,updated,favoritedCount,name,creator,genre_l1` to cut payload.
- Treat new fields as harmless; treat missing or retyped key fields, a 404 on a known path, or a 401 on a public path as an alert.

### Gaps
- No Roblox changelog for explore-api or omni-search exists to watch; detection has to be from responses.
