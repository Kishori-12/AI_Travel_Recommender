"""
models/trending.py
Trending This Week — aggregates Firestore signals:
  - interactions  (clicks / page views)   weight: 1.0 per event
  - ratings       (explicit 1-5 stars)    weight: rating value
  - wishlist      (saves this week)       weight: 2.0 per save

All signals are filtered to the last 7 days, then normalized and combined.

Entry point:
    get_trending_destinations(top_n=6) → list of destination dicts
"""

from datetime import datetime, timedelta, timezone
from collections import defaultdict
from utils.score_utils import minmax_normalize, weighted_combine, rank_by_score

WEEK_AGO     = datetime.now(timezone.utc) - timedelta(days=7)
ALL_DEST_IDS = list(range(1, 11))

# Signal weights
W_CLICKS   = 1.0
W_RATINGS  = 1.5
W_WISHLIST = 2.0


# ── Signal collectors ─────────────────────────────────────────────────────────
def _collect_click_scores() -> dict:
    """Count interactions (views/clicks) per destination in last 7 days."""
    from firebase_config import db
    counts = defaultdict(float)
    try:
        for doc in db.collection("interactions").stream():
            d   = doc.to_dict()
            did = int(d.get("destination_id", 0))
            ts  = d.get("timestamp")
            if not did:
                continue
            # Handle both datetime and Firestore DatetimeWithNanoseconds
            if ts:
                if hasattr(ts, "tzinfo") and ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts >= WEEK_AGO:
                    counts[did] += W_CLICKS
    except Exception:
        pass
    return dict(counts)


def _collect_rating_scores() -> dict:
    """Sum ratings per destination in last 7 days."""
    from firebase_config import db
    scores = defaultdict(float)
    try:
        for doc in db.collection("ratings").stream():
            d    = doc.to_dict()
            did  = int(d.get("destination_id", 0))
            rate = float(d.get("rating", 0))
            ts   = d.get("rated_at")
            if not did or not rate:
                continue
            if ts:
                if hasattr(ts, "tzinfo") and ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts >= WEEK_AGO:
                    scores[did] += rate * W_RATINGS
    except Exception:
        pass
    return dict(scores)


def _collect_wishlist_scores() -> dict:
    """Count wishlist saves per destination in last 7 days."""
    from firebase_config import db
    counts = defaultdict(float)
    try:
        for doc in db.collection("wishlist").stream():
            d   = doc.to_dict()
            did = int(d.get("destination_id", 0))
            ts  = d.get("added_at")
            if not did:
                continue
            if ts:
                if hasattr(ts, "tzinfo") and ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts >= WEEK_AGO:
                    counts[did] += W_WISHLIST
    except Exception:
        pass
    return dict(counts)


# ── Fallback: use popularity when no weekly signals exist ─────────────────────
def _popularity_fallback() -> dict:
    """Returns popularity-based scores as fallback."""
    try:
        from models.destination import get_all_destinations
        return {d["id"]: d.get("popularity", 0) for d in get_all_destinations()}
    except Exception:
        return {did: 3.0 for did in ALL_DEST_IDS}


# ── Public API ────────────────────────────────────────────────────────────────
def get_trending_destinations(top_n: int = 6) -> list:
    """
    Aggregates click, rating, and wishlist signals from the last 7 days.
    Normalizes each signal to [0,1] then combines with weights.

    Trending score = norm(clicks) + norm(ratings) + norm(wishlist)

    Returns:
        List of destination dicts sorted by trending score, with
        '_trending_score' and '_trend_signals' keys added.
    """
    # ── Collect signals ───────────────────────────────────────────────────────
    click_scores   = _collect_click_scores()
    rating_scores  = _collect_rating_scores()
    wishlist_scores = _collect_wishlist_scores()

    total_signals = sum(len(s) for s in [click_scores, rating_scores, wishlist_scores])

    # ── Fallback if no weekly data ────────────────────────────────────────────
    if total_signals == 0:
        fallback = _popularity_fallback()
        norm_fb  = minmax_normalize(fallback)
        ranked   = rank_by_score(norm_fb, top_n=top_n)
        return _build_result(ranked, norm_fb, {}, {}, {}, fallback=True)

    # ── Normalize each signal independently ───────────────────────────────────
    # Fill missing dest_ids with 0 before normalizing
    all_ids = ALL_DEST_IDS
    click_full   = {did: click_scores.get(did, 0.0)   for did in all_ids}
    rating_full  = {did: rating_scores.get(did, 0.0)  for did in all_ids}
    wish_full    = {did: wishlist_scores.get(did, 0.0) for did in all_ids}

    norm_clicks  = minmax_normalize(click_full)
    norm_ratings = minmax_normalize(rating_full)
    norm_wish    = minmax_normalize(wish_full)

    # ── Combine: equal weight across 3 signals ────────────────────────────────
    combined = weighted_combine([
        (norm_clicks,  1.0),
        (norm_ratings, 1.0),
        (norm_wish,    1.0),
    ])
    norm_combined = minmax_normalize(combined)

    ranked = rank_by_score(norm_combined, top_n=top_n)
    return _build_result(ranked, norm_combined, click_full, rating_full, wish_full)


def _build_result(ranked_ids, scores, clicks, ratings, wishlist, fallback=False) -> list:
    """Fetch destination dicts and attach trending metadata."""
    try:
        from models.destination import get_all_destinations
        dest_map = {d["id"]: d for d in get_all_destinations()}
    except Exception:
        dest_map = {}

    results = []
    for did in ranked_ids:
        dest = dest_map.get(did)
        if not dest:
            continue
        dest = dict(dest)
        dest["_trending_score"]   = round(scores.get(did, 0), 4)
        dest["_trend_signals"]    = {
            "clicks":   int(clicks.get(did, 0)),
            "ratings":  round(ratings.get(did, 0), 1),
            "wishlist": int(wishlist.get(did, 0)),
        }
        dest["_is_fallback"] = fallback
        results.append(dest)
    return results
