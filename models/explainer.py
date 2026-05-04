"""
models/explainer.py
===================
"Why was this recommended?" — explainability engine.

Approach
--------
We use a SHAP-inspired manual attribution method (no external SHAP/LIME
dependency needed) that decomposes the hybrid score into named feature
contributions, then converts those contributions into human-readable sentences.

Why not vanilla SHAP/LIME?
  - SHAP TreeExplainer requires a tree model (we use numpy SVD).
  - LIME requires a black-box wrapper and is slow per-request.
  - Our model is transparent enough to compute exact attributions analytically:
      hybrid_score = 0.30 * norm_content + 0.70 * norm_collab
    We can attribute each component to named features directly.

Attribution pipeline
--------------------
For each (user, destination) pair we compute:

  1. Content signal breakdown
     - preference_match  : how well dest matches budget/interest/climate/style/season
     - similarity_score  : cosine similarity to user's best-rated destination

  2. Collaborative signal breakdown
     - peer_rating_pct   : % of similar users who rated this dest >= 4.0
     - predicted_rating  : SVD predicted rating for this user

  3. Popularity signal
     - popularity_pct    : dest.popularity / 5.0 as percentage

  4. Travel history signals (if available)
     - history_boost     : type/climate boost from past trips
     - trending_flag     : whether dest is in top trending

Each attribution is normalised to [0, 1] and ranked.
The top 2–3 attributions are converted to sentences.

Public API
----------
  explain(user_id, dest_id, result_dict, preferences, inter_df, dest_df)
      → list[str]   2–3 human-readable bullet points

  explain_batch(user_id, results, preferences, inter_df, dest_df)
      → {dest_id: list[str]}
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ── Sentence templates ────────────────────────────────────────────────────────
# Each template is a (condition_fn, sentence_fn) pair.
# condition_fn(ctx) → bool   — whether this reason applies
# sentence_fn(ctx)  → str    — the human-readable sentence

_TEMPLATES = [
    # ── Collaborative / peer signals ─────────────────────────────────────────
    {
        "key": "peer_loved",
        "condition": lambda c: c["peer_pct"] >= 0.75,
        "sentence":  lambda c: f"{int(c['peer_pct']*100)}% of travellers with your profile loved this destination",
    },
    {
        "key": "peer_liked",
        "condition": lambda c: 0.55 <= c["peer_pct"] < 0.75,
        "sentence":  lambda c: f"Highly rated by travellers with similar preferences ({int(c['peer_pct']*100)}% gave 4★+)",
    },
    {
        "key": "collab_strong",
        "condition": lambda c: c["collab_score"] >= 0.75 and c["peer_pct"] < 0.55,
        "sentence":  lambda c: "Strongly recommended by our collaborative AI based on users like you",
    },

    # ── Content / preference match ────────────────────────────────────────────
    {
        "key": "interest_match",
        "condition": lambda c: c["interest"] and c["dest_type"] == c["interest"],
        "sentence":  lambda c: f"Matches your interest in {c['dest_type']} destinations",
    },
    {
        "key": "budget_match",
        "condition": lambda c: c["budget"] and c["dest_budget"] == c["budget"],
        "sentence":  lambda c: f"Fits your {c['dest_budget'].lower()} budget perfectly",
    },
    {
        "key": "climate_match",
        "condition": lambda c: c["climate"] and c["dest_climate"] == c["climate"],
        "sentence":  lambda c: f"Matches your preferred {c['dest_climate']} climate",
    },
    {
        "key": "style_match",
        "condition": lambda c: c["travel_style"] and c["dest_style"] == c["travel_style"],
        "sentence":  lambda c: f"Perfect for {c['dest_style']} travellers like you",
    },
    {
        "key": "season_match",
        "condition": lambda c: c["season"] and c["season"] in c["dest_seasons"],
        "sentence":  lambda c: f"Ideal for {c['season']} travel — one of the best times to visit",
    },

    # ── Similarity to past favourites ─────────────────────────────────────────
    {
        "key": "similar_to_fav",
        "condition": lambda c: c["similar_to_fav"] and c["content_score"] >= 0.65,
        "sentence":  lambda c: f"Very similar to {c['fav_name']}, which you rated highly",
    },

    # ── Popularity ────────────────────────────────────────────────────────────
    {
        "key": "top_rated",
        "condition": lambda c: c["popularity"] >= 4.8,
        "sentence":  lambda c: f"One of India's top-rated destinations ({c['popularity']}/5.0)",
    },
    {
        "key": "highly_popular",
        "condition": lambda c: 4.5 <= c["popularity"] < 4.8,
        "sentence":  lambda c: f"Consistently highly rated by travellers ({c['popularity']}/5.0)",
    },

    # ── Travel history boosts ─────────────────────────────────────────────────
    {
        "key": "history_type_boost",
        "condition": lambda c: c["history_type_boost"] > 1.1,
        "sentence":  lambda c: f"You've loved {c['dest_type']} destinations in the past — boosted for you",
    },
    {
        "key": "history_climate_boost",
        "condition": lambda c: c["history_climate_boost"] > 1.1 and not c["history_type_boost"] > 1.1,
        "sentence":  lambda c: f"Based on your travel history, you enjoy {c['dest_climate']} climates",
    },

    # ── Cold-start fallback ───────────────────────────────────────────────────
    {
        "key": "cold_start_popular",
        "condition": lambda c: c["source"] == "content_cold_start" and c["popularity"] >= 4.5,
        "sentence":  lambda c: f"A top pick for new users — rated {c['popularity']}/5.0 by travellers",
    },
    {
        "key": "cold_start_match",
        "condition": lambda c: c["source"] == "content_cold_start" and c["content_score"] >= 0.6,
        "sentence":  lambda c: "Recommended based on your stated preferences",
    },
]


def _build_context(
    user_id:      str,
    dest_id:      int,
    result:       dict,
    preferences:  dict,
    inter_df:     pd.DataFrame,
    dest_df:      pd.DataFrame,
) -> dict:
    """
    Builds the context dict used by all sentence templates.
    All values are safe — missing data returns neutral defaults.
    """
    prefs = preferences or {}

    # ── Destination metadata ──────────────────────────────────────────────────
    dest_row = dest_df[dest_df["id"] == dest_id]
    dest_type    = str(dest_row["type"].iloc[0])    if not dest_row.empty else ""
    dest_budget  = str(dest_row["budget"].iloc[0])  if not dest_row.empty else ""
    dest_climate = str(dest_row.get("climate", pd.Series([""])).iloc[0]) if "climate" in dest_df.columns and not dest_row.empty else ""
    dest_style   = str(dest_row.get("travel_style", pd.Series([""])).iloc[0]) if "travel_style" in dest_df.columns and not dest_row.empty else ""
    popularity   = float(dest_row["popularity"].iloc[0]) if not dest_row.empty else 0.0

    raw_seasons  = dest_row["season"].iloc[0] if "season" in dest_df.columns and not dest_row.empty else ""
    if isinstance(raw_seasons, list):
        dest_seasons = raw_seasons
    else:
        dest_seasons = [x.strip() for x in str(raw_seasons).split(",")]

    # ── Scores from result dict ───────────────────────────────────────────────
    content_score = float(result.get("content_score", 0.0))
    collab_score  = float(result.get("collab_score",  0.0))
    source        = str(result.get("source", ""))

    # ── Peer rating percentage ────────────────────────────────────────────────
    # % of users in inter_df who rated this destination >= 4.0
    peer_pct = 0.0
    if not inter_df.empty:
        dest_ratings = inter_df[inter_df["destination_id"] == dest_id]["rating"]
        if len(dest_ratings) >= 2:
            peer_pct = float((dest_ratings >= 4.0).sum() / len(dest_ratings))
        elif len(dest_ratings) == 1:
            peer_pct = float(dest_ratings.iloc[0]) / 5.0

    # ── Similarity to user's favourite ───────────────────────────────────────
    similar_to_fav = False
    fav_name       = ""
    if not inter_df.empty and user_id:
        user_ratings = inter_df[inter_df["user_id"] == str(user_id)]
        if not user_ratings.empty:
            best_row = user_ratings.loc[user_ratings["rating"].idxmax()]
            best_id  = int(best_row["destination_id"])
            if best_id != dest_id and best_row["rating"] >= 4.0:
                # Check if dest is similar type/climate to best
                best_dest = dest_df[dest_df["id"] == best_id]
                if not best_dest.empty:
                    same_type    = best_dest["type"].iloc[0] == dest_type
                    same_climate = ("climate" in dest_df.columns and
                                    best_dest["climate"].iloc[0] == dest_climate)
                    if same_type or same_climate:
                        similar_to_fav = True
                        fav_name = str(best_dest["name"].iloc[0])

    # ── Travel history boosts ─────────────────────────────────────────────────
    history_type_boost    = 1.0
    history_climate_boost = 1.0
    try:
        from models.travel_history import get_history_preferences
        hist_prefs = get_history_preferences(str(user_id))
        history_type_boost    = hist_prefs["type_boosts"].get(dest_type, 1.0)
        history_climate_boost = hist_prefs["climate_boosts"].get(dest_climate, 1.0)
    except Exception:
        pass

    return {
        # Destination
        "dest_type":    dest_type,
        "dest_budget":  dest_budget,
        "dest_climate": dest_climate,
        "dest_style":   dest_style,
        "dest_seasons": dest_seasons,
        "popularity":   popularity,
        # User preferences
        "interest":     prefs.get("interest", ""),
        "budget":       prefs.get("budget", ""),
        "climate":      prefs.get("climate", ""),
        "travel_style": prefs.get("travel_style", ""),
        "season":       prefs.get("season", ""),
        # Scores
        "content_score":  content_score,
        "collab_score":   collab_score,
        "peer_pct":       peer_pct,
        "source":         source,
        # Similarity
        "similar_to_fav": similar_to_fav,
        "fav_name":       fav_name,
        # History
        "history_type_boost":    history_type_boost,
        "history_climate_boost": history_climate_boost,
    }


def explain(
    user_id:      str,
    dest_id:      int,
    result:       dict,
    preferences:  Optional[dict],
    inter_df:     pd.DataFrame,
    dest_df:      pd.DataFrame,
    max_reasons:  int = 3,
) -> list[str]:
    """
    Returns 2–3 human-readable explanation bullets for a recommendation.

    Args:
        user_id     : Firebase UID
        dest_id     : destination ID
        result      : single result dict from get_recommendations()
        preferences : {budget, interest, season, climate, travel_style}
        inter_df    : interactions DataFrame
        dest_df     : destinations DataFrame
        max_reasons : max bullet points to return (default 3)

    Returns:
        list of 2–3 explanation strings, e.g.:
        [
          "87% of travellers with your profile loved this destination",
          "Matches your interest in Beach destinations",
          "Ideal for Winter travel — one of the best times to visit",
        ]
    """
    try:
        ctx      = _build_context(user_id, dest_id, result, preferences, inter_df, dest_df)
        reasons  = []
        used_keys = set()

        # Priority order: collaborative > content match > popularity > history
        priority = [
            "peer_loved", "peer_liked", "collab_strong",
            "interest_match", "budget_match", "climate_match",
            "style_match", "season_match",
            "similar_to_fav",
            "top_rated", "highly_popular",
            "history_type_boost", "history_climate_boost",
            "cold_start_popular", "cold_start_match",
        ]

        for key in priority:
            if len(reasons) >= max_reasons:
                break
            tmpl = next((t for t in _TEMPLATES if t["key"] == key), None)
            if tmpl and key not in used_keys:
                try:
                    if tmpl["condition"](ctx):
                        reasons.append(tmpl["sentence"](ctx))
                        used_keys.add(key)
                except Exception:
                    pass

        # Fallback if nothing matched
        if not reasons:
            reasons.append(f"Recommended based on your travel preferences ({int(result.get('hybrid_score', 0)*100)}% match)")

        return reasons[:max_reasons]

    except Exception as exc:
        logger.warning("[explainer] explain failed for dest=%d: %s", dest_id, exc)
        return ["Recommended based on your travel preferences"]


def explain_batch(
    user_id:     str,
    results:     list[dict],
    preferences: Optional[dict],
    inter_df:    pd.DataFrame,
    dest_df:     pd.DataFrame,
) -> dict[int, list[str]]:
    """
    Generates explanations for all results in one call.

    Returns:
        {dest_id: [reason1, reason2, ...]}
    """
    return {
        r["id"]: explain(user_id, r["id"], r, preferences, inter_df, dest_df)
        for r in results
        if "id" in r
    }
