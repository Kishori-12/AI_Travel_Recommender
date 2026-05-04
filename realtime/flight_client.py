"""
realtime/flight_client.py
=========================
Amadeus Flight Offers Search API integration.

Fetches cheapest one-way flight price from a given origin to each destination
city. Results are cached in-process for CACHE_TTL seconds to avoid hammering
the API on every recommendation request.

Setup
-----
1. Register at https://developers.amadeus.com  (free test account)
2. Create an app → get API_KEY and API_SECRET
3. Set environment variables:
       AMADEUS_API_KEY=<your_key>
       AMADEUS_API_SECRET=<your_secret>

Fallback
--------
If the API is unavailable or credentials are missing, returns static
estimated prices so the rest of the pipeline still works.

Public API
----------
  get_flight_price(origin_iata, dest_iata, travel_date) → float  (INR)
  get_flight_prices_batch(origin, dest_list, travel_date) → dict[dest_id, float]
  budget_fit_score(flight_price_inr, user_budget_max_per_day, trip_days) → float [0-1]
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
AMADEUS_BASE   = "https://test.api.amadeus.com"   # use api.amadeus.com for prod
API_KEY        = os.environ.get("AMADEUS_API_KEY",    "")
API_SECRET     = os.environ.get("AMADEUS_API_SECRET", "")
CACHE_TTL      = 3600   # seconds — refresh prices every hour
REQUEST_TIMEOUT = 8     # seconds

# ── Destination IATA codes (mapped to our destination IDs) ───────────────────
DEST_IATA = {
    1:  "GOI",   # Goa
    2:  "IXL",   # Leh
    3:  "COK",   # Kochi (Kerala)
    4:  "JAI",   # Jaipur
    5:  "AGR",   # Agra (Taj Mahal) — use DEL as nearest hub
    6:  "SLV",   # Shimla — use DEL as nearest hub
    7:  "VNS",   # Varanasi
    8:  "DED",   # Dehradun (Rishikesh)
    9:  "IXZ",   # Port Blair (Andaman)
    10: "MYQ",   # Mysore (Coorg) — use BLR as nearest hub
}

# Nearest major hub when direct flights are rare
IATA_FALLBACK = {
    "AGR": "DEL",
    "SLV": "DEL",
    "MYQ": "BLR",
}

# ── Static fallback prices (INR, round-trip estimate) ────────────────────────
# Used when API is unavailable. Based on typical domestic fares.
_FALLBACK_PRICES: dict[int, float] = {
    1:  4500,    # Goa
    2:  8000,    # Leh
    3:  4000,    # Kerala
    4:  3500,    # Jaipur
    5:  3000,    # Agra (train often cheaper)
    6:  3500,    # Shimla
    7:  3500,    # Varanasi
    8:  3000,    # Rishikesh
    9:  9000,    # Andaman
    10: 4000,    # Coorg
}

# ── Token cache ───────────────────────────────────────────────────────────────
_token_cache: dict = {}

def _get_access_token() -> Optional[str]:
    """
    Fetches and caches an Amadeus OAuth2 access token.
    Returns None if credentials are missing or request fails.
    """
    if not API_KEY or not API_SECRET:
        return None

    now = time.time()
    if _token_cache.get("token") and now < _token_cache.get("expires_at", 0):
        return _token_cache["token"]

    try:
        resp = requests.post(
            f"{AMADEUS_BASE}/v1/security/oauth2/token",
            data={
                "grant_type":    "client_credentials",
                "client_id":     API_KEY,
                "client_secret": API_SECRET,
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        _token_cache["token"]      = data["access_token"]
        _token_cache["expires_at"] = now + int(data.get("expires_in", 1799)) - 60
        logger.debug("[flight] Amadeus token refreshed")
        return _token_cache["token"]
    except Exception as exc:
        logger.warning("[flight] Token fetch failed: %s", exc)
        return None


# ── Price cache ───────────────────────────────────────────────────────────────
_price_cache: dict = {}   # key: (origin, dest_iata, date) → {price, ts}


def get_flight_price(
    origin_iata: str,
    dest_iata:   str,
    travel_date: str,          # YYYY-MM-DD
    currency:    str = "INR",
) -> float:
    """
    Returns the cheapest one-way flight price in INR for the given route.

    Falls back to static estimate if API is unavailable.

    Args:
        origin_iata : departure airport code  e.g. "BOM"
        dest_iata   : arrival airport code    e.g. "GOI"
        travel_date : ISO date string         e.g. "2025-03-15"
        currency    : response currency       default "INR"

    Returns:
        float — price in INR
    """
    # Use fallback hub if needed
    dest_iata = IATA_FALLBACK.get(dest_iata, dest_iata)

    cache_key = (origin_iata, dest_iata, travel_date)
    cached    = _price_cache.get(cache_key)
    if cached and time.time() - cached["ts"] < CACHE_TTL:
        return cached["price"]

    token = _get_access_token()
    if not token:
        price = _fallback_by_iata(dest_iata)
        logger.debug("[flight] No token — using fallback price %.0f for %s", price, dest_iata)
        return price

    try:
        resp = requests.get(
            f"{AMADEUS_BASE}/v2/shopping/flight-offers",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "originLocationCode":      origin_iata,
                "destinationLocationCode": dest_iata,
                "departureDate":           travel_date,
                "adults":                  1,
                "max":                     5,
                "currencyCode":            currency,
                "nonStop":                 "false",
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        offers = resp.json().get("data", [])

        if not offers:
            price = _fallback_by_iata(dest_iata)
        else:
            prices = [
                float(o["price"]["grandTotal"])
                for o in offers
                if o.get("price", {}).get("grandTotal")
            ]
            price = min(prices) if prices else _fallback_by_iata(dest_iata)

        _price_cache[cache_key] = {"price": price, "ts": time.time()}
        logger.debug("[flight] %s→%s on %s: ₹%.0f", origin_iata, dest_iata, travel_date, price)
        return price

    except requests.HTTPError as exc:
        logger.warning("[flight] API error %s for %s→%s: %s",
                       exc.response.status_code, origin_iata, dest_iata, exc)
        return _fallback_by_iata(dest_iata)
    except Exception as exc:
        logger.warning("[flight] Unexpected error: %s", exc)
        return _fallback_by_iata(dest_iata)


def _fallback_by_iata(iata: str) -> float:
    """Returns static fallback price for a given IATA code."""
    for dest_id, code in DEST_IATA.items():
        if IATA_FALLBACK.get(code, code) == iata or code == iata:
            return _FALLBACK_PRICES.get(dest_id, 5000.0)
    return 5000.0


def get_flight_prices_batch(
    origin_iata: str,
    dest_ids:    list[int],
    travel_date: Optional[str] = None,
) -> dict[int, float]:
    """
    Fetches flight prices for multiple destinations in parallel (thread pool).

    Args:
        origin_iata : departure IATA code
        dest_ids    : list of destination IDs
        travel_date : ISO date string; defaults to 30 days from today

    Returns:
        {dest_id: price_inr}
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    if not travel_date:
        travel_date = (datetime.today() + timedelta(days=30)).strftime("%Y-%m-%d")

    results: dict[int, float] = {}

    def fetch(dest_id: int) -> tuple[int, float]:
        iata  = DEST_IATA.get(dest_id)
        if not iata:
            return dest_id, _FALLBACK_PRICES.get(dest_id, 5000.0)
        price = get_flight_price(origin_iata, iata, travel_date)
        return dest_id, price

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch, did): did for did in dest_ids}
        for future in as_completed(futures):
            did, price = future.result()
            results[did] = price

    return results


# ── Scoring helper ────────────────────────────────────────────────────────────
def budget_fit_score(
    flight_price_inr:       float,
    user_budget_max_per_day: float,
    trip_days:               int = 7,
) -> float:
    """
    Returns a [0, 1] score representing how well the flight price fits
    the user's total trip budget.

    Formula
    -------
      total_budget = user_budget_max_per_day × trip_days
      ratio        = flight_price / total_budget
      score        = max(0, 1 - ratio)   clipped to [0, 1]

    Examples
    --------
      flight=₹4000, budget=₹2000/day × 7 days = ₹14000 → ratio=0.29 → score=0.71
      flight=₹9000, budget=₹1000/day × 7 days = ₹7000  → ratio=1.29 → score=0.00

    Args:
        flight_price_inr        : one-way flight price in INR
        user_budget_max_per_day : user's max daily budget in INR
        trip_days               : trip length in days

    Returns:
        float [0.0, 1.0]
    """
    if user_budget_max_per_day <= 0 or trip_days <= 0:
        return 0.5   # neutral if budget unknown

    total_budget = user_budget_max_per_day * trip_days
    ratio        = flight_price_inr / total_budget
    return float(max(0.0, min(1.0, 1.0 - ratio)))
