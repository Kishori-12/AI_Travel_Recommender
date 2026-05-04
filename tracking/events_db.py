"""
tracking/events_db.py
=====================
SQLite-backed event store for implicit user feedback signals.

Schema
------
  events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type     TEXT    NOT NULL,   -- dwell_time | wishlist | share | ctr | booking_intent
    destination_id INTEGER,
    user_id        TEXT,
    session_id     TEXT,
    page_url       TEXT,
    dwell_seconds  REAL,               -- only for dwell_time events
    action         TEXT,               -- wishlist: "added" | "removed"
    platform       TEXT,               -- share: "whatsapp" | "twitter" | ...
    position       INTEGER,            -- ctr: rank position in recommendation list
    rec_source     TEXT,               -- ctr: "hybrid" | "content" | ...
    button_label   TEXT,               -- booking_intent: button text
    ts             TEXT    NOT NULL,   -- ISO-8601 client timestamp
    received_at    TEXT    NOT NULL    -- server-side ISO-8601
  )

PostgreSQL migration note
-------------------------
Replace sqlite3 with psycopg2 and change:
  - DB_PATH → connection string
  - INTEGER PRIMARY KEY AUTOINCREMENT → SERIAL PRIMARY KEY
  - TEXT → VARCHAR / TIMESTAMPTZ as appropriate
  Everything else stays identical.

Public API
----------
  init_events_db()
  insert_events(events: list[dict])
  get_events_since(days: int) → pd.DataFrame
  get_implicit_ratings(days: int) → pd.DataFrame   ← used by pipeline
"""

import os
import sqlite3
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import pandas as pd

logger  = logging.getLogger(__name__)
_BASE   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(_BASE, "data", "events.db")

# ── Signal → implicit rating weights ─────────────────────────────────────────
# These weights convert raw events into a 1-5 implicit rating score.
# Tune these based on your domain knowledge.
SIGNAL_WEIGHTS = {
    "dwell_time":     0.0,   # handled separately via dwell_seconds
    "ctr":            1.0,
    "wishlist":       3.0,   # "added" only; "removed" subtracts
    "share":          2.5,
    "booking_intent": 4.5,
}
DWELL_WEIGHT_PER_SEC = 0.05   # 20 seconds dwell ≈ 1.0 point
DWELL_CAP            = 2.0    # max contribution from dwell


# ── Schema ────────────────────────────────────────────────────────────────────
_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type     TEXT    NOT NULL,
    destination_id INTEGER,
    user_id        TEXT,
    session_id     TEXT,
    page_url       TEXT,
    dwell_seconds  REAL,
    action         TEXT,
    platform       TEXT,
    position       INTEGER,
    rec_source     TEXT,
    button_label   TEXT,
    ts             TEXT    NOT NULL,
    received_at    TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_user    ON events(user_id);
CREATE INDEX IF NOT EXISTS idx_events_dest    ON events(destination_id);
CREATE INDEX IF NOT EXISTS idx_events_type    ON events(event_type);
CREATE INDEX IF NOT EXISTS idx_events_recv    ON events(received_at);
"""


def init_events_db():
    """Creates the events table if it doesn't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(_CREATE_SQL)
    conn.commit()
    conn.close()
    logger.info("[events_db] Initialised at %s", DB_PATH)


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ── Write ─────────────────────────────────────────────────────────────────────
def insert_events(events: list[dict]) -> int:
    """
    Batch-inserts a list of event dicts.
    Unknown keys are silently ignored.
    Returns number of rows inserted.
    """
    if not events:
        return 0

    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for e in events:
        if not e.get("event_type") or not e.get("ts"):
            continue
        rows.append((
            str(e["event_type"]),
            int(e["destination_id"])  if e.get("destination_id") else None,
            str(e["user_id"])         if e.get("user_id")        else None,
            str(e.get("session_id", "")),
            str(e.get("page_url",   "")),
            float(e["dwell_seconds"]) if e.get("dwell_seconds")  else None,
            str(e.get("action",       "")),
            str(e.get("platform",     "")),
            int(e["position"])        if e.get("position") is not None else None,
            str(e.get("rec_source",   "")),
            str(e.get("button_label", "")),
            str(e["ts"]),
            now,
        ))

    if not rows:
        return 0

    conn = _get_conn()
    conn.executemany("""
        INSERT INTO events
          (event_type, destination_id, user_id, session_id, page_url,
           dwell_seconds, action, platform, position, rec_source,
           button_label, ts, received_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, rows)
    conn.commit()
    conn.close()
    logger.debug("[events_db] Inserted %d events", len(rows))
    return len(rows)


# ── Read ──────────────────────────────────────────────────────────────────────
def get_events_since(days: int = 7) -> pd.DataFrame:
    """Returns all events from the last `days` days as a DataFrame."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    conn   = _get_conn()
    df     = pd.read_sql_query(
        "SELECT * FROM events WHERE received_at >= ?", conn, params=(cutoff,)
    )
    conn.close()
    return df


def get_implicit_ratings(days: int = 7) -> pd.DataFrame:
    """
    Aggregates raw events into implicit ratings per (user_id, destination_id).

    Scoring formula
    ---------------
      score = Σ signal_weight(event_type)
            + min(dwell_seconds * DWELL_WEIGHT_PER_SEC, DWELL_CAP)
            - 3.0  (wishlist "removed")

    Score is then clipped to [1, 5] and rounded to 1 decimal.

    Returns DataFrame with columns: user_id, destination_id, rating
    Only rows where user_id IS NOT NULL are returned.
    """
    df = get_events_since(days)
    if df.empty or "user_id" not in df.columns:
        return pd.DataFrame(columns=["user_id", "destination_id", "rating"])

    # Drop anonymous events
    df = df[df["user_id"].notna() & (df["user_id"] != "")]
    df = df[df["destination_id"].notna()]
    df["destination_id"] = df["destination_id"].astype(int)

    scores = {}

    for _, row in df.iterrows():
        key  = (str(row["user_id"]), int(row["destination_id"]))
        etype = row["event_type"]

        if etype == "dwell_time":
            secs = float(row["dwell_seconds"] or 0)
            scores[key] = scores.get(key, 0.0) + min(secs * DWELL_WEIGHT_PER_SEC, DWELL_CAP)

        elif etype == "wishlist":
            delta = SIGNAL_WEIGHTS["wishlist"] if row.get("action") == "added" else -3.0
            scores[key] = scores.get(key, 0.0) + delta

        elif etype in SIGNAL_WEIGHTS:
            scores[key] = scores.get(key, 0.0) + SIGNAL_WEIGHTS[etype]

    if not scores:
        return pd.DataFrame(columns=["user_id", "destination_id", "rating"])

    rows = [
        {"user_id": uid, "destination_id": did,
         "rating": round(max(1.0, min(5.0, score)), 1)}
        for (uid, did), score in scores.items()
    ]
    return pd.DataFrame(rows)


def get_event_stats(days: int = 7) -> dict:
    """Returns a summary dict of event counts by type for the last N days."""
    df = get_events_since(days)
    if df.empty:
        return {}
    return df.groupby("event_type").size().to_dict()
