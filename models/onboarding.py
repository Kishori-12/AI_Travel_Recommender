"""
models/onboarding.py
====================
User onboarding / preference profile.

Firestore schema  (collection: user_profiles)
---------------------------------------------
{
  user_id          : str   — Firebase UID (document ID)
  travel_style     : str   — "adventure" | "relaxation" | "cultural" | "luxury" | "budget"
  companions       : str   — "solo" | "couple" | "family" | "group"
  budget_min       : int   — per person per day (₹)
  budget_max       : int   — per person per day (₹)
  climate          : str   — "tropical" | "cold" | "desert" | "temperate"
  dietary          : list  — ["vegetarian","vegan","halal","gluten_free","none"]
  mobility         : str   — "full" | "limited" | "wheelchair"
  trip_duration    : str   — "weekend" | "week" | "two_weeks" | "month_plus"
  onboarding_done  : bool
  updated_at       : timestamp
}

Public API
----------
  save_profile(user_id, data)   → dict  (saved profile)
  get_profile(user_id)          → dict | None
  is_onboarding_done(user_id)   → bool
  profile_to_preferences(profile) → dict  (maps to hybrid_ml preferences format)
"""

import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# ── Valid options (used for validation) ───────────────────────────────────────
TRAVEL_STYLES  = {"adventure", "relaxation", "cultural", "luxury", "budget"}
COMPANIONS     = {"solo", "couple", "family", "group"}
CLIMATES       = {"tropical", "cold", "desert", "temperate"}
DIETARY_OPTIONS = {"vegetarian", "vegan", "halal", "gluten_free", "none"}
MOBILITY_OPTIONS = {"full", "limited", "wheelchair"}
TRIP_DURATIONS = {"weekend", "week", "two_weeks", "month_plus"}

# Maps onboarding budget range to hybrid_ml budget category
_BUDGET_MAP = {
    (0,    2000):  "Low",
    (2001, 5000):  "Medium",
    (5001, 99999): "High",
}

# Maps travel_style → destination type for content-based filtering
_STYLE_TO_TYPE = {
    "adventure":  "Adventure",
    "relaxation": "Beach",
    "cultural":   "Heritage",
    "luxury":     "Beach",
    "budget":     "Heritage",
}

# Maps climate → season hint
_CLIMATE_TO_SEASON = {
    "tropical":  "Summer",
    "cold":      "Winter",
    "desert":    "Summer",
    "temperate": "Spring",
}


# ── Firestore helpers ─────────────────────────────────────────────────────────
def _get_db():
    from firebase_config import db
    return db


def save_profile(user_id: str, data: dict) -> dict:
    """
    Validates and saves onboarding preferences to Firestore.

    Args:
        user_id : Firebase UID
        data    : raw form/JSON payload

    Returns:
        Saved profile dict with onboarding_done=True

    Raises:
        ValueError if required fields are missing or invalid
    """
    errors = _validate(data)
    if errors:
        raise ValueError("; ".join(errors))

    profile = {
        "user_id":        user_id,
        "travel_style":   data["travel_style"],
        "companions":     data["companions"],
        "budget_min":     int(data.get("budget_min", 0)),
        "budget_max":     int(data.get("budget_max", 5000)),
        "climate":        data["climate"],
        "dietary":        _clean_list(data.get("dietary", ["none"])),
        "mobility":       data.get("mobility", "full"),
        "trip_duration":  data["trip_duration"],
        "onboarding_done": True,
        "updated_at":     datetime.now(timezone.utc).isoformat(),
    }

    try:
        _get_db().collection("user_profiles").document(user_id).set(profile)
        logger.info("[onboarding] Profile saved for user %s", user_id)
    except Exception as exc:
        logger.error("[onboarding] Firestore write failed: %s", exc)
        raise

    return profile


def get_profile(user_id: str) -> dict | None:
    """Returns the user's onboarding profile or None if not found."""
    try:
        doc = _get_db().collection("user_profiles").document(user_id).get()
        return doc.to_dict() if doc.exists else None
    except Exception as exc:
        logger.warning("[onboarding] get_profile failed: %s", exc)
        return None


def is_onboarding_done(user_id: str) -> bool:
    """Returns True if the user has completed onboarding."""
    profile = get_profile(user_id)
    return bool(profile and profile.get("onboarding_done"))


def profile_to_preferences(profile: dict) -> dict:
    """
    Converts a stored profile into the preferences dict expected by
    hybrid_ml.get_recommendations().

    Returns:
        {budget, interest, season, climate, travel_style}
    """
    if not profile:
        return {}

    bmin = profile.get("budget_min", 0)
    bmax = profile.get("budget_max", 5000)
    mid  = (bmin + bmax) / 2

    budget = "Low"
    for (lo, hi), label in _BUDGET_MAP.items():
        if lo <= mid <= hi:
            budget = label
            break

    return {
        "budget":       budget,
        "interest":     _STYLE_TO_TYPE.get(profile.get("travel_style", ""), "Heritage"),
        "season":       _CLIMATE_TO_SEASON.get(profile.get("climate", ""), "Winter"),
        "climate":      profile.get("climate", ""),
        "travel_style": profile.get("travel_style", ""),
    }


# ── Validation ────────────────────────────────────────────────────────────────
def _validate(data: dict) -> list[str]:
    errors = []
    if data.get("travel_style") not in TRAVEL_STYLES:
        errors.append(f"travel_style must be one of {TRAVEL_STYLES}")
    if data.get("companions") not in COMPANIONS:
        errors.append(f"companions must be one of {COMPANIONS}")
    if data.get("climate") not in CLIMATES:
        errors.append(f"climate must be one of {CLIMATES}")
    if data.get("trip_duration") not in TRIP_DURATIONS:
        errors.append(f"trip_duration must be one of {TRIP_DURATIONS}")
    try:
        bmin = int(data.get("budget_min", 0))
        bmax = int(data.get("budget_max", 0))
        if bmin < 0 or bmax < bmin:
            errors.append("budget_max must be >= budget_min >= 0")
    except (TypeError, ValueError):
        errors.append("budget_min and budget_max must be integers")
    return errors


def _clean_list(val) -> list:
    if isinstance(val, list):
        return [v for v in val if v in DIETARY_OPTIONS] or ["none"]
    if isinstance(val, str):
        return [val] if val in DIETARY_OPTIONS else ["none"]
    return ["none"]
