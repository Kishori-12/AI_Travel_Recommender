"""
models/collaborative.py
=======================
Collaborative filtering using the Surprise library (SVD).

Data sources
------------
  Primary   : data/interactions.csv  (user_id, destination_id, rating)
  Secondary : Firestore  ratings + wishlist  (implicit 3.0)

Model
-----
  Algorithm : SVD  (Singular Value Decomposition)  via scikit-surprise
  Saved as  : models/collab_model.pkl

Cold-start
----------
  If user_id is unknown to the model, predict() returns the global mean rating.
  The hybrid layer detects this and falls back to content-based only.

Public API
----------
  train_and_save()                    → trains SVD, saves pickle
  recommend_for_user(user_id, top_n)  → list[int]  destination IDs
  get_all_collab_scores(user_id)      → dict[int, float]  predicted ratings
  is_known_user(user_id)              → bool
"""

import os
import pickle
import logging

import numpy as np
import pandas as pd

logger     = logging.getLogger(__name__)
MODEL_PATH = os.path.join(os.path.dirname(__file__), "collab_model.pkl")
_BASE      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTER_CSV  = os.path.join(_BASE, "data", "interactions.csv")
ALL_DEST_IDS = list(range(1, 111))
_cache     = None


# ── Data loading ──────────────────────────────────────────────────────────────
def _load_interactions() -> pd.DataFrame:
    """
    Loads interaction data from CSV first, then merges Firestore data if available.
    Returns DataFrame with columns: user_id, destination_id, rating
    """
    frames = []

    # CSV source
    if os.path.exists(INTER_CSV):
        df_csv = pd.read_csv(INTER_CSV)
        df_csv["destination_id"] = df_csv["destination_id"].astype(int)
        df_csv["rating"]         = df_csv["rating"].astype(float)
        frames.append(df_csv)
        logger.info("[collaborative] Loaded %d rows from CSV", len(df_csv))

    # Firestore source (optional — won't crash if unavailable)
    try:
        from firebase_config import db
        rows = []
        for doc in db.collection("ratings").stream():
            d = doc.to_dict()
            if d.get("user_id") and d.get("destination_id"):
                rows.append({
                    "user_id":        str(d["user_id"]),
                    "destination_id": int(d["destination_id"]),
                    "rating":         float(d.get("rating", 3.0)),
                })
        for doc in db.collection("wishlist").stream():
            d = doc.to_dict()
            if d.get("user_id") and d.get("destination_id"):
                rows.append({
                    "user_id":        str(d["user_id"]),
                    "destination_id": int(d["destination_id"]),
                    "rating":         3.0,   # implicit signal
                })
        if rows:
            frames.append(pd.DataFrame(rows))
            logger.info("[collaborative] Loaded %d rows from Firestore", len(rows))
    except Exception as exc:
        logger.debug("[collaborative] Firestore unavailable: %s", exc)

    if not frames:
        return pd.DataFrame(columns=["user_id", "destination_id", "rating"])

    combined = pd.concat(frames, ignore_index=True)
    # Keep max rating per (user, destination) pair
    combined = (
        combined.groupby(["user_id", "destination_id"], as_index=False)["rating"]
        .max()
    )
    return combined


# ── Train & persist ───────────────────────────────────────────────────────────
def train_and_save() -> dict:
    """
    Trains numpy SVD on interaction data and saves model to collab_model.pkl.
    Run from:  python scripts/train_collab.py
    """
    df = _load_interactions()
    if len(df) < 5:
        raise ValueError(f"Only {len(df)} interactions. Need at least 5.")

    logger.info("[collaborative] Training numpy SVD on %d interactions ...", len(df))

    matrix = df.pivot_table(
        index="user_id", columns="destination_id",
        values="rating", aggfunc="mean"
    ).fillna(0)

    users = list(matrix.index)
    items = list(matrix.columns)
    R     = matrix.values.astype(float)
    user_mean = R.mean(axis=1, keepdims=True)
    R_c  = R - user_mean
    k    = min(20, min(R.shape) - 1)
    U, sigma, Vt = np.linalg.svd(R_c, full_matrices=False)
    R_approx = U[:, :k] @ np.diag(sigma[:k]) @ Vt[:k, :] + user_mean

    payload = {
        "R_approx":    R_approx,
        "users":       users,
        "items":       items,
        "known_users": users,
        "interactions": df,
        "global_mean": float(df["rating"].mean()),
    }
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(payload, f)

    logger.info("[collaborative] Saved  users=%d  interactions=%d", len(users), len(df))
    return payload


# ── Load (cached) ─────────────────────────────────────────────────────────────
def _load_model() -> dict:
    global _cache
    if _cache is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "collab_model.pkl not found. "
                "Run:  python scripts/train_collab.py"
            )
        with open(MODEL_PATH, "rb") as f:
            _cache = pickle.load(f)
    return _cache


# ── Public API ────────────────────────────────────────────────────────────────
def is_known_user(user_id: str) -> bool:
    """Returns True if user_id exists in the trained model."""
    try:
        payload = _load_model()
        return user_id in payload["known_users"]
    except Exception:
        return False


def get_all_collab_scores(user_id: str) -> dict[int, float]:
    """
    Returns {dest_id: predicted_rating} for ALL destinations using numpy SVD.
    Returns global mean for unknown users.
    """
    try:
        payload     = _load_model()
        R_approx    = payload["R_approx"]
        users       = payload["users"]
        items       = payload["items"]
        global_mean = payload["global_mean"]

        if user_id not in users:
            return {int(did): global_mean for did in items}

        u_idx = users.index(user_id)
        return {int(items[i]): float(R_approx[u_idx, i]) for i in range(len(items))}

    except Exception as exc:
        logger.warning("[collaborative] Score error: %s — using global mean", exc)
        try:
            payload = _load_model()
            return {did: payload["global_mean"] for did in payload.get("items", ALL_DEST_IDS)}
        except Exception:
            return {did: 3.0 for did in ALL_DEST_IDS}


def recommend_for_user(user_id: str, top_n: int = 5) -> list[int]:
    """
    Returns top_n destination IDs for user_id, excluding already-seen ones.
    Falls back to [5, 2, 9, 1, 3] if model is unavailable.
    """
    try:
        payload      = _load_model()
        interactions = payload["interactions"]

        seen   = set(
            interactions[interactions["user_id"] == user_id]["destination_id"].tolist()
        )
        unseen = [d for d in ALL_DEST_IDS if d not in seen] or ALL_DEST_IDS

        scores = get_all_collab_scores(user_id)
        ranked = sorted(
            [(did, scores[did]) for did in unseen],
            key=lambda x: x[1], reverse=True
        )
        return [did for did, _ in ranked[:top_n]]

    except Exception as exc:
        logger.warning("[collaborative] recommend_for_user failed: %s", exc)
        return [5, 2, 9, 1, 3, 94, 93, 81, 64, 34][:top_n]
