import firebase_admin
from firebase_admin import credentials, auth, firestore
import os

# ── Initialize once ───────────────────────────────────────────────────────────
# Place your downloaded serviceAccountKey.json in the project root,
# OR set GOOGLE_APPLICATION_CREDENTIALS env var to its path.
_SA_PATH = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "serviceAccountKey.json")

if not firebase_admin._apps:
    cred = credentials.Certificate(_SA_PATH)
    firebase_admin.initialize_app(cred)

db = firestore.client()   # Firestore client
fa = auth                 # Firebase Auth shortcut