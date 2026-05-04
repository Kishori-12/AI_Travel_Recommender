"""
realtime/realtime_scorer.py
============================
Real-time score adjuster for the hybrid recommendation pipeline.

Takes the base hybrid ML scores and adjusts them using three live signals:
  1. Flight price  → budget fit score
  2. Weather       → suitability score for user's climate preference
  3. Safety        → advisory score filtered by user's safety threshold

Final score formula
-------------------
  realtime_score = base_hybrid_score
                 × (1 + FLIGHT_BOOST  × flight_score)
                 × (1 + WEATHER_BOOST × weather_score)
                 × safety_multiplier

  safety_multiplier:
    score >= threshold  → 1.0  (no penalty)
    score <  threshold  → 0.0  (destination removed from results)

Weights (tunable via env vars)
-------------------------------
  FLIGHT_BOOST  = 0.30   (flight fit can boost score by up to 30%)
  WEATHER_BOOST = 0.25   (weather fit can boost score by up to 25%)

Plug-in point
-------------
  enrich_recommendations(results, user_context) is the single entry point.
  Pass it the output of hybrid_ml.get_recommendations() and a user_context dict.

Public API
----------
  enrich_recommendations(results, user_context) → list[dict]
  compute_realtime_scores(dest_ids, user_context) → dict[dest_id, dict]
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

# ── Weights ───────────────────────────────────────────────────────────────────
FLIGHT_BOOST  = float(os.environ.get("RT_FLIGHT_BOOST",  "0.30"))
WEATHER_BOOST = float(os.environ.get("RT_WEATHER_BOOST", "0.25"))

# Default safety threshold — destinations below this are excluded
DEFAULT_SAFETY_THRESHOLD = 0.60


def _default_travel_date() -> str:
    """Returns a travel date 30 days from today as YYYY-MM-DD."""
    return (datetime.today() + timedelta(days=30)).strftime("%Y-%m-%d")


def _trip_days_from_duration(trip_duration: str) -> int:
    """Converts onboarding trip_duration string to number of days."""
    return {
        "weekend":    3,
        "week":       7,
        "two_weeks":  14,
        "month_plus": 30,
    }.get(trip_duration, 7)


# ── Core scoring function ─────────────────────────────────────────────────────
def compute_realtime_scores(
    dest_ids:     list[int],
    user_context: dict,
) -> dict[int, dict]:
    """
    Fetches all real-time signals in parallel and computes per-destination scores.

    Args:
        dest_ids     : list of destination IDs to score
        user_context : {
            origin_iata      : str   departure airport (default "BOM")
            travel_date      : str   YYYY-MM-DD (default 30 days from now)
            budget_max       : float max daily budget in INR
            trip_duration    : str   "weekend"|"week"|"two_weeks"|"month_plus"
            climate          : str   from onboarding
            travel_style     : str   from onboarding
            safety_threshold : float min safety score [0-1] (default 0.60)
          }

    Returns:
        {
          dest_id: {
            flight_price    : float,
            flight_score    : float,
            weather_score   : float,
            weather_summary : dict,
            safety_score    : float,
            passes_safety   : bool,
            realtime_boost  : float,   multiplier applied to base score
          }
        }
    """
    origin_iata      = user_context.get("origin_iata", "BOM")
    travel_date      = user_context.get("travel_date") or _default_travel_date()
    budget_max       = float(user_context.get("budget_max", 5000))
    trip_duration    = user_context.get("trip_duration", "week")
    trip_days        = _trip_days_from_duration(trip_duration)
    safety_threshold = float(user_context.get("safety_threshold", DEFAULT_SAFETY_THRESHOLD))
    preferences      = {
        "climate":       user_context.get("climate", "temperate"),
        "travel_style":  user_context.get("travel_style", "cultural"),
    }

    # ── Fetch all signals in parallel ─────────────────────────────────────────
    flight_prices  = {}
    weather_scores = {}
    weather_details = {}
    safety_scores  = {}

    def fetch_flights():
        from realtime.flight_client import get_flight_prices_batch
        return get_flight_prices_batch(origin_iata, dest_ids, travel_date)

    def fetch_weather():
        from realtime.weather_client import get_weather_scores_batch, get_weather_details_batch
        scores  = get_weather_scores_batch(dest_ids, preferences)
        details = get_weather_details_batch(dest_ids)
        return scores, details

    def fetch_safety():
        from realtime.advisory_client import get_safety_scores_batch
        return get_safety_scores_batch(dest_ids)

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_flight  = pool.submit(fetch_flights)
        f_weather = pool.submit(fetch_weather)
        f_safety  = pool.submit(fetch_safety)

        try:
            flight_prices = f_flight.result(timeout=15)
        except Exception as exc:
            logger.warning("[realtime] Flight fetch failed: %s", exc)
            flight_prices = {did: 5000.0 for did in dest_ids}

        try:
            weather_scores, weather_details = f_weather.result(timeout=15)
        except Exception as exc:
            logger.warning("[realtime] Weather fetch failed: %s", exc)
            weather_scores  = {did: 0.5 for did in dest_ids}
            weather_details = {did: {"available": False} for did in dest_ids}

        try:
            safety_scores = f_safety.result(timeout=15)
        except Exception as exc:
            logger.warning("[realtime] Safety fetch failed: %s", exc)
            safety_scores = {did: 0.75 for did in dest_ids}

    # ── Compute per-destination realtime scores ────────────────────────────────
    from realtime.flight_client import budget_fit_score

    results = {}
    for did in dest_ids:
        price         = flight_prices.get(did, 5000.0)
        f_score       = budget_fit_score(price, budget_max, trip_days)
        w_score       = weather_scores.get(did, 0.5)
        s_score       = safety_scores.get(did, 0.75)
        passes_safety = s_score >= safety_threshold

        # Multiplicative boost: each signal can add up to its weight
        boost = (1.0 + FLIGHT_BOOST  * f_score) * \
                (1.0 + WEATHER_BOOST * w_score)

        results[did] = {
            "flight_price":    round(price, 0),
            "flight_score":    round(f_score, 4),
            "weather_score":   round(w_score, 4),
            "weather_summary": weather_details.get(did, {}),
            "safety_score":    round(s_score, 4),
            "passes_safety":   passes_safety,
            "realtime_boost":  round(boost, 4),
        }

    logger.info("[realtime] Scored %d destinations  origin=%s  date=%s",
                len(dest_ids), origin_iata, travel_date)
    return results


# ── Main entry point ──────────────────────────────────────────────────────────
def enrich_recommendations(
    results:      list[dict],
    user_context: dict,
) -> list[dict]:
    """
    Adjusts hybrid ML recommendation scores using real-time signals.

    Args:
        results      : output of hybrid_ml.get_recommendations()
                       each item must have "id" and "hybrid_score"
        user_context : same dict as compute_realtime_scores()

    Returns:
        Enriched list of dicts, sorted by final_score descending.
        Items that fail the safety threshold are moved to the end
        with a "safety_warning" flag rather than removed entirely,
        so the UI can show a warning instead of silently hiding them.

    Each result dict gains these new keys:
        flight_price    : float  (INR)
        flight_score    : float  [0-1]
        weather_score   : float  [0-1]
        weather         : dict   (temp, rain, condition, etc.)
        safety_score    : float  [0-1]
        safety_warning  : bool
        realtime_boost  : float  (multiplier applied)
        final_score     : float  (adjusted score)
    """
    if not results:
        return results

    dest_ids = [r["id"] for r in results]
    rt_scores = compute_realtime_scores(dest_ids, user_context)

    enriched = []
    for item in results:
        did  = item["id"]
        rt   = rt_scores.get(did, {})
        base = item.get("hybrid_score", 0.5)

        boost       = rt.get("realtime_boost", 1.0)
        final_score = round(base * boost, 4)

        enriched.append({
            **item,
            "flight_price":   rt.get("flight_price", 0),
            "flight_score":   rt.get("flight_score", 0.5),
            "weather_score":  rt.get("weather_score", 0.5),
            "weather":        rt.get("weather_summary", {}),
            "safety_score":   rt.get("safety_score", 0.75),
            "safety_warning": not rt.get("passes_safety", True),
            "realtime_boost": boost,
            "final_score":    final_score,
        })

    # Sort: safe destinations first by final_score, then unsafe ones
    safe   = sorted([r for r in enriched if not r["safety_warning"]],
                    key=lambda x: x["final_score"], reverse=True)
    unsafe = sorted([r for r in enriched if r["safety_warning"]],
                    key=lambda x: x["final_score"], reverse=True)

    logger.info("[realtime] Enriched %d results  safe=%d  unsafe=%d",
                len(enriched), len(safe), len(unsafe))
    return safe + unsafe
