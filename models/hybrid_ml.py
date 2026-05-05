"""
models/hybrid_ml.py
===================
Production-ready Hybrid Recommendation System.

Combines:
  1. Content-Based Filtering  — user preferences × destination features
  2. Collaborative Filtering  — SVD matrix factorization (scikit-surprise)

Ensemble weights
----------------
  Warm user  : 30% content  +  70% collaborative
  Cold-start : 100% content  (no interaction history)

Data sources
------------
  data/destinations.csv   — destination feature catalogue
  data/interactions.csv   — user-destination ratings

Functions
---------
  load_data()                          → (dest_df, inter_df)
  content_based(dest_id, top_n)        → list[int]
  collaborative_filtering(user_id, top_n) → list[int]
  get_recommendations(user_id, top_n, preferences) → list[dict]

Install
-------
  pip install pandas scikit-learn scikit-surprise
"""

import os
import logging
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
_BASE     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST_CSV  = os.path.join(_BASE, "data", "destinations.csv")
INTER_CSV = os.path.join(_BASE, "data", "interactions.csv")

# ── Weights ───────────────────────────────────────────────────────────────────
COLLAB_W  = 0.70
CONTENT_W = 0.30

# ── Sample data (used when CSVs are absent) ───────────────────────────────────
_SAMPLE_DESTINATIONS = [
    {"id":1,  "name":"Goa Beaches",        "type":"Beach",     "budget":"Medium","popularity":4.8,"season_score":0.75,"budget_score":2,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"relaxation"},
    {"id":2,  "name":"Leh Ladakh",          "type":"Adventure", "budget":"High",  "popularity":4.9,"season_score":0.40,"budget_score":3,"season":"Summer",              "climate":"cold",      "travel_style":"adventure"},
    {"id":3,  "name":"Kerala Backwaters",   "type":"Nature",    "budget":"Medium","popularity":4.7,"season_score":0.65,"budget_score":2,"season":"Winter,Monsoon",      "climate":"tropical",  "travel_style":"relaxation"},
    {"id":4,  "name":"Jaipur",              "type":"Heritage",  "budget":"Low",   "popularity":4.6,"season_score":0.80,"budget_score":1,"season":"Winter,Spring",       "climate":"desert",    "travel_style":"cultural"},
    {"id":5,  "name":"Taj Mahal",           "type":"Heritage",  "budget":"Low",   "popularity":5.0,"season_score":0.90,"budget_score":1,"season":"Winter,Spring,Summer","climate":"desert",    "travel_style":"cultural"},
    {"id":6,  "name":"Shimla",              "type":"Adventure", "budget":"Medium","popularity":4.3,"season_score":0.55,"budget_score":2,"season":"Summer,Spring",       "climate":"cold",      "travel_style":"adventure"},
    {"id":7,  "name":"Varanasi",            "type":"Heritage",  "budget":"Low",   "popularity":4.5,"season_score":0.35,"budget_score":1,"season":"Winter",              "climate":"temperate", "travel_style":"cultural"},
    {"id":8,  "name":"Rishikesh",           "type":"Adventure", "budget":"Low",   "popularity":4.4,"season_score":0.60,"budget_score":1,"season":"Spring,Summer",       "climate":"temperate", "travel_style":"adventure"},
    {"id":9,  "name":"Andaman Islands",     "type":"Beach",     "budget":"High",  "popularity":4.8,"season_score":0.70,"budget_score":3,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"luxury"},
    {"id":10, "name":"Coorg",               "type":"Nature",    "budget":"Medium","popularity":4.2,"season_score":0.50,"budget_score":2,"season":"Monsoon,Winter",      "climate":"tropical",  "travel_style":"relaxation"},
    {"id":11, "name":"Manali",              "type":"Adventure", "budget":"Medium","popularity":4.6,"season_score":0.65,"budget_score":2,"season":"Summer,Spring",       "climate":"cold",      "travel_style":"adventure"},
    {"id":12, "name":"Udaipur",             "type":"Heritage",  "budget":"Medium","popularity":4.7,"season_score":0.80,"budget_score":2,"season":"Winter,Spring",       "climate":"desert",    "travel_style":"cultural"},
    {"id":13, "name":"Darjeeling",          "type":"Nature",    "budget":"Low",   "popularity":4.4,"season_score":0.60,"budget_score":1,"season":"Spring,Summer",       "climate":"cold",      "travel_style":"relaxation"},
    {"id":14, "name":"Mysore",              "type":"Heritage",  "budget":"Low",   "popularity":4.3,"season_score":0.75,"budget_score":1,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"cultural"},
    {"id":15, "name":"Ooty",                "type":"Nature",    "budget":"Low",   "popularity":4.2,"season_score":0.65,"budget_score":1,"season":"Spring,Summer",       "climate":"cold",      "travel_style":"relaxation"},
    {"id":16, "name":"Munnar",              "type":"Nature",    "budget":"Medium","popularity":4.5,"season_score":0.70,"budget_score":2,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"relaxation"},
    {"id":17, "name":"Hampi",               "type":"Heritage",  "budget":"Low",   "popularity":4.4,"season_score":0.80,"budget_score":1,"season":"Winter,Spring",       "climate":"desert",    "travel_style":"cultural"},
    {"id":18, "name":"Pondicherry",         "type":"Beach",     "budget":"Medium","popularity":4.3,"season_score":0.70,"budget_score":2,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"relaxation"},
    {"id":19, "name":"Spiti Valley",        "type":"Adventure", "budget":"High",  "popularity":4.7,"season_score":0.35,"budget_score":3,"season":"Summer",              "climate":"cold",      "travel_style":"adventure"},
    {"id":20, "name":"Ranthambore",         "type":"Nature",    "budget":"High",  "popularity":4.5,"season_score":0.65,"budget_score":3,"season":"Winter,Spring",       "climate":"desert",    "travel_style":"adventure"},
    {"id":60, "name":"Lakshadweep",         "type":"Beach",     "budget":"High",  "popularity":4.7,"season_score":0.70,"budget_score":3,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"luxury"},
    {"id":61, "name":"Auli",                "type":"Adventure", "budget":"Medium","popularity":4.5,"season_score":0.40,"budget_score":2,"season":"Winter,Spring",       "climate":"cold",      "travel_style":"adventure"},
    {"id":64, "name":"Tirupati",            "type":"Heritage",  "budget":"Low",   "popularity":4.8,"season_score":0.80,"budget_score":1,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"cultural"},
    {"id":71, "name":"Wayanad",             "type":"Nature",    "budget":"Medium","popularity":4.6,"season_score":0.65,"budget_score":2,"season":"Monsoon,Winter",      "climate":"tropical",  "travel_style":"relaxation"},
    {"id":74, "name":"Gokarna",             "type":"Beach",     "budget":"Low",   "popularity":4.4,"season_score":0.70,"budget_score":1,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"relaxation"},
    {"id":81, "name":"Kabini",              "type":"Nature",    "budget":"High",  "popularity":4.7,"season_score":0.65,"budget_score":3,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"adventure"},
    {"id":91, "name":"Ellora",              "type":"Heritage",  "budget":"Medium","popularity":4.6,"season_score":0.85,"budget_score":2,"season":"Winter,Spring",       "climate":"desert",    "travel_style":"cultural"},
    {"id":93, "name":"Kanha",               "type":"Nature",    "budget":"High",  "popularity":4.7,"season_score":0.65,"budget_score":3,"season":"Winter,Spring",       "climate":"temperate", "travel_style":"adventure"},
    {"id":94, "name":"Bandhavgarh",         "type":"Nature",    "budget":"High",  "popularity":4.8,"season_score":0.65,"budget_score":3,"season":"Winter,Spring",       "climate":"temperate", "travel_style":"adventure"},
    {"id":97, "name":"Sanchi",              "type":"Heritage",  "budget":"Low",   "popularity":4.3,"season_score":0.80,"budget_score":1,"season":"Winter,Spring",       "climate":"temperate", "travel_style":"cultural"},
    {"id":103,"name":"Konark",              "type":"Heritage",  "budget":"Low",   "popularity":4.5,"season_score":0.80,"budget_score":1,"season":"Winter,Spring",       "climate":"tropical",  "travel_style":"cultural"},
    {"id":106,"name":"Ziro Valley",         "type":"Nature",    "budget":"Medium","popularity":4.5,"season_score":0.45,"budget_score":2,"season":"Spring,Summer",       "climate":"cold",      "travel_style":"adventure"},
]

_SAMPLE_INTERACTIONS = [
    ("user_001",1,5),("user_001",3,4),("user_001",9,5),("user_001",18,4),("user_001",60,5),("user_001",74,4),
    ("user_002",2,5),("user_002",6,4),("user_002",8,5),("user_002",19,5),("user_002",61,4),("user_002",106,5),
    ("user_003",4,5),("user_003",5,5),("user_003",7,4),("user_003",17,4),("user_003",91,5),("user_003",103,4),
    ("user_004",3,5),("user_004",10,4),("user_004",16,5),("user_004",71,5),("user_004",81,4),("user_004",93,5),
    ("user_005",5,5),("user_005",4,4),("user_005",7,5),("user_005",12,5),("user_005",64,4),("user_005",97,5),
    ("user_006",2,4),("user_006",8,5),("user_006",11,5),("user_006",19,4),("user_006",61,5),("user_006",106,4),
    ("user_007",9,5),("user_007",1,5),("user_007",18,4),("user_007",60,5),("user_007",74,4),("user_007",86,5),
    ("user_008",7,5),("user_008",5,4),("user_008",22,5),("user_008",64,4),("user_008",97,5),("user_008",103,4),
    ("user_009",10,5),("user_009",3,4),("user_009",16,5),("user_009",71,4),("user_009",81,5),("user_009",94,4),
    ("user_010",1,4),("user_010",9,5),("user_010",11,5),("user_010",20,4),("user_010",93,5),("user_010",94,4),
    ("user_011",5,5),("user_011",7,5),("user_011",12,4),("user_011",91,5),("user_011",97,4),("user_011",103,5),
    ("user_012",6,5),("user_012",2,4),("user_012",19,5),("user_012",61,4),("user_012",106,5),("user_012",81,4),
]

# ── In-process caches ─────────────────────────────────────────────────────────
_data_cache:    dict = {}
_content_cache: dict = {}
_svd_cache:     dict = {}


# ═══════════════════════════════════════════════════════════════════════════════
# 1.  DATA LOADING
# ═══════════════════════════════════════════════════════════════════════════════

def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load destination features and user-interaction data.

    Priority:
        1. data/destinations.csv  +  data/interactions.csv
        2. Firestore  (if CSVs missing)
        3. Built-in sample data  (if both unavailable)

    Returns
    -------
        dest_df  : columns  id, name, type, budget, budget_score,
                            popularity, season_score
        inter_df : columns  user_id, destination_id, rating
    """
    global _data_cache

    # mtime-based cache invalidation
    try:
        dm = os.path.getmtime(DEST_CSV)
        im = os.path.getmtime(INTER_CSV)
    except FileNotFoundError:
        dm = im = 0

    if (dm, im) == _data_cache.get("mtime") and "dest_df" in _data_cache:
        return _data_cache["dest_df"], _data_cache["inter_df"]

    # ── Try CSV ───────────────────────────────────────────────────────────────
    try:
        dest_df  = pd.read_csv(DEST_CSV)
        inter_df = pd.read_csv(INTER_CSV)
        logger.info("[hybrid_ml] CSV loaded  dest=%d  inter=%d",
                    len(dest_df), len(inter_df))
    except FileNotFoundError:
        dest_df, inter_df = _load_from_firestore_or_sample()

    # Normalise types
    dest_df["id"]              = dest_df["id"].astype(int)
    inter_df["destination_id"] = inter_df["destination_id"].astype(int)
    inter_df["rating"]         = inter_df["rating"].astype(float)
    inter_df["user_id"]        = inter_df["user_id"].astype(str)

    _data_cache = {"dest_df": dest_df, "inter_df": inter_df, "mtime": (dm, im)}
    return dest_df, inter_df


def _load_from_firestore_or_sample() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Firestore integration point — falls back to sample data."""
    try:
        from firebase_config import db
        dest_rows, inter_rows = [], []

        for doc in db.collection("destinations").stream():
            d = doc.to_dict()
            dest_rows.append({
                "id":           int(doc.id),
                "name":         d.get("name", ""),
                "type":         d.get("type", ""),
                "budget":       d.get("budget", "Medium"),
                "budget_score": {"Low":1,"Medium":2,"High":3}.get(d.get("budget","Medium"), 2),
                "popularity":   float(d.get("popularity", 3.0)),
                "season_score": 0.5,
            })
        for doc in db.collection("ratings").stream():
            d = doc.to_dict()
            if d.get("user_id") and d.get("destination_id"):
                inter_rows.append({
                    "user_id":        str(d["user_id"]),
                    "destination_id": int(d["destination_id"]),
                    "rating":         float(d.get("rating", 3.0)),
                })
        for doc in db.collection("wishlist").stream():
            d = doc.to_dict()
            if d.get("user_id") and d.get("destination_id"):
                inter_rows.append({
                    "user_id":        str(d["user_id"]),
                    "destination_id": int(d["destination_id"]),
                    "rating":         3.0,
                })

        if dest_rows:
            logger.info("[hybrid_ml] Firestore loaded  dest=%d  inter=%d",
                        len(dest_rows), len(inter_rows))
            return pd.DataFrame(dest_rows), pd.DataFrame(inter_rows) if inter_rows \
                   else pd.DataFrame(columns=["user_id","destination_id","rating"])

    except Exception as exc:
        logger.warning("[hybrid_ml] Firestore unavailable: %s", exc)

    # Final fallback: built-in sample data
    logger.info("[hybrid_ml] Using built-in sample data")
    dest_df  = pd.DataFrame(_SAMPLE_DESTINATIONS)
    inter_df = pd.DataFrame(_SAMPLE_INTERACTIONS,
                            columns=["user_id","destination_id","rating"])
    return dest_df, inter_df


# ═══════════════════════════════════════════════════════════════════════════════
# 2.  CONTENT-BASED FILTERING
# ═══════════════════════════════════════════════════════════════════════════════

def _build_content_matrix(dest_df: pd.DataFrame) -> tuple[np.ndarray, list[int]]:
    """
    Builds a rich feature matrix and cosine similarity matrix.

    Features
    --------
      type         → one-hot  (Beach, Adventure, Nature, Heritage)
      budget       → one-hot  (Low, Medium, High)
      climate      → one-hot  (tropical, cold, desert, temperate)  — if column present
      travel_style → one-hot  (adventure, relaxation, cultural, luxury, budget) — if present
      season       → multi-label binary  (Winter, Spring, Summer, Monsoon) — if present
      popularity   → MinMaxScaler [0, 1]

    Returns (sim_matrix [n×n], dest_id_list)
    """
    from sklearn.preprocessing import MultiLabelBinarizer as _MLB

    cache_key = tuple(sorted(dest_df["id"].tolist()))
    if cache_key == _content_cache.get("key"):
        return _content_cache["sim"], _content_cache["ids"]

    parts = []

    # One-hot: type (interest)
    parts.append(pd.get_dummies(dest_df["type"], prefix="type"))

    # One-hot: budget
    parts.append(pd.get_dummies(dest_df["budget"], prefix="budget"))

    # One-hot: climate (optional column)
    if "climate" in dest_df.columns:
        parts.append(pd.get_dummies(dest_df["climate"], prefix="climate"))

    # One-hot: travel_style (optional column)
    if "travel_style" in dest_df.columns:
        parts.append(pd.get_dummies(dest_df["travel_style"], prefix="style"))

    # Multi-label: season (optional column)
    if "season" in dest_df.columns:
        seasons = dest_df["season"].apply(
            lambda s: s if isinstance(s, list) else [x.strip() for x in str(s).split(",")]
        )
        mlb = _MLB()
        season_enc = pd.DataFrame(
            mlb.fit_transform(seasons),
            columns=[f"season_{s}" for s in mlb.classes_],
            index=dest_df.index,
        )
        parts.append(season_enc)

    # Numerical: popularity
    scaler = MinMaxScaler()
    pop = pd.DataFrame(
        scaler.fit_transform(dest_df[["popularity"]]),
        columns=["popularity"],
        index=dest_df.index,
    )
    parts.append(pop)

    features   = pd.concat(parts, axis=1).fillna(0).values.astype(float)
    sim_matrix = cosine_similarity(features)
    dest_ids   = dest_df["id"].tolist()

    _content_cache.update({"key": cache_key, "sim": sim_matrix, "ids": dest_ids})
    return sim_matrix, dest_ids


def content_based(dest_id: int, top_n: int = 5) -> list[int]:
    """
    Returns top_n destination IDs most similar to dest_id
    using cosine similarity on MinMaxScaled numerical features.

    Args:
        dest_id : anchor destination ID
        top_n   : number of results (self excluded)

    Returns:
        list[int] sorted by similarity descending
    """
    dest_df, _ = load_data()

    if dest_df.empty:
        return [i for i in range(1, 11) if i != dest_id][:top_n]

    sim_matrix, dest_ids = _build_content_matrix(dest_df)

    if dest_id not in dest_ids:
        logger.warning("[content_based] id %d not found", dest_id)
        return [i for i in dest_ids if i != dest_id][:top_n]

    idx    = dest_ids.index(dest_id)
    scores = sorted(enumerate(sim_matrix[idx]), key=lambda x: x[1], reverse=True)
    return [dest_ids[i] for i, _ in scores if dest_ids[i] != dest_id][:top_n]


def _get_content_scores_all(dest_id: int, dest_df: pd.DataFrame) -> dict[int, float]:
    """Returns {dest_id: cosine_similarity} for all destinations."""
    sim_matrix, dest_ids = _build_content_matrix(dest_df)
    if dest_id not in dest_ids:
        return {did: 0.5 for did in dest_ids}
    idx = dest_ids.index(dest_id)
    return {dest_ids[i]: float(sim_matrix[idx][i]) for i in range(len(dest_ids))}


def _get_preference_scores(preferences: dict, dest_df: pd.DataFrame) -> dict[int, float]:
    """
    Scores destinations against explicit user preferences.

    Scoring weights (sum to 1.0)
    ----------------------------
      interest / type match  → +0.30
      budget match           → +0.25
      travel_style match     → +0.25
      climate match          → +0.10
      season match           → +0.10

    Returns {dest_id: score [0.0 – 1.0]}
    """
    budget       = preferences.get("budget")
    interest     = preferences.get("interest")      # maps to dest.type
    season       = preferences.get("season")
    climate      = preferences.get("climate")       # e.g. "tropical", "cold"
    travel_style = preferences.get("travel_style")  # e.g. "adventure", "cultural"

    scores = {}
    for _, row in dest_df.iterrows():
        did = int(row["id"])
        s   = 0.0
        if interest     and row.get("type")         == interest:
            s += 0.30
        if budget       and row.get("budget")       == budget:
            s += 0.25
        if travel_style and row.get("travel_style") == travel_style:
            s += 0.25
        if climate      and row.get("climate")      == climate:
            s += 0.10
        if season:
            dest_seasons = row.get("season", [])
            if isinstance(dest_seasons, str):
                dest_seasons = [x.strip() for x in dest_seasons.split(",")]
            if season in dest_seasons:
                s += 0.10
        scores[did] = s
    return scores


# ═══════════════════════════════════════════════════════════════════════════════
# 3.  COLLABORATIVE FILTERING  (scikit-surprise SVD)
# ═══════════════════════════════════════════════════════════════════════════════

def _train_svd(inter_df: pd.DataFrame):
    """
    Trains SVD using pure numpy (no C++ compiler required).
    Uses numpy.linalg.svd on the user-item matrix.
    """
    cache_key = len(inter_df)
    if cache_key == _svd_cache.get("key"):
        return _svd_cache["model"], _svd_cache["known_users"]

    # Build user-item matrix
    matrix = inter_df.pivot_table(
        index="user_id", columns="destination_id",
        values="rating", aggfunc="mean"
    ).fillna(0)

    users    = list(matrix.index)
    items    = list(matrix.columns)
    R        = matrix.values.astype(float)

    # Mean-center rows
    user_mean = R.mean(axis=1, keepdims=True)
    R_centered = R - user_mean

    # Truncated SVD via numpy
    k        = min(20, min(R.shape) - 1)
    U, sigma, Vt = np.linalg.svd(R_centered, full_matrices=False)
    U_k      = U[:, :k]
    sigma_k  = np.diag(sigma[:k])
    Vt_k     = Vt[:k, :]
    R_approx = U_k @ sigma_k @ Vt_k + user_mean

    model = {
        "R_approx":  R_approx,
        "users":     users,
        "items":     items,
        "user_mean": user_mean.flatten(),
        "global_mean": float(inter_df["rating"].mean()),
    }
    known_users = users
    _svd_cache.update({"key": cache_key, "model": model, "known_users": known_users})
    logger.info("[hybrid_ml] numpy SVD trained  users=%d  items=%d  k=%d",
                len(users), len(items), k)
    return model, known_users


def collaborative_filtering(user_id: str, top_n: int = 5) -> list[int]:
    """
    SVD-based collaborative filtering using pure numpy.

    Steps
    -----
      1. Build user-item matrix from interactions.csv
      2. Apply truncated SVD (numpy) to get reconstructed rating matrix
      3. Predict ratings for all unseen destinations
      4. Return top_n by predicted rating
    """
    _, inter_df = load_data()
    if inter_df.empty:
        return list(range(1, min(top_n + 1, 111)))

    model, known_users = _train_svd(inter_df)
    users   = model["users"]
    items   = model["items"]
    R_approx = model["R_approx"]

    seen = set(inter_df[inter_df["user_id"] == user_id]["destination_id"].tolist())

    if user_id not in users:
        # Cold-start: return most popular unseen
        pop = inter_df.groupby("destination_id")["rating"].mean().sort_values(ascending=False)
        return [int(i) for i in pop.index if i not in seen][:top_n]

    u_idx = users.index(user_id)
    preds = [
        (int(items[i]), float(R_approx[u_idx, i]))
        for i in range(len(items))
        if int(items[i]) not in seen
    ]
    preds.sort(key=lambda x: x[1], reverse=True)
    return [did for did, _ in preds[:top_n]]


def _get_collab_scores_all(
    user_id: str,
    inter_df: pd.DataFrame,
    dest_ids: list[int],
) -> dict[int, float]:
    """
    Returns {dest_id: predicted_rating} for all dest_ids using numpy SVD.
    Falls back to global mean for unknown users.
    """
    try:
        model, known_users = _train_svd(inter_df)
        users    = model["users"]
        items    = model["items"]
        R_approx = model["R_approx"]
        global_mean = model["global_mean"]

        if user_id not in users:
            return {did: global_mean for did in dest_ids}

        u_idx  = users.index(user_id)
        item_map = {int(items[i]): float(R_approx[u_idx, i]) for i in range(len(items))}
        return {did: item_map.get(did, global_mean) for did in dest_ids}

    except Exception as exc:
        logger.warning("[collaborative] Score error: %s", exc)
        global_mean = float(inter_df["rating"].mean()) if not inter_df.empty else 3.0
        return {did: global_mean for did in dest_ids}


# ═══════════════════════════════════════════════════════════════════════════════
# 4.  HYBRID COMBINER
# ═══════════════════════════════════════════════════════════════════════════════

def _minmax(scores: dict) -> dict:
    """Min-max normalise {id: score} → [0, 1]."""
    if not scores:
        return scores
    vals   = list(scores.values())
    lo, hi = min(vals), max(vals)
    rng    = hi - lo if hi != lo else 1e-9
    return {k: (v - lo) / rng for k, v in scores.items()}


def get_recommendations(
    user_id:        Optional[str]  = None,
    top_n:          int            = 5,
    preferences:    Optional[dict] = None,
    destination_id: Optional[int]  = None,
) -> list[dict]:
    """
    Main entry point — returns top_n personalised recommendations.

    Pipeline
    --------
    Warm user  (has interaction history):
        content_score  = cosine_sim(anchor_dest) OR preference_score
        collab_score   = SVD predicted rating
        final_score    = 0.30 * norm(content) + 0.70 * norm(collab)

    Cold-start (new user / no history):
        final_score    = 1.00 * norm(content)   ← preference-based

    Args:
        user_id        : user identifier (None → popularity fallback)
        top_n          : number of results
        preferences    : {budget, interest, season}  for content scoring
        destination_id : anchor for cosine content scoring (overrides preferences)

    Returns:
        list of dicts:
        [{id, name, type, budget, popularity,
          hybrid_score, content_score, collab_score, source}, ...]
    """
    preferences = preferences or {}
    dest_df, inter_df = load_data()

    if dest_df.empty:
        logger.error("[get_recommendations] No destination data")
        return []

    dest_ids = dest_df["id"].tolist()
    dest_map = {int(row["id"]): row for _, row in dest_df.iterrows()}

    # ── No user → popularity sort ─────────────────────────────────────────────
    if not user_id:
        logger.info("[get_recommendations] Guest — popularity fallback")
        top = dest_df.sort_values("popularity", ascending=False).head(top_n)
        return _build_output(top, {did: 0.0 for did in dest_ids}, {did: 0.0 for did in dest_ids}, {did: 0.0 for did in dest_ids}, "popularity_fallback")

    # ── Detect cold-start ─────────────────────────────────────────────────────
    user_inter    = inter_df[inter_df["user_id"] == str(user_id)]
    has_history   = not user_inter.empty
    cold_start    = not has_history

    # ── Content scores ────────────────────────────────────────────────────────
    if destination_id:
        raw_content = _get_content_scores_all(destination_id, dest_df)
    elif preferences:
        raw_content = _get_preference_scores(preferences, dest_df)
    elif has_history:
        # Use user's highest-rated destination as anchor
        best_id     = int(user_inter.loc[user_inter["rating"].idxmax(), "destination_id"])
        raw_content = _get_content_scores_all(best_id, dest_df)
    else:
        raw_content = {did: 0.5 for did in dest_ids}

    # ── Collaborative scores ──────────────────────────────────────────────────
    if cold_start:
        raw_collab = {did: 0.0 for did in dest_ids}
        cw, lw     = 1.0, 0.0
        source     = "content_cold_start"
        logger.info("[get_recommendations] Cold-start user=%s", user_id)
    else:
        raw_collab = _get_collab_scores_all(str(user_id), inter_df, dest_ids)
        cw, lw     = CONTENT_W, COLLAB_W
        source     = "hybrid_30_70"

    # ── Ensure all IDs present ────────────────────────────────────────────────
    for did in dest_ids:
        raw_content.setdefault(did, 0.0)
        raw_collab.setdefault(did, 0.0)

    # ── Normalise ─────────────────────────────────────────────────────────────
    norm_content = _minmax(raw_content)
    norm_collab  = _minmax(raw_collab)

    # ── Combine ───────────────────────────────────────────────────────────────
    hybrid_scores = {
        did: round(cw * norm_content.get(did, 0.0) +
                   lw * norm_collab.get(did, 0.0), 4)
        for did in dest_ids
    }

    # ── Exclude seen (ratings CSV) ──────────────────────────────────────────
    seen = set(user_inter["destination_id"].astype(int).tolist()) if has_history else set()
    candidates = {
        did: score for did, score in hybrid_scores.items()
        if did not in seen
    } or hybrid_scores

    # ── Apply travel history boosts / penalties / visited exclusion ───────────
    revisit_mode = preferences.get("revisit_mode", False) if preferences else False
    try:
        from models.travel_history import apply_history_to_scores
        candidates = apply_history_to_scores(
            scores=candidates,
            user_id=str(user_id),
            dest_map=dest_map,
            exclude_seen=True,
            revisit_mode=revisit_mode,
        ) or candidates
    except Exception as _he:
        logger.debug("[get_recommendations] history adjustment skipped: %s", _he)

    # ── Rank and build output ─────────────────────────────────────────────────
    ranked = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:top_n]

    results = []
    for did, h_score in ranked:
        row = dest_map.get(did)
        if row is None:
            continue
        results.append({
            "id":            int(row["id"]),
            "name":          str(row.get("name", "")),
            "type":          str(row.get("type", "")),
            "budget":        str(row.get("budget", "")),
            "popularity":    float(row.get("popularity", 0)),
            "hybrid_score":  h_score,
            "content_score": round(norm_content.get(did, 0.0), 4),
            "collab_score":  round(norm_collab.get(did, 0.0), 4),
            "source":        source,
            "history_adjusted": revisit_mode,
        })

    logger.info("[get_recommendations] user=%s  source=%s  results=%d",
                user_id, source, len(results))

    # ── Attach explanations ──────────────────────────────────────────────────────────
    try:
        from models.explainer import explain_batch
        explanations = explain_batch(
            user_id=str(user_id),
            results=results,
            preferences=preferences,
            inter_df=inter_df,
            dest_df=dest_df,
        )
        for r in results:
            r["reasons"] = explanations.get(r["id"], [])
    except Exception as _ex:
        logger.debug("[get_recommendations] explanations skipped: %s", _ex)
        for r in results:
            r.setdefault("reasons", [])

    return results


def _build_output(df, norm_c, norm_l, hybrid, source) -> list[dict]:
    return [
        {
            "id":            int(row["id"]),
            "name":          str(row.get("name", "")),
            "type":          str(row.get("type", "")),
            "budget":        str(row.get("budget", "")),
            "popularity":    float(row.get("popularity", 0)),
            "hybrid_score":  round(hybrid.get(int(row["id"]), 0.0), 4),
            "content_score": round(norm_c.get(int(row["id"]), 0.0), 4),
            "collab_score":  round(norm_l.get(int(row["id"]), 0.0), 4),
            "source":        source,
        }
        for _, row in df.iterrows()
    ]


# ═══════════════════════════════════════════════════════════════════════════════
# 5.  RATING SUBMISSION  (persists new signal + invalidates caches)
# ═══════════════════════════════════════════════════════════════════════════════

def submit_rating(user_id: str, destination_id: int, rating: float) -> dict:
    """
    Persist a new user rating and invalidate in-process caches so the next
    call to get_recommendations() reflects the new signal immediately.

    Steps
    -----
    1. Validate rating range [1, 5]
    2. Append row to data/interactions.csv
    3. Write to Firestore ratings collection (if available)
    4. Invalidate _data_cache, _svd_cache, _content_cache

    Args:
        user_id        : string user identifier
        destination_id : int destination ID
        rating         : float 1.0 – 5.0

    Returns:
        {"status": "ok", "message": str}  or  {"status": "error", "message": str}
    """
    global _data_cache, _svd_cache, _content_cache

    # ── Validate ──────────────────────────────────────────────────────────────
    rating = float(rating)
    if not (1.0 <= rating <= 5.0):
        return {"status": "error", "message": "Rating must be between 1 and 5"}

    # ── Append to CSV ─────────────────────────────────────────────────────────
    try:
        new_row = pd.DataFrame([{
            "user_id":        str(user_id),
            "destination_id": int(destination_id),
            "rating":         rating,
        }])
        header = not os.path.exists(INTER_CSV)
        new_row.to_csv(INTER_CSV, mode="a", header=header, index=False)
        logger.info("[submit_rating] Appended  user=%s  dest=%d  rating=%.1f",
                    user_id, destination_id, rating)
    except Exception as exc:
        logger.warning("[submit_rating] CSV write failed: %s", exc)

    # ── Write to Firestore ────────────────────────────────────────────────────
    try:
        from firebase_config import db
        from google.cloud import firestore as _fs
        doc_id = f"{user_id}_{destination_id}"
        db.collection("ratings").document(doc_id).set({
            "user_id":        str(user_id),
            "destination_id": int(destination_id),
            "rating":         rating,
            "rated_at":       _fs.SERVER_TIMESTAMP,
        })
    except Exception as exc:
        logger.debug("[submit_rating] Firestore write skipped: %s", exc)

    # ── Invalidate caches so next recommendation call uses fresh data ─────────
    _data_cache.clear()
    _svd_cache.clear()
    _content_cache.clear()

    return {
        "status":  "ok",
        "message": f"Rating {rating} saved for destination {destination_id}",
    }
