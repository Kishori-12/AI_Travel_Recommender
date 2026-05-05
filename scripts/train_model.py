"""
scripts/train_model.py
Fetches destinations from CSV (primary) or Firestore, trains content-based model.

Usage:
    python scripts/train_model.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from models.content_based import train_and_save

if __name__ == "__main__":
    _BASE     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DEST_CSV  = os.path.join(_BASE, "data", "destinations.csv")

    if os.path.exists(DEST_CSV):
        import pandas as pd
        destinations = pd.read_csv(DEST_CSV).to_dict(orient="records")
        print(f"[*] Loaded {len(destinations)} destinations from CSV")
    else:
        from models.destination import get_all_destinations
        print("[*] Fetching destinations from Firestore...")
        destinations = get_all_destinations()
        print(f"   Found {len(destinations)} destinations")

    print(f"[*] Training content-based similarity model on {len(destinations)} destinations...")
    train_and_save(destinations)
    print("[OK] similarity_model.pkl saved")
