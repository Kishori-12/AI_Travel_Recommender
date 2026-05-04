"""
scripts/train_model.py
Fetches destinations from Firestore, trains content-based model, saves pickle.

Usage:
    python scripts/train_model.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from models.destination import get_all_destinations
from models.content_based import train_and_save

if __name__ == "__main__":
    print("[*] Fetching destinations from Firestore...")
    destinations = get_all_destinations()
    print(f"   Found {len(destinations)} destinations\n")

    print("[*] Training content-based similarity model...")
    train_and_save(destinations)
