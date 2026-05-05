import os
import json
import pandas as pd
from firebase_config import db
from google.cloud.firestore_v1 import FieldFilter

_BASE     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST_CSV  = os.path.join(_BASE, "data", "destinations.csv")
_csv_cache: list = []  # cleared on restart — picks up image column automatically

def _load_csv_destinations() -> list:
    """Load all destinations from CSV, cached in memory."""
    global _csv_cache
    if _csv_cache:
        return _csv_cache
    if not os.path.exists(DEST_CSV):
        return []
    df = pd.read_csv(DEST_CSV)
    df["id"] = df["id"].astype(int)
    # Normalise season to list
    df["season"] = df["season"].apply(
        lambda s: [x.strip() for x in str(s).split(",")] if isinstance(s, str) else s
    )
    _csv_cache = df.to_dict(orient="records")
    return _csv_cache


# ── Destinations ──────────────────────────────────────────────────────────────
def get_all_destinations():
    """Returns all destinations — Firestore records merged with CSV rows."""
    # Fetch from Firestore
    firestore_docs = [{"id": int(d.id), **d.to_dict()} for d in db.collection("destinations").stream()]
    firestore_ids  = {d["id"] for d in firestore_docs}

    # Fill missing IDs from CSV
    csv_rows = [r for r in _load_csv_destinations() if r["id"] not in firestore_ids]

    all_dests = firestore_docs + csv_rows
    all_dests.sort(key=lambda d: d["id"])
    return all_dests


def get_destination_by_id(dest_id):
    # Try Firestore first
    doc = db.collection("destinations").document(str(dest_id)).get()
    if doc.exists:
        return {"id": int(doc.id), **doc.to_dict()}
    # Fall back to CSV
    for row in _load_csv_destinations():
        if row["id"] == int(dest_id):
            return dict(row)
    return None

def filter_destinations(budget=None, interest=None, season=None):
    ref = db.collection("destinations")
    if budget:
        ref = ref.where(filter=FieldFilter("budget", "==", budget))
    if interest:
        ref = ref.where(filter=FieldFilter("type", "==", interest))
    results = [{"id": int(d.id), **d.to_dict()} for d in ref.stream()]
    if season:
        results = [r for r in results if season in r.get("season", [])]
    return results

# ── Favorites (global) ────────────────────────────────────────────────────────
def get_favorites():
    favs = db.collection("favorites").stream()
    dest_ids = [f.to_dict().get("destination_id") for f in favs]
    results = []
    for did in dest_ids:
        d = get_destination_by_id(did)
        if d:
            results.append(d)
    return results

def toggle_favorite(dest_id):
    ref = db.collection("favorites").document(str(dest_id))
    if ref.get().exists:
        ref.delete()
        return "removed"
    ref.set({"destination_id": dest_id})
    return "added"

# ── Newsletter ────────────────────────────────────────────────────────────────
def add_newsletter(email):
    ref = db.collection("newsletter").document(email)
    if ref.get().exists:
        return False
    ref.set({"email": email})
    return True

# ── Wishlist (user-scoped) ────────────────────────────────────────────────────
def get_wishlist(user_id):
    docs = (
        db.collection("wishlist")
        .where(filter=FieldFilter("user_id", "==", user_id))
        .stream()
    )
    results = []
    for doc in docs:
        data = doc.to_dict()
        dest = get_destination_by_id(data["destination_id"])
        if dest:
            dest["added_at"] = str(data.get("added_at", ""))[:10]
            results.append(dest)
    return results

def toggle_wishlist(user_id, dest_id):
    doc_id = f"{user_id}_{dest_id}"
    ref    = db.collection("wishlist").document(doc_id)
    if ref.get().exists:
        ref.delete()
        return "removed"
    from google.cloud import firestore as _fs
    ref.set({
        "user_id":        user_id,
        "destination_id": dest_id,
        "added_at":       _fs.SERVER_TIMESTAMP
    })
    return "added"

def get_wishlist_ids(user_id):
    docs = (
        db.collection("wishlist")
        .where(filter=FieldFilter("user_id", "==", user_id))
        .stream()
    )
    return {d.to_dict()["destination_id"] for d in docs}

# ── Recent Searches (user-scoped) ─────────────────────────────────────────────
def save_search(user_id, budget, interest, season):
    from google.cloud import firestore as _fs
    db.collection("recent_searches").add({
        "user_id":     user_id,
        "budget":      budget,
        "interest":    interest,
        "season":      season,
        "searched_at": _fs.SERVER_TIMESTAMP
    })
    # Prune: keep only latest 10 per user (sort in Python)
    docs = list(
        db.collection("recent_searches")
        .where(filter=FieldFilter("user_id", "==", user_id))
        .stream()
    )
    docs.sort(key=lambda d: d.to_dict().get("searched_at") or 0, reverse=True)
    for old in docs[10:]:
        old.reference.delete()

def get_recent_searches(user_id):
    docs = list(
        db.collection("recent_searches")
        .where(filter=FieldFilter("user_id", "==", user_id))
        .stream()
    )
    results = []
    for d in docs:
        row = d.to_dict()
        row["searched_at"] = str(row.get("searched_at", ""))[:10]
        results.append(row)
    # Sort in Python — no Firestore index needed
    results.sort(key=lambda x: x["searched_at"], reverse=True)
    return results[:8]
