"""Response-shape checks.

Each check returns normalised data and reports problems instead of passing
garbage on. A broken top level (e.g. no ``data`` list) raises ShapeError so
nothing is stored; single malformed items are skipped and reported. Reports
go to a queue that the tracker turns into GUI alerts.
"""

from __future__ import annotations

import logging
import queue

log = logging.getLogger("shapes")

problems: "queue.Queue[tuple[str, str]]" = queue.Queue()


def report(endpoint: str, problem: str) -> None:
    log.warning("response shape changed on %s: %s", endpoint, problem)
    problems.put((endpoint, problem))


def _shape_error(endpoint: str, problem: str):
    from .api import ShapeError  # local import to avoid a cycle
    report(endpoint, problem)
    return ShapeError(endpoint, problem)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _game_item(item, endpoint: str, fail) -> dict | None:
    if not isinstance(item, dict):
        fail(endpoint, "game item is not an object")
        return None
    uid = item.get("universeId")
    if not _is_int(uid):
        fail(endpoint, "game item without integer universeId")
        return None
    pc = item.get("playerCount")
    return {
        "universe_id": uid,
        "root_place_id": item.get("rootPlaceId") if _is_int(item.get("rootPlaceId")) else None,
        "name": item.get("name") if isinstance(item.get("name"), str) else None,
        "playing": pc if _is_int(pc) else None,
        "up_votes": item.get("totalUpVotes") if _is_int(item.get("totalUpVotes")) else None,
        "down_votes": item.get("totalDownVotes") if _is_int(item.get("totalDownVotes")) else None,
        "sponsored": bool(item.get("isSponsored")),
    }


def check_explore(data, fail) -> dict:
    ep = "explore"
    if not isinstance(data, dict) or not isinstance(data.get("sorts"), list):
        raise _shape_error(ep, "no 'sorts' list in get-sorts response")
    out = {"sorts": [], "next_token": data.get("nextSortsPageToken") or None,
           "countries": [], "devices": []}
    game_sorts = 0
    for sort in data["sorts"]:
        if not isinstance(sort, dict):
            continue
        if sort.get("contentType") == "Filters" and isinstance(sort.get("filters"), list):
            for f in sort["filters"]:
                if not isinstance(f, dict) or not isinstance(f.get("filterOptions"), list):
                    continue
                ids = [o.get("optionId") for o in f["filterOptions"]
                       if isinstance(o, dict) and isinstance(o.get("optionId"), str)]
                if f.get("filterType") == "country":
                    out["countries"] = ids
                elif f.get("filterType") == "device":
                    out["devices"] = ids
            continue
        games = sort.get("games")
        if sort.get("contentType") != "Games" or not isinstance(games, list):
            continue
        game_sorts += 1
        items = [g for g in (_game_item(i, ep, fail) for i in games) if g]
        out["sorts"].append({"sort_id": str(sort.get("sortId") or sort.get("id") or "?"),
                             "games": items})
    if data["sorts"] and game_sorts == 0 and not out["next_token"]:
        fail(ep, "get-sorts returned sorts but none with contentType 'Games'")
    return out


def check_search(data, fail) -> dict:
    ep = "search"
    if not isinstance(data, dict) or not isinstance(data.get("searchResults"), list):
        raise _shape_error(ep, "no 'searchResults' list in omni-search response")
    items = []
    for group in data["searchResults"]:
        if not isinstance(group, dict):
            continue
        if group.get("contentGroupType") not in (None, "Game"):
            continue
        contents = group.get("contents")
        if not isinstance(contents, list):
            continue
        for c in contents:
            if isinstance(c, dict) and c.get("contentType") not in (None, "Game"):
                continue
            g = _game_item(c, ep, fail)
            if g:
                items.append(g)
    return {"games": items, "next_token": data.get("nextPageToken") or None}


GAME_REQUIRED = {"id": int, "playing": int, "visits": int}


def check_games(data, fail) -> list[dict]:
    ep = "games"
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise _shape_error(ep, "no 'data' list in games response")
    out = []
    for item in data["data"]:
        if not isinstance(item, dict):
            fail(ep, "games item is not an object")
            continue
        bad = [k for k in GAME_REQUIRED if not _is_int(item.get(k))]
        # 'playing' can legitimately be null for unplayable games: treat as 0.
        if bad == ["playing"] and item.get("playing") is None:
            item = dict(item, playing=0)
            bad = []
        if bad:
            fail(ep, f"games item missing/non-integer field(s): {', '.join(bad)}")
            continue
        creator = item.get("creator") if isinstance(item.get("creator"), dict) else {}
        out.append({
            "universe_id": item["id"],
            "root_place_id": item.get("rootPlaceId") if _is_int(item.get("rootPlaceId")) else None,
            "name": item.get("name"),
            "description": item.get("description") if "description" in item else None,
            "has_description": "description" in item,
            "playing": item["playing"],
            "visits": item["visits"],
            "max_players": item.get("maxPlayers") if _is_int(item.get("maxPlayers")) else None,
            "created": item.get("created"),
            "updated": item.get("updated"),
            "favorites": item.get("favoritedCount") if _is_int(item.get("favoritedCount")) else None,
            "creator_name": creator.get("name"),
            "creator_type": creator.get("type"),
            "creator_id": creator.get("id") if _is_int(creator.get("id")) else None,
            "genre": item.get("genre"),
            "genre_l1": item.get("genre_l1"),
            "genre_l2": item.get("genre_l2"),
        })
    return out


def check_votes(data, fail) -> list[dict]:
    ep = "votes"
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise _shape_error(ep, "no 'data' list in votes response")
    out = []
    for item in data["data"]:
        if isinstance(item, dict) and all(_is_int(item.get(k)) for k in ("id", "upVotes", "downVotes")):
            out.append({"universe_id": item["id"], "up": item["upVotes"], "down": item["downVotes"]})
        else:
            fail(ep, "votes item missing id/upVotes/downVotes")
    return out


def check_icons(data, fail) -> list[dict]:
    ep = "icons"
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise _shape_error(ep, "no 'data' list in icons response")
    out = []
    for item in data["data"]:
        if isinstance(item, dict) and _is_int(item.get("targetId")):
            out.append({"universe_id": item["targetId"], "state": item.get("state"),
                        "url": item.get("imageUrl")})
        else:
            fail(ep, "icon item missing targetId")
    return out


def check_servers(data, fail) -> dict:
    ep = "servers"
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise _shape_error(ep, "no 'data' list in server list response")
    servers = []
    for s in data["data"]:
        if not isinstance(s, dict) or not _is_int(s.get("playing")) or not _is_int(s.get("maxPlayers")):
            fail(ep, "server item missing playing/maxPlayers")
            continue
        servers.append({
            "id": s.get("id"),
            "playing": s["playing"],
            "max": s["maxPlayers"],
            "fps": s.get("fps") if isinstance(s.get("fps"), (int, float)) else None,
            "ping": s.get("ping") if isinstance(s.get("ping"), (int, float)) else None,
        })
    return {"servers": servers, "next_cursor": data.get("nextPageCursor") or None}
