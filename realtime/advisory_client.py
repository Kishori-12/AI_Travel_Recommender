"""
realtime/advisory_client.py
============================
Travel advisory and safety score integration.

Data sources (in priority order)
---------------------------------
1. travel-advisory.info  — free, no API key, JSON endpoint
   https://www.travel-advisory.info/api

2. Static safety scores  — curated fallback when API is unavailable

Advisory levels (travel-advisory.info)
---------------------------------------
  1 = Safe
  2 = Low risk
  3 = Some risk
  4 = High risk
  5 = Very high risk / Do not travel

Visa requirements
-----------------
Since there is no free real-time visa API, we maintain a static lookup
table for Indian domestic destinations (all visa-free for Indian citizens)
and a note for international destinations.

Public API
----------
  get_country_advisory(country_code)        → dict
  get_safety_score(dest_id)                 → float [0-1]  (1 = safest)
  get_safety_scores_batch(dest_ids)         → dict[dest_id, float]
  safety_threshold_filter(scores, min_score) → set[int]  (IDs that pass)
  get_visa_info(dest_id)                    → dict
"""

import os
import time
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
ADVISORY_API    = "https://www.travel-advisory.info/api"
CACHE_TTL       = 86400   # 24 hours — advisories don't change hourly
REQUEST_TIMEOUT = 8

# ── Destination → country code ────────────────────────────────────────────────
# All our destinations are in India (IN)
DEST_COUNTRY = {i: "IN" for i in range(1, 11)}

# ── Static safety scores [0-1] ────────────────────────────────────────────────
# Based on crime index, tourist safety reports, and local conditions.
# 1.0 = perfectly safe, 0.0 = extremely dangerous.
# These are used as fallback AND as a base that gets updated from the API.
_STATIC_SAFETY: dict[int, float] = {
    1:  0.82,   # Goa — generally safe, petty crime in tourist areas
    2:  0.78,   # Leh — safe but altitude risk; border proximity
    3:  0.88,   # Kerala — one of India's safest states
    4:  0.80,   # Jaipur — safe, tourist scams common
    5:  0.83,   # Taj Mahal / Agra — safe monument, crowded
    6:  0.85,   # Shimla — very safe hill station
    7:  0.75,   # Varanasi — safe but chaotic; watch belongings
    8:  0.87,   # Rishikesh — safe, adventure risk
    9:  0.90,   # Andaman — very safe, remote islands
    10: 0.89,   # Coorg — safe, rural Karnataka
}

# ── Visa info (static for Indian domestic destinations) ───────────────────────
_VISA_INFO: dict[int, dict] = {
    i: {
        "required":     False,
        "type":         "domestic",
        "notes":        "No visa required for Indian citizens. "
                        "Carry valid government ID.",
        "e_visa":       False,
        "processing_days": 0,
    }
    for i in range(1, 11)
}
# Andaman requires Inner Line Permit for some islands
_VISA_INFO[9].update({
    "required": True,
    "type":     "Inner Line Permit",
    "notes":    "Restricted Area Permit required for Nicobar Islands. "
                "Andaman Islands are open to Indian citizens without permit.",
    "e_visa":   True,
    "processing_days": 1,
})

# ── Cache ─────────────────────────────────────────────────────────────────────
_advisory_cache: dict = {}


def get_country_advisory(country_code: str) -> dict:
    """
    Fetches travel advisory for a country from travel-advisory.info.

    Returns:
    {
      country_code : str,
      advisory_level : int  (1-5),
      advisory_message : str,
      score : float  (0-1, derived from level),
      source : str,
      available : bool
    }
    """
    cached = _advisory_cache.get(country_code)
    if cached and time.time() - cached["ts"] < CACHE_TTL:
        return cached["data"]

    try:
        resp = requests.get(
            ADVISORY_API,
            params={"countrycode": country_code},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()

        country_data = data.get("data", {}).get(country_code, {})
        advisory     = country_data.get("advisory", {})
        level        = float(advisory.get("score", 3.0))   # 1-5 scale from API

        # Convert API score (1=safe, 5=dangerous) to our [0-1] scale
        # API score is 1-5 where lower = safer
        safety_score = round(max(0.0, min(1.0, (5.0 - level) / 4.0)), 3)

        result = {
            "country_code":     country_code,
            "advisory_level":   int(round(level)),
            "advisory_message": advisory.get("message", ""),
            "score":            safety_score,
            "source":           advisory.get("source", "travel-advisory.info"),
            "updated":          advisory.get("updated", ""),
            "available":        True,
        }
        _advisory_cache[country_code] = {"data": result, "ts": time.time()}
        logger.debug("[advisory] %s: level=%.1f score=%.2f", country_code, level, safety_score)
        return result

    except Exception as exc:
        logger.warning("[advisory] API failed for %s: %s", country_code, exc)
        fallback = {
            "country_code":     country_code,
            "advisory_level":   2,
            "advisory_message": "Advisory data unavailable",
            "score":            0.75,   # neutral-safe fallback
            "source":           "static_fallback",
            "available":        False,
        }
        _advisory_cache[country_code] = {"data": fallback, "ts": time.time()}
        return fallback


def get_safety_score(dest_id: int) -> float:
    """
    Returns a [0-1] safety score for a destination.

    Combines:
      - Country-level advisory score (from API)
      - Destination-specific static score (local knowledge)

    Formula: 0.4 × country_score + 0.6 × local_score
    """
    country_code   = DEST_COUNTRY.get(dest_id, "IN")
    advisory       = get_country_advisory(country_code)
    country_score  = advisory["score"]
    local_score    = _STATIC_SAFETY.get(dest_id, 0.75)

    combined = round(0.4 * country_score + 0.6 * local_score, 3)
    return combined


def get_safety_scores_batch(dest_ids: list[int]) -> dict[int, float]:
    """
    Returns safety scores for multiple destinations.
    Groups by country to minimise API calls.

    Returns:
        {dest_id: safety_score [0-1]}
    """
    # Pre-fetch unique country advisories
    unique_countries = set(DEST_COUNTRY.get(did, "IN") for did in dest_ids)
    for cc in unique_countries:
        get_country_advisory(cc)   # populates cache

    return {did: get_safety_score(did) for did in dest_ids}


def safety_threshold_filter(
    scores:    dict[int, float],
    min_score: float = 0.6,
) -> set[int]:
    """
    Returns the set of destination IDs that meet the minimum safety threshold.

    Args:
        scores    : {dest_id: safety_score}
        min_score : minimum acceptable score [0-1]  (default 0.6)

    Returns:
        set of dest_ids that pass the filter
    """
    return {did for did, score in scores.items() if score >= min_score}


def get_visa_info(dest_id: int) -> dict:
    """Returns visa requirement info for a destination."""
    return _VISA_INFO.get(dest_id, {
        "required":        True,
        "type":            "unknown",
        "notes":           "Check official government sources for visa requirements.",
        "e_visa":          False,
        "processing_days": 7,
    })


def get_full_advisory(dest_id: int) -> dict:
    """
    Returns combined advisory, safety score, and visa info for a destination.
    Used to enrich recommendation results.
    """
    country_code = DEST_COUNTRY.get(dest_id, "IN")
    advisory     = get_country_advisory(country_code)
    safety_score = get_safety_score(dest_id)
    visa         = get_visa_info(dest_id)

    return {
        "safety_score":      safety_score,
        "advisory_level":    advisory["advisory_level"],
        "advisory_message":  advisory["advisory_message"],
        "advisory_source":   advisory["source"],
        "visa":              visa,
    }
