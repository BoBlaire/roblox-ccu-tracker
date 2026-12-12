"""Weight fitting from the research's labelled games.

Two small logistic models (bot and AFK) over the signals' confidence-weighted
scores. Weights are fitted by gradient descent on a weighted log-loss with a
pull toward the prior (default) weights, so a handful of labels nudges the
weights instead of overturning them. Labels are weighted by source tier,
confidence and age (half-life from config), and cut when a rebuttal exists.

This is a transparent fit of about ten numbers for personal use, not a
trained model on harvested data (the owner's decision, 2026-12-10).
"""

from __future__ import annotations

import json
import math
import time

from .. import db
from .base import capped_bot_score, sigmoid

TIER_WEIGHT = {1: 1.0, 2: 0.8, 3: 0.5, 4: 0.25, 5: 0.0}
CONF_WEIGHT = {"high": 1.0, "medium": 0.6, "low": 0.3}


def evidence_weight(tier, confidence, source_date, rebuttal, half_life_days: float, now=None) -> float:
    now = now or time.time()
    w = TIER_WEIGHT.get(int(tier) if tier else 4, 0.25) * CONF_WEIGHT.get(confidence or "low", 0.3)
    if source_date:
        try:
            age_days = (now - time.mktime(time.strptime(source_date[:10], "%Y-%m-%d"))) / 86400
            w *= 0.5 ** (max(0.0, age_days) / half_life_days)
        except ValueError:
            pass
    if rebuttal:
        w *= 0.3
    return w


def game_labels(conn, half_life_days: float, now=None) -> dict[int, dict]:
    """Combine every evidence row per game into bot and AFK labels with weights."""
    acc: dict[int, dict] = {}
    for r in conn.execute(
            "SELECT universe_id, game_name, kind, source_tier, confidence, source_date, rebuttal "
            "FROM research_evidence WHERE universe_id IS NOT NULL AND kind IN "
            "('botted_game', 'real_game', 'afk_heavy_game')"):
        a = acc.setdefault(r["universe_id"], {"name": r["game_name"], "botted": 0.0, "real": 0.0, "afk": 0.0})
        w = evidence_weight(r["source_tier"], r["confidence"], r["source_date"], r["rebuttal"],
                            half_life_days, now)
        a[{"botted_game": "botted", "real_game": "real", "afk_heavy_game": "afk"}[r["kind"]]] += w
    out = {}
    for uid, a in acc.items():
        bot = real = afk = None
        if a["botted"] > 1.5 * a["real"] and a["botted"] >= 0.05:
            bot = 1
        elif a["real"] > 1.5 * a["botted"] and a["real"] >= 0.05:
            bot = 0
        if a["afk"] >= 0.05:
            afk = 1
        elif bot == 0:
            afk = 0
        label = ("botted" if bot == 1 else "real" if bot == 0 else
                 "afk" if afk == 1 else "mixed")
        if afk == 1 and bot is None:
            label = "afk"
        out[uid] = {"name": a["name"], "y_bot": bot, "y_afk": afk, "label": label,
                    "w_bot": min(1.0, abs(a["botted"] - a["real"])) if bot is not None else 0.0,
                    "w_afk": min(1.0, max(a["afk"], a["real"] * 0.5)) if afk is not None else 0.0,
                    "raw": {k: round(v, 3) for k, v in a.items() if k != "name"}}
    apply_current_labels(conn, out, half_life_days, now)
    return out


# label -> (y_bot, y_afk). Mixed games teach nothing; AFK-heavy games teach the AFK model
# only (their crowds can be alts as well as idle people).
CURRENT_Y = {"botted": (1, None), "real": (0, 0), "afk": (None, 1), "mixed": (None, None)}


def apply_current_labels(conn, out: dict, half_life_days: float, now=None) -> None:
    """A game's newest current label (labels_*.json) replaces the label combined from its
    evidence. Evidence describes a game's past (MM2's bot waves); the fit compares labels
    with the last few days of signals, so it needs what the game is like now. Weighted by
    confidence and age like evidence, so an old current label fades too."""
    newest: dict[int, object] = {}
    for r in conn.execute(
            "SELECT universe_id, game_name, label, confidence, source_date, notes FROM research_evidence "
            "WHERE kind = 'current_label' AND universe_id IS NOT NULL ORDER BY source_date, id"):
        newest[r["universe_id"]] = r
    for uid, r in newest.items():
        y_bot, y_afk = CURRENT_Y.get(r["label"], (None, None))
        w = evidence_weight(2, r["confidence"], r["source_date"], None, half_life_days, now)
        prev = out.get(uid, {})
        out[uid] = {"name": r["game_name"] or prev.get("name"), "y_bot": y_bot, "y_afk": y_afk,
                    "label": r["label"], "w_bot": w if y_bot is not None else 0.0,
                    "w_afk": w if y_afk is not None else 0.0,
                    "current": {"as_of": r["source_date"], "reason": r["notes"],
                                "evidence_label": prev.get("label")},
                    "raw": prev.get("raw", {})}


def fit_logistic(xs: list[dict], ys: list[int], ws: list[float], prior: dict, prior_intercept: float,
                 strength: float, iters: int = 3000, lr: float = 0.05) -> tuple[dict, float, dict]:
    """Weighted logistic regression with an L2 pull toward the prior weights.
    Returns (weights, intercept, metrics)."""
    names = sorted(prior)
    beta = {k: float(prior[k]) for k in names}
    b0 = float(prior_intercept)
    wsum = sum(ws) or 1.0

    def loss(beta, b0):
        total = 0.0
        for x, y, w in zip(xs, ys, ws):
            p = sigmoid(b0 + sum(beta[k] * x.get(k, 0.0) for k in names))
            p = min(max(p, 1e-9), 1 - 1e-9)
            total -= w * (y * math.log(p) + (1 - y) * math.log(1 - p))
        reg = strength * (sum((beta[k] - prior[k]) ** 2 for k in names) + (b0 - prior_intercept) ** 2)
        return total / wsum + reg / max(len(xs), 1)

    before = loss(beta, b0)
    if xs:
        for _ in range(iters):
            g = {k: 0.0 for k in names}
            g0 = 0.0
            for x, y, w in zip(xs, ys, ws):
                p = sigmoid(b0 + sum(beta[k] * x.get(k, 0.0) for k in names))
                err = (p - y) * w / wsum
                g0 += err
                for k in names:
                    g[k] += err * x.get(k, 0.0)
            n = max(len(xs), 1)
            for k in names:
                g[k] += 2 * strength * (beta[k] - prior[k]) / n
                beta[k] -= lr * g[k]
            g0 += 2 * strength * (b0 - prior_intercept) / n
            b0 -= lr * g0
    after = loss(beta, b0)
    return ({k: round(v, 4) for k, v in beta.items()}, round(b0, 4),
            {"loss_before": round(before, 4), "loss_after": round(after, 4), "n": len(xs)})


BOT_INTERCEPT = -3.0
AFK_INTERCEPT = -2.5


def prior_weights(signals) -> dict:
    return {"bot": {"intercept": BOT_INTERCEPT, "weights": {s.name: s.prior_bot for s in signals}},
            "afk": {"intercept": AFK_INTERCEPT, "weights": {s.name: s.prior_afk for s in signals}}}


def current_weights(conn, signals) -> dict:
    row = conn.execute("SELECT weights FROM calibration_runs ORDER BY ts DESC, id DESC LIMIT 1").fetchone()
    pri = prior_weights(signals)
    if not row:
        return pri
    w = json.loads(row[0])
    # New signal plugins start at their prior weight.
    for model in ("bot", "afk"):
        for k, v in pri[model]["weights"].items():
            w[model]["weights"].setdefault(k, v)
    return w


# --- the score-to-share curve (v6) ------------------------------------------------
# share = max * score^exponent. Starts at max_bot_fraction (config, 0.6) and 2.0, and is
# fitted only once MIN_STATED_SHARES games' current labels state a bot share. Games
# labelled real (with no stated share) join the fit as "mostly human" points, so the
# curve learns where human games sit. The starting curve itself counts as nine light
# points (PRIOR_POINT_WEIGHT each), so a few labels move it partway, not all the way.
# Tested on the server's scores 2026-12-11: fitting one game alone pushed the
# platform estimate from ~1% to 15-33%, hence the minimum.
MIN_STATED_SHARES = 3
REAL_LABEL_SHARE = 0.02
PRIOR_EXPONENT = 2.0
PRIOR_POINT_WEIGHT = 0.1
PRIOR_POINTS = [i / 10 for i in range(1, 10)]
MAX_RANGE = (0.05, 1.0)        # a perfect score can mean anything from 5% to 100% bots
EXPONENT_RANGE = (0.5, 4.0)


def share_curve(weights: dict, prior_max: float) -> tuple[float, float]:
    """(max, exponent) the scoring uses: the fitted curve if there is one, else the start."""
    s = weights.get("share") or {}
    if s.get("fitted"):
        return float(s["max"]), float(s["exponent"])
    return prior_max, PRIOR_EXPONENT


def share_points(conn, half_life_days: float, now=None) -> list[dict]:
    """One point per game from its newest current label: a stated share, or a real label."""
    newest: dict[int, object] = {}
    for r in conn.execute(
            "SELECT universe_id, game_name, label, confidence, source_date, bot_pct_low, bot_pct_high, "
            "typical_values FROM research_evidence WHERE kind = 'current_label' AND universe_id IS NOT NULL "
            "ORDER BY source_date, id"):
        newest[r["universe_id"]] = r
    out = []
    for uid, r in newest.items():
        extra = {}
        if r["typical_values"]:
            try:
                extra = json.loads(r["typical_values"]) or {}
            except ValueError:
                extra = {}
        if extra.get("bot_share") is not None:
            conf = extra.get("bot_share_confidence") or r["confidence"]
            out.append({"universe_id": uid, "name": r["game_name"], "share": float(extra["bot_share"]),
                        "low": r["bot_pct_low"] / 100 if r["bot_pct_low"] is not None else None,
                        "high": r["bot_pct_high"] / 100 if r["bot_pct_high"] is not None else None,
                        "stated": True, "confidence": conf, "as_of": r["source_date"],
                        "source": extra.get("bot_share_source"),
                        "weight": evidence_weight(2, conf, r["source_date"], None, half_life_days, now)})
        elif r["label"] == "real":
            out.append({"universe_id": uid, "name": r["game_name"], "share": REAL_LABEL_SHARE, "low": None,
                        "high": None, "stated": False, "confidence": r["confidence"], "as_of": r["source_date"],
                        "source": "labelled real",
                        "weight": evidence_weight(2, r["confidence"], r["source_date"], None, half_life_days, now)})
    return out


def fit_share_curve(points: list[dict], prior_max: float) -> dict:
    """Grid search for (max, exponent) on weighted squared error in log-odds, plus the
    starting curve's light points. Log-odds, because 2% vs 6% bots matters as much as
    90% vs 97%: most players are in low-scoring games. points need 'score', 'share',
    'weight', 'stated'."""
    pts = [p for p in points if p.get("score") is not None and p["weight"] > 0]
    n_stated = sum(1 for p in pts if p["stated"])
    out = {"max": prior_max, "exponent": PRIOR_EXPONENT, "fitted": False, "n_stated": n_stated,
           "n_points": len(pts), "min_stated": MIN_STATED_SHARES}
    if n_stated < MIN_STATED_SHARES:
        return out
    prior = [(s, prior_max * s ** PRIOR_EXPONENT, PRIOR_POINT_WEIGHT) for s in PRIOR_POINTS]
    data = prior + [(min(1.0, max(0.0, p["score"])), p["share"], p["weight"]) for p in pts]

    def lg(x):
        x = min(max(x, 0.005), 0.995)
        return math.log(x / (1 - x))

    data = [(s, lg(y), w) for s, y, w in data]

    def loss(a, k):
        return sum(w * (lg(a * s ** k) - y) ** 2 for s, y, w in data)

    best = None
    a = MAX_RANGE[0]
    while a <= MAX_RANGE[1] + 1e-9:
        k = EXPONENT_RANGE[0]
        while k <= EXPONENT_RANGE[1] + 1e-9:
            v = loss(a, k)
            if best is None or v < best[0]:
                best = (v, a, k)
            k += 0.05
        a += 0.01
    out.update({"max": round(best[1], 3), "exponent": round(best[2], 3), "fitted": True,
                "loss_before": round(loss(prior_max, PRIOR_EXPONENT), 5), "loss_after": round(best[0], 5)})
    return out


def bot_scores(conn, uids, model: dict, signals) -> dict[int, float]:
    """Each game's bot score under the given model, as the scoring job would compute it."""
    if not uids:
        return {}
    labels = {s.name: s.label for s in signals}
    vals: dict[int, dict] = {}
    q = ",".join("?" * len(uids))
    for uid, name, score, conf in conn.execute(
            f"SELECT universe_id, signal, score, confidence FROM signal_values WHERE universe_id IN ({q}) "
            f"AND score IS NOT NULL", list(uids)):
        vals.setdefault(uid, {})[name] = (score, conf or 0.0)
    out = {}
    for uid, v in vals.items():
        z = model["intercept"] + sum(model["weights"].get(n, 0.0) * s * c for n, (s, c) in v.items())
        out[uid] = capped_bot_score(sigmoid(z), v, labels)
    return out


def features(conn, uids) -> dict[int, dict]:
    out: dict[int, dict] = {u: {} for u in uids}
    if not uids:
        return out
    q = ",".join("?" * len(uids))
    for r in conn.execute(f"SELECT universe_id, signal, score, confidence FROM signal_values "
                          f"WHERE universe_id IN ({q})", list(uids)):
        out[r[0]][r[1]] = (r[2] or 0.0) * (r[3] or 0.0)
    return out


def run_calibration(conn, cfg, signals, trigger: str = "recalibrate") -> dict:
    sc = cfg.section("scoring")
    labels = game_labels(conn, float(sc["evidence_half_life_days"]))
    feats = features(conn, list(labels))
    pri = prior_weights(signals)
    result = {"bot": None, "afk": None}
    notes = []
    for model, ykey, wkey in (("bot", "y_bot", "w_bot"), ("afk", "y_afk", "w_afk")):
        rows = [(feats[u], lab[ykey], lab[wkey]) for u, lab in labels.items()
                if lab[ykey] is not None and feats.get(u) and lab[wkey] > 0]
        if len(rows) < 3 or len({y for _, y, _ in rows}) < 2:
            notes.append(f"{model}: {len(rows)} usable labelled games with signal data; kept the prior weights")
            result[model] = {"intercept": pri[model]["intercept"], "weights": pri[model]["weights"],
                             "metrics": {"n": len(rows), "fitted": False}}
            continue
        xs, ys, ws = zip(*rows)
        w, b0, metrics = fit_logistic(list(xs), list(ys), list(ws), pri[model]["weights"],
                                      pri[model]["intercept"], float(sc["prior_strength"]))
        metrics["fitted"] = True
        result[model] = {"intercept": b0, "weights": w, "metrics": metrics}
        notes.append(f"{model}: fitted on {len(rows)} labelled games")
    weights = {m: {"intercept": result[m]["intercept"], "weights": result[m]["weights"]} for m in result}
    # The curve is fitted on scores under the NEW bot weights, as the rescoring will see them.
    points = share_points(conn, float(sc["evidence_half_life_days"]))
    scores = bot_scores(conn, [p["universe_id"] for p in points], weights["bot"], signals)
    for p in points:
        p["score"] = scores.get(p["universe_id"])
    share = fit_share_curve(points, float(sc["max_bot_fraction"]))
    share["points"] = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()} for p in points]
    weights["share"] = share
    if share["fitted"]:
        notes.append(f"bot share curve: fitted on {share['n_stated']} stated shares and "
                     f"{share['n_points'] - share['n_stated']} real-labelled games: "
                     f"{share['max']:.0%} x score^{share['exponent']:g}")
    else:
        notes.append(f"bot share curve: {share['n_stated']} of {MIN_STATED_SHARES} stated shares needed; "
                     f"kept {float(sc['max_bot_fraction']):.0%} x score^{PRIOR_EXPONENT:g}")
    metrics = {m: result[m]["metrics"] for m in result}
    metrics["labels"] = {str(u): {k: v for k, v in lab.items() if k != "raw"} for u, lab in labels.items()}
    with db.tx(conn):
        conn.execute("INSERT INTO calibration_runs(ts, trigger, n_labels, weights, metrics, notes) "
                     "VALUES (?, ?, ?, ?, ?, ?)",
                     (db.now(), trigger, len(labels), json.dumps(weights), json.dumps(metrics), "; ".join(notes)))
    return {"weights": weights, "metrics": metrics, "notes": notes, "n_labels": len(labels)}
