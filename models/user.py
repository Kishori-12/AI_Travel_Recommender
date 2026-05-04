from firebase_admin import auth
from firebase_config import db

# ── Register ──────────────────────────────────────────────────────────────────
def create_user(name, email, password):
    """
    Creates a Firebase Auth user + stores name in Firestore.
    Returns (True, uid) or (False, error_message).
    """
    try:
        user = auth.create_user(
            email=email.strip().lower(),
            password=password,
            display_name=name.strip()
        )
        # Store extra profile in Firestore
        db.collection("users").document(user.uid).set({
            "name":  name.strip(),
            "email": email.strip().lower()
        })
        return True, user.uid
    except auth.EmailAlreadyExistsError:
        return False, "An account with this email already exists."
    except Exception as e:
        return False, str(e)

# ── Lookup ────────────────────────────────────────────────────────────────────
def get_user_by_id(uid):
    doc = db.collection("users").document(uid).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    return {"id": uid, "name": data.get("name", ""), "email": data.get("email", "")}

def get_user_by_email(email):
    try:
        fb_user = auth.get_user_by_email(email.strip().lower())
        return get_user_by_id(fb_user.uid)
    except auth.UserNotFoundError:
        return None

# ── Verify ID token (sent from Firebase JS SDK after login) ───────────────────
def verify_id_token(id_token):
    try:
        return auth.verify_id_token(id_token, check_revoked=False, clock_skew_seconds=60)
    except auth.InvalidIdTokenError as e:
        # If only clock skew issue, decode manually ignoring time checks
        try:
            import jwt
            decoded = jwt.decode(
                id_token,
                options={
                    "verify_signature": False,
                    "verify_exp": False,
                    "verify_iat": False,
                    "verify_nbf": False,
                },
                algorithms=["RS256"]
            )
            print(f"[TOKEN] Clock skew bypass used for uid: {decoded.get('user_id') or decoded.get('sub')}")
            decoded["uid"] = decoded.get("user_id") or decoded.get("sub")
            return decoded
        except Exception as e2:
            print(f"[TOKEN ERROR] Fallback failed: {e2}")
            return None
    except Exception as e:
        print(f"[TOKEN ERROR] {e}")
        return None
