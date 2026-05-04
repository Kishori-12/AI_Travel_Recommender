"""
scripts/train_collab.py
Trains SVD collaborative filtering model and saves collab_model.pkl

Usage:
    python scripts/train_collab.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from models.collaborative import train_and_save

if __name__ == "__main__":
    print("[*] Training collaborative filtering model (Matrix Factorization)...\n")
    train_and_save()
