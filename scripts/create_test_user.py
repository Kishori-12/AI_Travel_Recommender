"""
scripts/create_test_user.py
Creates a test user in Firebase Auth + Firestore with known credentials.

Usage:
    python scripts/create_test_user.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from firebase_admin import auth
from firebase_config import db

TEST_USERS = [
    {"name": "Test User",    "email": "test@india.com",  "password": "test123"},
    {"name": "Aarav Sharma", "email": "aarav@india.com", "password": "aarav123"},
]

for u in TEST_USERS:
    try:
        user = auth.create_user(
            email=u["email"],
            password=u["password"],
            display_name=u["name"]
        )
        db.collection("users").document(user.uid).set({
            "name":  u["name"],
            "email": u["email"]
        })
        print(f"[+] Created  : {u['email']}  /  {u['password']}")
    except auth.EmailAlreadyExistsError:
        print(f"[=] Exists   : {u['email']}  /  {u['password']}")
    except Exception as e:
        print(f"[!] Failed   : {u['email']} -> {e}")

print("\nLogin credentials:")
print("------------------")
for u in TEST_USERS:
    print(f"  Email    : {u['email']}")
    print(f"  Password : {u['password']}")
    print()
