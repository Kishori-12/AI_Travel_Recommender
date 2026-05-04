"""
realtime/weather_client.py
==========================
OpenWeatherMap 5-day / 3-hour forecast API integration.

Fetches weather for each destination city and computes a suitability score
based on the user's preferred climate and travel style.

Setup
-----
1. Register at https://openweathermap.org/api  (free tier: 60 calls/min)
2. Set environment variable:
       OWM_API_KEY=<your_key>

Fallback
--------
Returns neutral score (0.5) if API is unavailable.

Public API
----------
  get_forecast(city, country_code)          → dict  (raw OWM response)
  get_weather_summary(city, country_code)   → dict  (parsed summary)
  weather_suitability_score(summary, prefs) → float [0-1]
  get_weather_scores_batch(dest_ids, prefs) → dict[dest_id, float]
"""

import os
import time
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
OWM_BASE    = "https://api.openweathermap.org/data/2.5"
OWM_API_KEY = os.environ.get("OWM_API_KEY", "")
CACHE_TTL   = 1800   # 30 minutes
REQUEST_TIMEOUT = 6

# ── Destination city → OWM query string ──────────────────────────────────────
DEST_CITIES = {
    1:  ("Goa",          "IN"),
    2:  ("Leh",          "IN"),
    3:  ("Alleppey",     "IN"),
    4:  ("Jaipur",       "IN"),
    5:  ("Agra",         "IN"),
    6:  ("Shimla",       "IN"),
    7:  ("Varanasi",     "IN"),
    8:  ("Rishikesh",    "IN"),
    9:  ("Port Blair",   "IN"),
    10: ("Madikeri",     "IN"),
}

# ── Climate preference → ideal weather conditions ────────────────────────────
# Each entry: (ideal_temp_min, ideal_temp_max, max_rain_mm_per_day, max_wind_ms)
_CLIMATE_IDEAL = {
    "tropical":  (24, 35, 5.0,  8.0),
    "cold":      (0,  15, 3.0,  10.0),
    "desert":    (28, 42, 1.0,  12.0),
    "temperate": (15, 25, 4.0,  7.0),
}

# ── Travel style → weather sensitivity ───────────────────────────────────────
# Higher = more sensitive to bad weather
_STYLE_SENSITIVITY = {
    "adventure":  0.8,
    "relaxation": 0.9,
    "cultural":   0.5,
    "luxury":     0.7,
    "budget":     0.4,
}

# ── Cache ─────────────────────────────────────────────────────────────────────
_weather_cache: dict = {}


def get_forecast(city: str, country_code: str = "IN") -> Optional[dict]:
    """
    Fetches 5-day / 3-hour forecast from OWM.
    Returns raw API response dict or None on failure.
    """
    if not OWM_API_KEY:
        return None

    cache_key = f"{city}_{country_code}"
    cached    = _weather_cache.get(cache_key)
    if cached and time.time() - cached["ts"] < CACHE_TTL:
        return cached["data"]

    try:
        resp = requests.get(
            f"{OWM_BASE}/forecast",
            params={
                "q":     f"{city},{country_code}",
                "appid": OWM_API_KEY,
                "units": "metric",
                "cnt":   8,   # 8 × 3h = 24h of data
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        _weather_cache[cache_key] = {"data": data, "ts": time.time()}
        return data
    except Exception as exc:
        logger.warning("[weather] Forecast failed for %s: %s", city, exc)
        return None


def get_weather_summary(city: str, country_code: str = "IN") -> dict:
    """
    Returns a parsed weather summary dict:
    {
      avg_temp_c    : float,
      max_temp_c    : float,
      min_temp_c    : float,
      rain_mm       : float,   total rain over next 24h
      wind_ms       : float,   average wind speed m/s
      condition     : str,     e.g. "Clear", "Rain", "Clouds"
      humidity_pct  : float,
      available     : bool     False if API unavailable
    }
    """
    data = get_forecast(city, country_code)
    if not data or "list" not in data:
        return {"available": False, "avg_temp_c": 25.0, "rain_mm": 0.0,
                "wind_ms": 5.0, "condition": "Unknown", "humidity_pct": 60.0,
                "max_temp_c": 30.0, "min_temp_c": 20.0}

    items = data["list"][:8]   # next 24 hours
    temps     = [i["main"]["temp"]     for i in items]
    winds     = [i["wind"]["speed"]    for i in items]
    humids    = [i["main"]["humidity"] for i in items]
    rain_vals = [i.get("rain", {}).get("3h", 0.0) for i in items]
    condition = items[0]["weather"][0]["main"] if items else "Unknown"

    return {
        "available":    True,
        "avg_temp_c":   round(sum(temps) / len(temps), 1),
        "max_temp_c":   round(max(temps), 1),
        "min_temp_c":   round(min(temps), 1),
        "rain_mm":      round(sum(rain_vals), 1),
        "wind_ms":      round(sum(winds) / len(winds), 1),
        "condition":    condition,
        "humidity_pct": round(sum(humids) / len(humids), 1),
    }


def weather_suitability_score(
    summary:      dict,
    preferences:  dict,
) -> float:
    """
    Computes a [0, 1] weather suitability score for a destination.

    Factors
    -------
      1. Temperature fit vs user's preferred climate
      2. Rain penalty (weighted by travel style sensitivity)
      3. Wind penalty (for adventure / relaxation styles)

    Args:
        summary     : output of get_weather_summary()
        preferences : {climate, travel_style}  from onboarding profile

    Returns:
        float [0.0, 1.0]  — 1.0 = perfect weather match
    """
    if not summary.get("available"):
        return 0.5   # neutral fallback

    climate = preferences.get("climate", "temperate")
    style   = preferences.get("travel_style", "cultural")
    ideal   = _CLIMATE_IDEAL.get(climate, _CLIMATE_IDEAL["temperate"])
    sens    = _STYLE_SENSITIVITY.get(style, 0.5)

    t_min, t_max, max_rain, max_wind = ideal
    avg_temp = summary["avg_temp_c"]
    rain     = summary["rain_mm"]
    wind     = summary["wind_ms"]

    # ── Temperature score ─────────────────────────────────────────────────────
    if t_min <= avg_temp <= t_max:
        temp_score = 1.0
    else:
        deviation  = min(abs(avg_temp - t_min), abs(avg_temp - t_max))
        temp_score = max(0.0, 1.0 - deviation / 15.0)   # 15°C tolerance

    # ── Rain penalty ──────────────────────────────────────────────────────────
    rain_penalty = min(1.0, rain / max(max_rain, 0.1)) * sens
    rain_score   = 1.0 - rain_penalty

    # ── Wind penalty ──────────────────────────────────────────────────────────
    wind_penalty = min(1.0, wind / max(max_wind, 0.1)) * (sens * 0.5)
    wind_score   = 1.0 - wind_penalty

    # ── Weighted combination ──────────────────────────────────────────────────
    score = 0.50 * temp_score + 0.35 * rain_score + 0.15 * wind_score
    return round(float(max(0.0, min(1.0, score))), 4)


def get_weather_scores_batch(
    dest_ids:    list[int],
    preferences: dict,
) -> dict[int, float]:
    """
    Fetches weather and computes suitability scores for multiple destinations.

    Args:
        dest_ids    : list of destination IDs
        preferences : {climate, travel_style}

    Returns:
        {dest_id: suitability_score [0-1]}
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def score_dest(dest_id: int) -> tuple[int, float]:
        city_info = DEST_CITIES.get(dest_id)
        if not city_info:
            return dest_id, 0.5
        city, country = city_info
        summary = get_weather_summary(city, country)
        score   = weather_suitability_score(summary, preferences)
        return dest_id, score

    results: dict[int, float] = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(score_dest, did): did for did in dest_ids}
        for future in as_completed(futures):
            did, score = future.result()
            results[did] = score

    return results


def get_weather_details_batch(dest_ids: list[int]) -> dict[int, dict]:
    """
    Returns full weather summaries for multiple destinations.
    Used to attach weather data to recommendation results.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def fetch(dest_id: int) -> tuple[int, dict]:
        city_info = DEST_CITIES.get(dest_id)
        if not city_info:
            return dest_id, {"available": False}
        city, country = city_info
        return dest_id, get_weather_summary(city, country)

    results: dict[int, dict] = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch, did): did for did in dest_ids}
        for future in as_completed(futures):
            did, summary = future.result()
            results[did] = summary

    return results
