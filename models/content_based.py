"""
models/content_based.py
=======================
Content-based filtering using destination feature vectors.

Features
--------
  Categorical  : type, budget          → one-hot encoded
  Multi-label  : season                → MultiLabelBinarizer
  Numerical    : popularity            → MinMaxScaler

Similarity    : cosine similarity (sklearn)
Persistence   : pickle  →  models/similarity_model.pkl

Public API
----------
  train_and_save(destinations)          → saves model to disk
  get_similar_destinations(id, top_n)   → list[int]
  get_all_content_scores(id)            → dict[int, float]
"""

import os
import pickle
import logging

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, MultiLabelBinarizer
from sklearn.metrics.pairwise import cosine_similarity

logger     = logging.getLogger(__name__)
MODEL_PATH = os.path.join(os.path.dirname(__file__), "similarity_model.pkl")
_cache     = None   # in-process model cache


# ── Feature engineering ───────────────────────────────────────────────────────
def _build_feature_matrix(destinations: list) -> tuple[np.ndarray, list[int]]:
    """
    Builds a normalised feature matrix from a list of destination dicts.

    Encoding
    --------
      type       → one-hot  (Beach, Adventure, Nature, Heritage)
      budget     → one-hot  (Low, Medium, High)
      season     → multi-label binary  (Winter, Spring, Summer, Monsoon)
      popularity → MinMaxScaler [0, 1]

    Returns
    -------
      (feature_matrix [n × f], dest_id_list)
    """
    df = pd.DataFrame(destinations)
    df["id"] = df["id"].astype(int)

    # One-hot: type
    type_dummies   = pd.get_dummies(df["type"],   prefix="type")

    # One-hot: budget
    budget_dummies = pd.get_dummies(df["budget"], prefix="budget")

    # Multi-label: season  (list from Firestore, or comma-separated string from CSV)
    seasons = df["season"].apply(
        lambda s: s if isinstance(s, list) else [x.strip() for x in str(s).split(",")]
    )
    mlb            = MultiLabelBinarizer()
    season_encoded = pd.DataFrame(
        mlb.fit_transform(seasons),
        columns=[f"season_{s}" for s in mlb.classes_],
        index=df.index,
    )

    # Numerical: popularity  → MinMaxScaler
    scaler = MinMaxScaler()
    pop    = pd.DataFrame(
        scaler.fit_transform(df[["popularity"]]),
        columns=["popularity"],
        index=df.index,
    )

    features = pd.concat(
        [type_dummies, budget_dummies, season_encoded, pop], axis=1
    ).fillna(0)

    return features.values.astype(float), df["id"].tolist()


# ── Train & persist ───────────────────────────────────────────────────────────
def train_and_save(destinations: list) -> dict:
    """
    Builds cosine similarity matrix and saves to similarity_model.pkl.
    Call from  scripts/train_model.py  after seeding Firestore.

    Args:
        destinations : list of destination dicts (from Firestore or CSV)

    Returns:
        model dict  {dest_ids, sim_matrix}
    """
    global _cache
    features, dest_ids = _build_feature_matrix(destinations)
    sim_matrix         = cosine_similarity(features)

    model = {"dest_ids": dest_ids, "sim_matrix": sim_matrix}
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    _cache = model

    logger.info("[content_based] Model saved  destinations=%d  features=%s",
                len(dest_ids), features.shape)
    return model


# ── Load (cached) ─────────────────────────────────────────────────────────────
def _load_model() -> dict:
    global _cache
    if _cache is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "similarity_model.pkl not found. "
                "Run:  python scripts/train_model.py"
            )
        with open(MODEL_PATH, "rb") as f:
            _cache = pickle.load(f)
    return _cache


# ── Public API ────────────────────────────────────────────────────────────────
def get_similar_destinations(destination_id: int, top_n: int = 5) -> list[int]:
    """
    Returns top_n destination IDs most similar to destination_id,
    sorted by cosine similarity descending (self excluded).
    """
    try:
        model    = _load_model()
        dest_ids = model["dest_ids"]
        sim_mat  = model["sim_matrix"]

        if destination_id not in dest_ids:
            logger.warning("[content_based] id %d not in model", destination_id)
            return [i for i in dest_ids if i != destination_id][:top_n]

        idx    = dest_ids.index(destination_id)
        scores = sorted(enumerate(sim_mat[idx]), key=lambda x: x[1], reverse=True)
        return [dest_ids[i] for i, _ in scores if dest_ids[i] != destination_id][:top_n]

    except FileNotFoundError:
        logger.warning("[content_based] Model missing — returning fallback IDs")
        return [i for i in range(1, 111) if i != destination_id][:top_n]


def get_all_content_scores(destination_id: int) -> dict[int, float]:
    """
    Returns {dest_id: cosine_similarity} for ALL destinations
    relative to destination_id. Used by the hybrid combiner.
    """
    try:
        model    = _load_model()
        dest_ids = model["dest_ids"]
        sim_mat  = model["sim_matrix"]

        if destination_id not in dest_ids:
            return {did: 0.5 for did in dest_ids}

        idx = dest_ids.index(destination_id)
        return {dest_ids[i]: float(sim_mat[idx][i]) for i in range(len(dest_ids))}

    except FileNotFoundError:
        return {i: 0.5 for i in range(1, 111)}
