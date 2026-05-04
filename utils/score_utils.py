"""
utils/score_utils.py
Shared normalization and scoring helpers used across ML models.
"""

import numpy as np


def minmax_normalize(scores: dict) -> dict:
    """Min-max normalize {id: score} dict to [0, 1]."""
    if not scores:
        return scores
    vals   = list(scores.values())
    lo, hi = min(vals), max(vals)
    rng    = hi - lo if hi != lo else 1e-9
    return {k: (v - lo) / rng for k, v in scores.items()}


def weighted_combine(score_weight_pairs: list) -> dict:
    """
    Combine multiple normalized score dicts with weights.

    Args:
        score_weight_pairs: [(scores_dict, weight), ...]

    Returns:
        {id: combined_score}

    Example:
        weighted_combine([(content_scores, 0.4), (collab_scores, 0.6)])
    """
    all_ids = set()
    for scores, _ in score_weight_pairs:
        all_ids.update(scores.keys())

    combined = {}
    for id_ in all_ids:
        combined[id_] = sum(
            scores.get(id_, 0.0) * weight
            for scores, weight in score_weight_pairs
        )
    return combined


def rank_by_score(scores: dict, top_n: int = None, exclude: set = None) -> list:
    """
    Sort {id: score} dict descending and return list of ids.

    Args:
        scores  : {id: score}
        top_n   : limit results
        exclude : set of ids to skip

    Returns:
        list of ids sorted by score descending
    """
    exclude = exclude or set()
    ranked  = sorted(
        [(id_, s) for id_, s in scores.items() if id_ not in exclude],
        key=lambda x: x[1],
        reverse=True
    )
    result = [id_ for id_, _ in ranked]
    return result[:top_n] if top_n else result
