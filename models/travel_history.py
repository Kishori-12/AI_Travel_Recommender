"""
models/travel_history.py
========================
Travel History Tracker — stores past trips and infers deeper preferences.

Schema (SQLite — drop-in replace with PostgreSQL by swapping sqlite3 → psycopg2)
----------------------------------------------------------------------------------
  travel_history (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        TEXT    NOT NULL,
    destination_id INTEGER NOT NULL,
    dest_name      TEXT,
    dest_type      TEXT,                  -- Beach | Adventure | Nature | Heritage
    dest_climate   TEXT,                  -- tropical | cold | desert | temperate
    visit_date     TEXT,                  -- YYYY-MM-DD  (start of trip)
    end_date       TEXT,                  -- YYYY-MM-DD  (optional)
    rating         REAL,                  -- 1.0 – 5.0  (user's post-trip rating)
    notes          TEXT,                  -- free-text notes
    would_revisit  INTEGER DEFAULT 1,     -- 0 | 1  boolean
    created_at     TEXT    NOT NULL
  )

Preference Inference
--------------------
  get_history_preferences(user_id) analyses past trips and returns:
  {
    type_boosts    : {dest_type: boost_multiplier}   e.g. {"Beach": 1.3}
    type_penalties : {dest_type: penalty_multiplier} e.g. {"Heritage": 0.7}
    climate_boosts : {climate: multiplier}
    climate_penalties: {climate: multiplier}
    visited_ids    : set[int]   — destinations to exclude by default
    revisit_ids    : set[int]   — visited but would_revisit=True
  }

  Rules:
    avg_rating >= 4.0  → boost  that type/climate  by +0.25 per trip (max 1.5×)
    avg_rating <= 2.5  → penalise that type/climate by -0.20 per trip (min 0.5×)

Public API
----------
  init_history_db()
  log_trip(user_id, data)              → dict
  get_history(user_id)                 → list[dict]
  update_trip(trip_id, user_id, data)  → dict | None
  delete_trip(trip_id, user_id)        → bool
  get_history_preferences(user_id)     → dict
"""

import os
import sqlite3
import logging
from datetime import datetime, timezone
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)

_BASE   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(_BASE, "data", "travel_history.db")

# ── Schema ────────────────────────────────────────────────────────────────────
_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS travel_history (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        TEXT    NOT NULL,
    destination_id INTEGER NOT NULL,
    dest_name      TEXT    DEFAULT '',
    dest_type      TEXT    DEFAULT '',
    dest_climate   TEXT    DEFAULT '',
    visit_date     TEXT    DEFAULT '',
    end_date       TEXT    DEFAULT '',
    rating         REAL    DEFAULT NULL,
    notes          TEXT    DEFAULT '',
    would_revisit  INTEGER DEFAULT 1,
    created_at     TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_th_user   ON travel_history(user_id);
CREATE INDEX IF NOT EXISTS idx_th_dest   ON travel_history(destination_id);
CREATE INDEX IF NOT EXISTS idx_th_rating ON travel_history(rating);
"""

# Preference inference weights
_BOOST_PER_GOOD_TRIP    = 0.25   # added per trip with avg_rating >= 4.0
_PENALTY_PER_BAD_TRIP   = 0.20   # subtracted per trip with avg_rating <= 2.5
_MAX_BOOST              = 1.50   # cap multiplier at 1.5×
_MIN_PENALTY            = 0.50   # floor multiplier at 0.5×
_GOOD_RATING_THRESHOLD  = 4.0
_BAD_RATING_THRESHOLD   = 2.5


# ── Init ──────────────────────────────────────────────────────────────────────
def init_history_db():
    """Creates the travel_history table if it doesn't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(_CREATE_SQL)
    conn.commit()
    conn.close()
    logger.info("[travel_history] DB initialised at %s", DB_PATH)


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def _row_to_dict(row) -> dict:
    d = dict(row)
    d["would_revisit"] = bool(d.get("would_revisit", 1))
    return d


# ── Destination metadata helper ───────────────────────────────────────────────
def _dest_meta(destination_id: int) -> dict:
    """Fetches dest name, type, climate from Firestore or CSV fallback."""
    try:
        from models.destination import get_destination_by_id
        dest = get_destination_by_id(destination_id)
        if dest:
            return {
                "dest_name":    dest.get("name", ""),
                "dest_type":    dest.get("type", ""),
                "dest_climate": dest.get("climate", ""),
            }
    except Exception:
        pass
    # CSV fallback
    try:
        dest_csv = os.path.join(_BASE, "data", "destinations.csv")
        df = pd.read_csv(dest_csv)
        row = df[df["id"] == destination_id]
        if not row.empty:
            r = row.iloc[0]
            return {
                "dest_name":    str(r.get("name", "")),
                "dest_type":    str(r.get("type", "")),
                "dest_climate": str(r.get("climate", "")),
            }
    except Exception:
        pass
    return {"dest_name": "", "dest_type": "", "dest_climate": ""}


# ── CRUD ──────────────────────────────────────────────────────────────────────
def log_trip(user_id: str, data: dict) -> dict:
    """
    Logs a past trip to travel_history.

    Args:
        user_id : Firebase UID
        data    : {
            destination_id : int   (required)
            visit_date     : str   YYYY-MM-DD
            end_date       : str   YYYY-MM-DD  (optional)
            rating         : float 1-5         (optional)
            notes          : str               (optional)
            would_revisit  : bool              (default True)
        }

    Returns:
        Saved trip dict with id and auto-filled dest metadata.
    """
    dest_id = int(data.get("destination_id", 0))
    if not dest_id:
        raise ValueError("destination_id is required")

    rating = data.get("rating")
    if rating is not None:
        rating = float(rating)
        if not (1.0 <= rating <= 5.0):
            raise ValueError("rating must be between 1 and 5")

    meta = _dest_meta(dest_id)
    now  = datetime.now(timezone.utc).isoformat()

    row = (
        str(user_id),
        dest_id,
        meta["dest_name"],
        meta["dest_type"],
        meta["dest_climate"],
        str(data.get("visit_date", "")),
        str(data.get("end_date", "")),
        rating,
        str(data.get("notes", "")),
        1 if data.get("would_revisit", True) else 0,
        now,
    )

    conn = _conn()
    cur  = conn.execute("""
        INSERT INTO travel_history
          (user_id, destination_id, dest_name, dest_type, dest_climate,
           visit_date, end_date, rating, notes, would_revisit, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, row)
    conn.commit()
    trip_id = cur.lastrowid
    conn.close()

    logger.info("[travel_history] Logged trip id=%d user=%s dest=%d", trip_id, user_id, dest_id)
    return get_trip(trip_id, user_id)


def get_trip(trip_id: int, user_id: str) -> Optional[dict]:
    """Returns a single trip by id, scoped to user_id."""
    conn = _conn()
    row  = conn.execute(
        "SELECT * FROM travel_history WHERE id=? AND user_id=?",
        (trip_id, str(user_id))
    ).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def get_history(user_id: str, limit: int = 50) -> list[dict]:
    """Returns all trips for a user, newest first."""
    conn = _conn()
    rows = conn.execute(
        "SELECT * FROM travel_history WHERE user_id=? ORDER BY visit_date DESC, created_at DESC LIMIT ?",
        (str(user_id), limit)
    ).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def update_trip(trip_id: int, user_id: str, data: dict) -> Optional[dict]:
    """
    Updates an existing trip. Only provided fields are updated.
    Returns updated trip dict or None if not found.
    """
    trip = get_trip(trip_id, user_id)
    if not trip:
        return None

    allowed = {"visit_date", "end_date", "rating", "notes", "would_revisit"}
    updates = {k: v for k, v in data.items() if k in allowed}

    if "rating" in updates and updates["rating"] is not None:
        updates["rating"] = float(updates["rating"])
        if not (1.0 <= updates["rating"] <= 5.0):
            raise ValueError("rating must be between 1 and 5")

    if "would_revisit" in updates:
        updates["would_revisit"] = 1 if updates["would_revisit"] else 0

    if not updates:
        return trip

    set_clause = ", ".join(f"{k}=?" for k in updates)
    values     = list(updates.values()) + [trip_id, str(user_id)]

    conn = _conn()
    conn.execute(
        f"UPDATE travel_history SET {set_clause} WHERE id=? AND user_id=?",
        values
    )
    conn.commit()
    conn.close()
    return get_trip(trip_id, user_id)


def delete_trip(trip_id: int, user_id: str) -> bool:
    """Deletes a trip. Returns True if deleted, False if not found."""
    conn = _conn()
    cur  = conn.execute(
        "DELETE FROM travel_history WHERE id=? AND user_id=?",
        (trip_id, str(user_id))
    )
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# ── Preference Inference ──────────────────────────────────────────────────────
def get_history_preferences(user_id: str) -> dict:
    """
    Analyses travel history to infer preference boosts and penalties.

    Algorithm
    ---------
    For each (dest_type, climate) combination in history:
      - Compute average rating across all trips to that type/climate
      - avg >= 4.0 → boost  multiplier += 0.25 per trip (capped at 1.5)
      - avg <= 2.5 → penalty multiplier -= 0.20 per trip (floored at 0.5)

    Returns
    -------
    {
      type_boosts     : {dest_type: float}   multipliers > 1.0
      type_penalties  : {dest_type: float}   multipliers < 1.0
      climate_boosts  : {climate: float}
      climate_penalties: {climate: float}
      visited_ids     : list[int]   all visited destination IDs
      revisit_ids     : list[int]   visited + would_revisit=True
      inferred_prefs  : {           summary for content scoring
          preferred_types   : list[str]   types with boost > 1.1
          avoided_types     : list[str]   types with penalty < 0.9
          preferred_climates: list[str]
          avoided_climates  : list[str]
      }
    }
    """
    history = get_history(user_id, limit=200)

    if not history:
        return {
            "type_boosts": {}, "type_penalties": {},
            "climate_boosts": {}, "climate_penalties": {},
            "visited_ids": [], "revisit_ids": [],
            "inferred_prefs": {
                "preferred_types": [], "avoided_types": [],
                "preferred_climates": [], "avoided_climates": [],
            },
        }

    df = pd.DataFrame(history)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

    visited_ids = list({int(r["destination_id"]) for r in history})
    revisit_ids = list({
        int(r["destination_id"]) for r in history
        if r.get("would_revisit")
    })

    def _compute_multipliers(group_col: str):
        boosts, penalties = {}, {}
        rated = df[df["rating"].notna() & (df[group_col] != "")]
        if rated.empty:
            return boosts, penalties

        for val, grp in rated.groupby(group_col):
            avg   = grp["rating"].mean()
            count = len(grp)
            if avg >= _GOOD_RATING_THRESHOLD:
                m = min(_MAX_BOOST, 1.0 + _BOOST_PER_GOOD_TRIP * count)
                boosts[val] = round(m, 3)
            elif avg <= _BAD_RATING_THRESHOLD:
                m = max(_MIN_PENALTY, 1.0 - _PENALTY_PER_BAD_TRIP * count)
                penalties[val] = round(m, 3)
        return boosts, penalties

    type_boosts,    type_penalties    = _compute_multipliers("dest_type")
    climate_boosts, climate_penalties = _compute_multipliers("dest_climate")

    return {
        "type_boosts":      type_boosts,
        "type_penalties":   type_penalties,
        "climate_boosts":   climate_boosts,
        "climate_penalties": climate_penalties,
        "visited_ids":      visited_ids,
        "revisit_ids":      revisit_ids,
        "inferred_prefs": {
            "preferred_types":    [t for t in type_boosts    if type_boosts[t]    > 1.1],
            "avoided_types":      [t for t in type_penalties if type_penalties[t] < 0.9],
            "preferred_climates": [c for c in climate_boosts    if climate_boosts[c]    > 1.1],
            "avoided_climates":   [c for c in climate_penalties if climate_penalties[c] < 0.9],
        },
    }


# ── Apply history to recommendation scores ────────────────────────────────────
def apply_history_to_scores(
    scores:       dict[int, float],
    user_id:      str,
    dest_map:     dict,
    exclude_seen: bool = True,
    revisit_mode: bool = False,
) -> dict[int, float]:
    """
    Adjusts hybrid recommendation scores using travel history.

    Steps
    -----
    1. Exclude visited destinations (unless revisit_mode=True)
    2. Boost scores for destination types/climates the user loved
    3. Penalise scores for types/climates the user rated poorly

    Args:
        scores       : {dest_id: hybrid_score}
        user_id      : Firebase UID
        dest_map     : {dest_id: dest_row_dict}  from destinations.csv / Firestore
        exclude_seen : if True, remove visited IDs from candidates
        revisit_mode : if True, include visited IDs (override exclude_seen)

    Returns:
        Adjusted {dest_id: score} dict
    """
    prefs = get_history_preferences(user_id)

    visited = set(prefs["visited_ids"])
    revisit = set(prefs["revisit_ids"])

    type_mult    = {**prefs["type_boosts"],    **prefs["type_penalties"]}
    climate_mult = {**prefs["climate_boosts"], **prefs["climate_penalties"]}

    adjusted = {}
    for did, score in scores.items():
        # ── Exclusion logic ───────────────────────────────────────────────────
        if did in visited and not revisit_mode:
            if exclude_seen and did not in revisit:
                continue   # skip visited, non-revisit destinations
            # revisit candidates get a small penalty (already seen)
            score *= 0.85

        # ── Type multiplier ───────────────────────────────────────────────────
        dest = dest_map.get(did, {})
        dtype   = str(dest.get("type",    dest.get("dest_type",    "")))
        climate = str(dest.get("climate", dest.get("dest_climate", "")))

        if dtype   in type_mult:
            score *= type_mult[dtype]
        if climate in climate_mult:
            score *= climate_mult[climate]

        adjusted[did] = round(score, 4)

    return adjusted
