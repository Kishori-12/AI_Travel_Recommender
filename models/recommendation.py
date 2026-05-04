"""
models/recommendation.py
Unified recommendation entry point.

Routes:
  - Logged-in user  → hybrid model  (content + collaborative)
  - Guest user      → content-based filter + popularity sort (no user_id)
"""

from models.destination import get_all_destinations, filter_destinations

# ── Fallback data (Firestore unavailable) ─────────────────────────────────────
_SAMPLE = [
    {"id": 1,  "name": "Goa Beaches",      "type": "Beach",     "budget": "Medium", "popularity": 4.8, "season": ["Winter","Spring"],          "speciality": "Famous for beaches and vibrant nightlife",        "image": "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80"},
    {"id": 2,  "name": "Leh Ladakh",        "type": "Adventure", "budget": "High",   "popularity": 4.9, "season": ["Summer"],                   "speciality": "High-altitude adventure and dramatic landscapes", "image": "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80"},
    {"id": 3,  "name": "Kerala Backwaters", "type": "Nature",    "budget": "Medium", "popularity": 4.7, "season": ["Winter","Monsoon"],          "speciality": "Serene backwaters and lush greenery",             "image": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80"},
    {"id": 4,  "name": "Jaipur",            "type": "Heritage",  "budget": "Low",    "popularity": 4.6, "season": ["Winter","Spring"],          "speciality": "Royal palaces and Rajput heritage",               "image": "https://images.unsplash.com/photo-1477587458883-47145ed94245?w=800&q=80"},
    {"id": 5,  "name": "Taj Mahal",         "type": "Heritage",  "budget": "Low",    "popularity": 5.0, "season": ["Winter","Spring","Summer"], "speciality": "Wonder of the world and Mughal history",          "image": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80"},
    {"id": 6,  "name": "Shimla",            "type": "Adventure", "budget": "Medium", "popularity": 4.3, "season": ["Summer","Spring"],          "speciality": "Colonial hill station and apple orchards",        "image": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80"},
    {"id": 7,  "name": "Varanasi",          "type": "Heritage",  "budget": "Low",    "popularity": 4.5, "season": ["Winter"],                   "speciality": "Ancient ghats and spiritual heart of India",      "image": "https://images.unsplash.com/photo-1561361058-c24cecae35ca?w=800&q=80"},
    {"id": 8,  "name": "Rishikesh",         "type": "Adventure", "budget": "Low",    "popularity": 4.4, "season": ["Spring","Summer"],          "speciality": "Yoga capital and river adventure",                "image": "https://images.unsplash.com/photo-1591018533408-a8dfc5a1a2e5?w=800&q=80"},
    {"id": 9,  "name": "Andaman Islands",   "type": "Beach",     "budget": "High",   "popularity": 4.8, "season": ["Winter","Spring"],          "speciality": "Crystal clear waters and coral reefs",            "image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80"},
    {"id": 10, "name": "Coorg",             "type": "Nature",    "budget": "Medium", "popularity": 4.2, "season": ["Monsoon","Winter"],         "speciality": "Coffee plantations and misty hills",              "image": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80"},
]


# ── Main entry point ──────────────────────────────────────────────────────────
def get_recommendations(data: dict) -> list:
    """
    Unified recommendation entry point called from app.py.

    Args:
        data: {
            "budget"   : "Low" | "Medium" | "High",
            "interest" : "Beach" | "Adventure" | "Nature" | "Heritage",
            "season"   : "Winter" | "Spring" | "Summer" | "Monsoon",
            "user_id"  : str (optional — Firebase UID for logged-in users)
        }

    Returns:
        List of up to 5 destination dicts sorted by hybrid ML score.
        Falls back to content-filter + popularity if user_id is absent or models unavailable.
    """
    user_id  = data.get("user_id")
    budget   = data.get("budget")
    interest = data.get("interest")
    season   = data.get("season")

    # ── Path A: Logged-in user → full hybrid ML pipeline ─────────────────────
    if user_id:
        try:
            from models.hybrid import get_hybrid_recommendations
            from models.destination import get_destination_by_id

            # Use interest as anchor destination type for content signal
            # Pick the most popular destination of that type as anchor
            all_dests = get_all_destinations()
            anchor    = None
            if interest:
                typed = [d for d in all_dests if d["type"] == interest]
                if typed:
                    anchor = max(typed, key=lambda d: d["popularity"])["id"]

            hybrid_results = get_hybrid_recommendations(
                user_id=user_id,
                destination_id=anchor,
                top_n=10,
                exclude_seen=False,
            )

            # Build dest_map for fast lookup
            dest_map = {d["id"]: d for d in all_dests}

            # Apply filter constraints on top of hybrid scores
            filtered = []
            for r in hybrid_results:
                dest = dest_map.get(r["destination_id"])
                if not dest:
                    continue
                if budget   and dest.get("budget") != budget:
                    continue
                if interest and dest.get("type")   != interest:
                    continue
                if season   and season not in dest.get("season", []):
                    continue
                dest["_hybrid_score"] = r["final_score"]
                filtered.append(dest)

            # If filters are too strict, relax and use pure hybrid order
            if not filtered:
                filtered = [
                    {**dest_map[r["destination_id"]], "_hybrid_score": r["final_score"]}
                    for r in hybrid_results
                    if r["destination_id"] in dest_map
                ]

            filtered.sort(key=lambda d: d["_hybrid_score"], reverse=True)
            return filtered[:5]

        except Exception:
            pass   # fall through to Path B

    # ── Path B: Guest / model unavailable → filter + popularity sort ──────────
    try:
        results = filter_destinations(budget, interest, season)
        if not results:
            results = filter_destinations(None, interest, None)
        if not results:
            results = filter_destinations(budget, None, None)
        if not results:
            results = get_all_destinations()
    except Exception:
        results = _SAMPLE[:]

    results.sort(key=lambda d: d.get("popularity", 0), reverse=True)
    return results[:5]
