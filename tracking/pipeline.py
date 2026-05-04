"""
tracking/pipeline.py
====================
Weekly retraining pipeline for the hybrid recommendation model.

What it does
------------
1. Loads explicit ratings from data/interactions.csv
2. Loads implicit ratings derived from behavioral events (last 7 days)
3. Merges both, resolving conflicts by taking the max rating
4. Retrains the numpy SVD collaborative model on the merged dataset
5. Invalidates all in-process caches in hybrid_ml.py
6. Writes a run report to data/pipeline_runs.jsonl

Schedule
--------
Run this script weekly via:
  - Windows Task Scheduler:  python tracking/pipeline.py
  - Cron (Linux/Mac):        0 3 * * 0 python /path/to/tracking/pipeline.py
  - APScheduler (in-process): see bottom of this file

Usage
-----
  python tracking/pipeline.py              # manual run
  python tracking/pipeline.py --days 14   # use last 14 days of events
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime, timezone

import numpy as np
import pandas as pd

# ── Ensure project root is on path ────────────────────────────────────────────
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tracking.events_db import get_implicit_ratings, get_event_stats, init_events_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("pipeline")

_BASE      = _ROOT
INTER_CSV  = os.path.join(_BASE, "data", "interactions.csv")
REPORT_LOG = os.path.join(_BASE, "data", "pipeline_runs.jsonl")


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Load data
# ═══════════════════════════════════════════════════════════════════════════════

def load_explicit_ratings() -> pd.DataFrame:
    """Loads data/interactions.csv (user_id, destination_id, rating)."""
    if not os.path.exists(INTER_CSV):
        logger.warning("[pipeline] interactions.csv not found — starting fresh")
        return pd.DataFrame(columns=["user_id", "destination_id", "rating"])
    df = pd.read_csv(INTER_CSV)
    df["destination_id"] = df["destination_id"].astype(int)
    df["rating"]         = df["rating"].astype(float)
    df["user_id"]        = df["user_id"].astype(str)
    logger.info("[pipeline] Explicit ratings loaded: %d rows", len(df))
    return df


def load_implicit_ratings(days: int = 7) -> pd.DataFrame:
    """
    Converts behavioral events into implicit ratings.
    Returns DataFrame with columns: user_id, destination_id, rating
    """
    df = get_implicit_ratings(days=days)
    logger.info("[pipeline] Implicit ratings derived: %d rows (last %d days)", len(df), days)
    return df


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Merge explicit + implicit
# ═══════════════════════════════════════════════════════════════════════════════

def merge_ratings(explicit: pd.DataFrame, implicit: pd.DataFrame) -> pd.DataFrame:
    """
    Merges explicit and implicit ratings.

    Conflict resolution: take the MAX rating per (user_id, destination_id).
    This means an explicit 5-star always wins over a weak implicit signal,
    but a strong implicit signal (e.g. booking intent) can upgrade a low rating.

    Returns merged DataFrame with columns: user_id, destination_id, rating
    """
    if explicit.empty and implicit.empty:
        return pd.DataFrame(columns=["user_id", "destination_id", "rating"])

    combined = pd.concat([explicit, implicit], ignore_index=True)
    merged   = (
        combined
        .groupby(["user_id", "destination_id"], as_index=False)["rating"]
        .max()
    )
    logger.info(
        "[pipeline] Merged: %d explicit + %d implicit → %d unique (user, dest) pairs",
        len(explicit), len(implicit), len(merged)
    )
    return merged


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Retrain numpy SVD
# ═══════════════════════════════════════════════════════════════════════════════

def retrain_svd(merged: pd.DataFrame) -> dict:
    """
    Retrains the numpy truncated SVD on the merged interaction matrix.

    Returns the new model dict (same format as hybrid_ml._svd_cache["model"]).
    Raises ValueError if there are fewer than 5 interactions.
    """
    if len(merged) < 5:
        raise ValueError(
            f"Only {len(merged)} interactions after merge. "
            "Need at least 5 to retrain."
        )

    matrix = merged.pivot_table(
        index="user_id", columns="destination_id",
        values="rating", aggfunc="mean"
    ).fillna(0)

    users     = list(matrix.index)
    items     = list(matrix.columns)
    R         = matrix.values.astype(float)
    user_mean = R.mean(axis=1, keepdims=True)
    R_c       = R - user_mean

    k = min(20, min(R.shape) - 1)
    U, sigma, Vt = np.linalg.svd(R_c, full_matrices=False)
    R_approx = U[:, :k] @ np.diag(sigma[:k]) @ Vt[:k, :] + user_mean

    model = {
        "R_approx":    R_approx,
        "users":       users,
        "items":       items,
        "user_mean":   user_mean.flatten(),
        "global_mean": float(merged["rating"].mean()),
    }
    logger.info(
        "[pipeline] SVD retrained  users=%d  items=%d  k=%d  global_mean=%.2f",
        len(users), len(items), k, model["global_mean"]
    )
    return model


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 4 — Persist merged ratings + invalidate caches
# ═══════════════════════════════════════════════════════════════════════════════

def persist_merged(merged: pd.DataFrame):
    """Overwrites interactions.csv with the merged dataset."""
    merged.to_csv(INTER_CSV, index=False)
    logger.info("[pipeline] interactions.csv updated with %d rows", len(merged))


def invalidate_caches(new_model: dict):
    """
    Pushes the new SVD model directly into hybrid_ml's in-process cache,
    so the running Flask app uses it immediately without a restart.
    """
    try:
        import models.hybrid_ml as hml
        hml._svd_cache.clear()
        hml._svd_cache.update({
            "key":         len(new_model["users"]) * 1000 + len(new_model["items"]),
            "model":       new_model,
            "known_users": new_model["users"],
        })
        hml._data_cache.clear()
        hml._content_cache.clear()
        logger.info("[pipeline] In-process caches invalidated")
    except Exception as exc:
        logger.warning("[pipeline] Cache invalidation skipped (not in Flask process): %s", exc)


# ═══════════════════════════════════════════════════════════════════════════════
# STEP 5 — Report
# ═══════════════════════════════════════════════════════════════════════════════

def write_report(report: dict):
    """Appends a JSON run report to data/pipeline_runs.jsonl."""
    os.makedirs(os.path.dirname(REPORT_LOG), exist_ok=True)
    with open(REPORT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(report) + "\n")
    logger.info("[pipeline] Report written to %s", REPORT_LOG)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def run_pipeline(days: int = 7) -> dict:
    """
    Full retraining pipeline.

    Args:
        days : number of days of behavioral events to include

    Returns:
        report dict with run metadata and statistics
    """
    started_at = datetime.now(timezone.utc).isoformat()
    logger.info("=" * 60)
    logger.info("[pipeline] Starting weekly retrain  (events_window=%d days)", days)
    logger.info("=" * 60)

    report = {
        "started_at":    started_at,
        "events_window": days,
        "status":        "failed",
    }

    try:
        # ── 1. Load ───────────────────────────────────────────────────────────
        init_events_db()
        explicit = load_explicit_ratings()
        implicit = load_implicit_ratings(days=days)
        event_stats = get_event_stats(days=days)

        # ── 2. Merge ──────────────────────────────────────────────────────────
        merged = merge_ratings(explicit, implicit)

        if merged.empty:
            logger.warning("[pipeline] No interaction data — skipping retrain")
            report.update({"status": "skipped", "reason": "no_data"})
            write_report(report)
            return report

        # ── 3. Retrain ────────────────────────────────────────────────────────
        new_model = retrain_svd(merged)

        # ── 4. Persist + invalidate ───────────────────────────────────────────
        persist_merged(merged)
        invalidate_caches(new_model)

        # ── 5. Report ─────────────────────────────────────────────────────────
        report.update({
            "status":           "ok",
            "finished_at":      datetime.now(timezone.utc).isoformat(),
            "explicit_rows":    len(explicit),
            "implicit_rows":    len(implicit),
            "merged_rows":      len(merged),
            "unique_users":     merged["user_id"].nunique(),
            "unique_dests":     merged["destination_id"].nunique(),
            "global_mean":      round(new_model["global_mean"], 3),
            "svd_k":            len(new_model["users"]),
            "event_stats":      event_stats,
        })
        logger.info("[pipeline] ✓ Retrain complete  merged=%d  users=%d  dests=%d",
                    len(merged), merged["user_id"].nunique(), merged["destination_id"].nunique())

    except Exception as exc:
        logger.error("[pipeline] ✗ Pipeline failed: %s", exc, exc_info=True)
        report["error"] = str(exc)

    write_report(report)
    return report


# ═══════════════════════════════════════════════════════════════════════════════
# APScheduler integration (optional — runs inside Flask process)
# ═══════════════════════════════════════════════════════════════════════════════

def start_scheduler():
    """
    Starts a background APScheduler that runs the pipeline every Sunday at 03:00.
    Call this once from app.py after app is created:

        from tracking.pipeline import start_scheduler
        start_scheduler()

    Requires:  pip install apscheduler
    """
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        scheduler = BackgroundScheduler(timezone="UTC")
        scheduler.add_job(
            func=run_pipeline,
            trigger="cron",
            day_of_week="sun",
            hour=3,
            minute=0,
            id="weekly_retrain",
            replace_existing=True,
        )
        scheduler.start()
        logger.info("[pipeline] APScheduler started — weekly retrain every Sunday 03:00 UTC")
        return scheduler
    except ImportError:
        logger.warning("[pipeline] apscheduler not installed — scheduler not started. "
                       "Run: pip install apscheduler")
        return None


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the weekly recommendation retrain pipeline")
    parser.add_argument("--days", type=int, default=7,
                        help="Number of days of events to include (default: 7)")
    args   = parser.parse_args()
    result = run_pipeline(days=args.days)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "ok" else 1)
