"""
models/hybrid.py
================
Thin wrapper — delegates to hybrid_ml.py (single source of truth).

All hybrid logic (content + collaborative SVD, cold-start, normalisation)
lives in hybrid_ml.get_recommendations().  This module re-exports the two
public functions that app.py and recommendation.py import.
"""

from typing import Optional
from models.hybrid_ml import get_recommendations as _get_recommendations


def get_hybrid_recommendations(
    user_id:        str,
    destination_id: Optional[int]  = None,
    top_n:          int            = 5,
    exclude_seen:   bool           = True,
    preferences:    Optional[dict] = None,
) -> list[dict]:
    """
    Hybrid recommendation combining content-based and collaborative filtering.

    Returns list of dicts:
        [{destination_id, final_score, content_score, collab_score, source}, ...]
    """
    results = _get_recommendations(
        user_id=user_id,
        top_n=top_n,
        preferences=preferences or {},
        destination_id=destination_id,
    )
    # Normalise output keys so callers that expect 'destination_id' / 'final_score'
    # still work (hybrid_ml returns 'id' / 'hybrid_score').
    normalised = []
    for r in results:
        normalised.append({
            "destination_id": r.get("id", r.get("destination_id")),
            "final_score":    r.get("hybrid_score", r.get("final_score", 0.0)),
            "content_score":  r.get("content_score", 0.0),
            "collab_score":   r.get("collab_score", 0.0),
            "source":         r.get("source", "hybrid"),
        })
    return normalised


def get_hybrid_destination_ids(
    user_id:        str,
    destination_id: Optional[int]  = None,
    top_n:          int            = 5,
    preferences:    Optional[dict] = None,
) -> list[int]:
    """Convenience wrapper — returns only destination IDs."""
    return [
        r["destination_id"]
        for r in get_hybrid_recommendations(
            user_id, destination_id, top_n, preferences=preferences
        )
    ]
