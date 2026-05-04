import os
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from models.destination import (
    get_all_destinations, get_destination_by_id,
    filter_destinations, get_favorites, toggle_favorite, add_newsletter,
    get_wishlist, toggle_wishlist, get_wishlist_ids,
    save_search, get_recent_searches
)
from models.user import create_user, get_user_by_id, verify_id_token
from models.recommendation import get_recommendations
from models.content_based import get_similar_destinations
from models.collaborative import recommend_for_user
from models.trending import get_trending_destinations
from models.hybrid import get_hybrid_recommendations
from models.hybrid_ml import (
    get_recommendations as ml_get_recommendations,
    content_based as ml_content_based,
    collaborative_filtering as ml_collaborative_filtering,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

# ── Init event DB + travel history DB + optional weekly scheduler ────────────
from tracking.events_db import init_events_db
from tracking.pipeline  import start_scheduler
from models.travel_history import init_history_db
init_events_db()
init_history_db()
if os.environ.get("ENABLE_SCHEDULER", "false").lower() == "true":
    start_scheduler()

# ── Auth helpers ──────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def current_user():
    uid = session.get("user_id")
    return get_user_by_id(uid) if uid else None

@app.context_processor
def inject_user():
    from models.onboarding import is_onboarding_done
    user = current_user()
    onboarding_done = is_onboarding_done(user["id"]) if user else True
    return {"current_user": user, "onboarding_done": onboarding_done}

# ── Firebase session endpoint (called by JS after signInWithEmailAndPassword) ─
@app.route("/api/auth/session", methods=["POST"])
def create_session():
    body     = request.get_json(force=True)
    id_token = body.get("idToken", "")
    decoded  = verify_id_token(id_token)
    if not decoded:
        return jsonify({"error": "Invalid token"}), 401

    uid  = decoded["uid"]
    user = get_user_by_id(uid)

    if not user:
        from firebase_config import db
        name  = decoded.get("name", decoded.get("email", "User").split("@")[0])
        email = decoded.get("email", "")
        db.collection("users").document(uid).set({"name": name, "email": email})
        user = {"id": uid, "name": name, "email": email}

    session["user_id"] = uid

    from models.onboarding import is_onboarding_done
    needs_onboarding = not is_onboarding_done(uid)
    return jsonify({"status": "ok", "name": user["name"], "needs_onboarding": needs_onboarding})

@app.route("/api/auth/google", methods=["POST"])
def api_google_auth():
    body     = request.get_json(force=True)
    id_token = body.get("idToken", "")
    name     = body.get("name", "").strip()
    decoded  = verify_id_token(id_token)
    if not decoded:
        return jsonify({"error": "Invalid token"}), 401

    uid   = decoded["uid"]
    email = decoded.get("email", "")
    from firebase_config import db
    ref = db.collection("users").document(uid)
    if not ref.get().exists:
        ref.set({"name": name, "email": email})
    session["user_id"] = uid

    from models.onboarding import is_onboarding_done
    needs_onboarding = not is_onboarding_done(uid)
    return jsonify({"status": "ok", "name": name, "needs_onboarding": needs_onboarding})


@app.route("/api/auth/register", methods=["POST"])
def api_register():
    body     = request.get_json(force=True)
    id_token = body.get("idToken", "")
    name     = body.get("name", "").strip()
    decoded  = verify_id_token(id_token)
    if not decoded:
        return jsonify({"error": "Invalid token"}), 401

    uid = decoded["uid"]
    from firebase_config import db
    db.collection("users").document(uid).set({
        "name":  name,
        "email": decoded.get("email", "")
    })
    session["user_id"] = uid
    # New registrations always need onboarding
    return jsonify({"status": "ok", "name": name, "needs_onboarding": True})

# ── Onboarding ───────────────────────────────────────────────────────────────
@app.route("/onboarding", methods=["GET"])
@login_required
def onboarding():
    from models.onboarding import is_onboarding_done
    uid = session["user_id"]
    if is_onboarding_done(uid):
        flash("Your travel profile is already set up!", "info")
        return redirect(url_for("dashboard"))
    return render_template("onboarding.html")


@app.route("/api/onboarding", methods=["POST"])
@login_required
def api_save_onboarding():
    """
    Save user onboarding preferences.
    Body: all onboarding fields as JSON.
    Returns: {status, profile} or {error}
    """
    from models.onboarding import save_profile
    body = request.get_json(force=True) or {}
    try:
        profile = save_profile(session["user_id"], body)
        return jsonify({"status": "ok", "profile": profile})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Failed to save profile"}), 500


@app.route("/api/onboarding", methods=["GET"])
@login_required
def api_get_onboarding():
    """Returns the current user's onboarding profile."""
    from models.onboarding import get_profile
    profile = get_profile(session["user_id"])
    if not profile:
        return jsonify({"onboarding_done": False}), 404
    return jsonify(profile)


# ── Page routes ───────────────────────────────────────────────────────────────
@app.route("/register")
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login")
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    user         = current_user()
    uid          = user["id"]
    wishlist     = get_wishlist(uid)
    wishlist_ids = get_wishlist_ids(uid)
    recent       = get_recent_searches(uid)
    all_dests    = get_all_destinations()
    top          = sorted(all_dests, key=lambda d: d["popularity"], reverse=True)[:6]
    dest_map = {d["id"]: d for d in all_dests}
    ml_results   = ml_get_recommendations(user_id=uid, top_n=4)
    ml_source    = ml_results[0]["source"] if ml_results else "popularity_fallback"
    collab_picks = []
    for r in ml_results:
        dest = dest_map.get(r["id"])
        if dest:
            d = dict(dest)
            d["ml_source"]    = r.get("source", "")
            d["search_boost"] = r.get("search_boost", 1.0)
            d["hybrid_score"] = r.get("hybrid_score", 0.0)
            collab_picks.append(d)

    return render_template(
        "dashboard.html",
        user=user,
        wishlist=wishlist,
        wishlist_ids=wishlist_ids,
        recent_searches=recent,
        top_picks=top,
        all_destinations=all_dests,
        collab_picks=collab_picks,
        ml_source=ml_source,
    )

@app.route("/")
def home():
    top      = sorted(get_all_destinations(), key=lambda d: d["popularity"], reverse=True)[:6]
    raw_trending = get_trending_destinations(top_n=6)
    # Flatten underscore-prefixed keys so Jinja2 can access them safely
    trending = []
    trending_is_fallback = False
    for d in raw_trending:
        flat = dict(d)
        flat["trend_score"]    = d.get("_trending_score", 0)
        flat["trend_clicks"]   = (d.get("_trend_signals") or {}).get("clicks", 0)
        flat["trend_wishlist"] = (d.get("_trend_signals") or {}).get("wishlist", 0)
        flat["is_fallback"]    = d.get("_is_fallback", False)
        trending.append(flat)
    if trending:
        trending_is_fallback = trending[0]["is_fallback"]
    return render_template("index.html", destinations=top, trending=trending,
                           trending_is_fallback=trending_is_fallback)

@app.route("/recommend", methods=["GET", "POST"])
@login_required
def recommend():
    if request.method == "POST":
        data = {
            "budget":       request.form.get("budget",   "Medium"),
            "interest":     request.form.get("interest", "Heritage"),
            "season":       request.form.get("season",   "Winter"),
            "user_id":      session.get("user_id"),
            "revisit_mode": request.form.get("revisit", "0") == "1",
        }
        uid = session.get("user_id")
        if uid:
            save_search(uid, data["budget"], data["interest"], data["season"])
        results = get_recommendations(data)
        return render_template("recommend.html", results=results, form_data=data)
    revisit = request.args.get("revisit", "0") == "1"
    return render_template("recommend.html", results=None, form_data={"revisit_mode": revisit})

@app.route("/results")
@login_required
def results():
    budget   = request.args.get("budget")
    interest = request.args.get("interest")
    season   = request.args.get("season")
    uid      = session.get("user_id")
    if uid and any([budget, interest, season]):
        save_search(uid, budget, interest, season)
    data = filter_destinations(budget, interest, season)
    if not data:
        data = get_all_destinations()[:3]
        fallback = True
    else:
        fallback = False
    return render_template("results.html", destinations=data, fallback=fallback,
                           budget=budget, interest=interest, season=season)

@app.route("/destination/<int:dest_id>")
def destination_detail(dest_id):
    dest    = get_destination_by_id(dest_id)
    if not dest:
        flash("Destination not found.", "warning")
        return redirect(url_for("home"))
    uid         = session.get("user_id")
    in_wishlist = dest_id in get_wishlist_ids(uid) if uid else False
    similar_ids = get_similar_destinations(dest_id, top_n=3)
    all_dests   = {d["id"]: d for d in get_all_destinations()}
    similar     = [all_dests[i] for i in similar_ids if i in all_dests]
    back        = request.referrer or url_for("results")

    # Gap #5 — fetch user's existing rating so widget shows it pre-filled
    existing_rating = 0
    if uid:
        try:
            from firebase_config import db
            doc = db.collection("ratings").document(f"{uid}_{dest_id}").get()
            if doc.exists:
                existing_rating = int(doc.to_dict().get("rating", 0))
        except Exception:
            pass

    return render_template("destination.html",
                           dest=dest,
                           in_wishlist=in_wishlist,
                           similar=similar,
                           back=back,
                           existing_rating=existing_rating)

@app.route("/insights")
def insights():
    return render_template("insights.html", destinations=get_all_destinations())

@app.route("/favorites")
@login_required
def favorites_page():
    return render_template("favorites.html", destinations=get_favorites())

# ── REST API ──────────────────────────────────────────────────────────────────
@app.route("/api/destinations")
def api_destinations():
    budget   = request.args.get("budget")
    interest = request.args.get("interest")
    season   = request.args.get("season")
    data = filter_destinations(budget, interest, season) if any([budget, interest, season]) else get_all_destinations()
    return jsonify(data)

@app.route("/api/destinations/<int:dest_id>")
def api_destination_detail(dest_id):
    dest = get_destination_by_id(dest_id)
    return jsonify(dest) if dest else (jsonify({"error": "Not found"}), 404)

@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    """
    Hybrid ML + real-time enriched recommendation endpoint.

    Body (all optional):
        top_n            : int    (default 5)
        origin_iata      : str    departure airport  (default "BOM")
        travel_date      : str    YYYY-MM-DD         (default 30 days from now)
        safety_threshold : float  min safety score   (default 0.60)
        realtime         : bool   enable live enrichment (default true)

    Returns:
        {results: [...], count: int, realtime_enabled: bool}
    """
    from models.onboarding import get_profile, profile_to_preferences
    body    = request.get_json(force=True) or {}
    user_id = session.get("user_id")
    top_n   = int(body.get("top_n", 5))
    use_rt  = str(body.get("realtime", "true")).lower() != "false"

    # Get base ML recommendations
    prefs   = {}
    profile = get_profile(user_id) if user_id else None
    if profile:
        prefs = profile_to_preferences(profile)

    base_results = ml_get_recommendations(user_id=user_id, top_n=top_n)

    # Enrich with real-time signals if enabled
    if use_rt and base_results:
        try:
            from realtime.realtime_scorer import enrich_recommendations
            user_context = {
                "origin_iata":      body.get("origin_iata", "BOM"),
                "travel_date":      body.get("travel_date"),
                "budget_max":       profile.get("budget_max", 5000) if profile else 5000,
                "trip_duration":    profile.get("trip_duration", "week") if profile else "week",
                "climate":          profile.get("climate", "temperate") if profile else "temperate",
                "travel_style":     profile.get("travel_style", "cultural") if profile else "cultural",
                "safety_threshold": float(body.get("safety_threshold", 0.60)),
            }
            enriched = enrich_recommendations(base_results, user_context)
            return jsonify({"results": enriched, "count": len(enriched), "realtime_enabled": True})
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning("[api_recommend] Realtime enrichment failed: %s", exc)

    return jsonify({"results": base_results, "count": len(base_results), "realtime_enabled": False})


@app.route("/api/realtime/destination/<int:dest_id>")
def api_realtime_destination(dest_id):
    """
    Returns real-time flight price, weather, and safety data for a single destination.
    Used by the destination detail page.
    """
    from realtime.flight_client  import get_flight_price, DEST_IATA
    from realtime.weather_client import get_weather_summary, DEST_CITIES
    from realtime.advisory_client import get_full_advisory
    from models.onboarding import get_profile

    uid     = session.get("user_id")
    profile = get_profile(uid) if uid else {}

    origin      = request.args.get("origin", "BOM")
    travel_date = request.args.get("date",
                  (__import__("datetime").datetime.today() +
                   __import__("datetime").timedelta(days=30)).strftime("%Y-%m-%d"))

    iata     = DEST_IATA.get(dest_id)
    city_info = DEST_CITIES.get(dest_id)

    flight_price = None
    if iata:
        flight_price = get_flight_price(origin, iata, travel_date)

    weather = {}
    if city_info:
        weather = get_weather_summary(city_info[0], city_info[1])

    advisory = get_full_advisory(dest_id)

    return jsonify({
        "destination_id": dest_id,
        "flight":  {"price_inr": flight_price, "origin": origin, "date": travel_date},
        "weather": weather,
        "advisory": advisory,
    })


@app.route("/api/recommend/ml", methods=["GET", "POST"])
def api_recommend_ml():
    """
    Dedicated hybrid ML endpoint — full pipeline.

    GET  /api/recommend/ml?top_n=5
    POST /api/recommend/ml  body: { "top_n": 5 }

    Response:
    {
      "user_id": "...",
      "source":  "hybrid" | "content_cold_start" | "popularity_fallback",
      "count":   5,
      "results": [
        {
          "id", "name", "type", "budget", "popularity",
          "hybrid_score", "content_score", "collab_score", "source"
        }, ...
      ]
    }
    """
    if request.method == "POST":
        body  = request.get_json(force=True) or {}
        top_n = int(body.get("top_n", 5))
    else:
        top_n = int(request.args.get("top_n", 5))

    user_id = session.get("user_id")
    results = ml_get_recommendations(user_id=user_id, top_n=top_n)
    source  = results[0]["source"] if results else "no_data"

    return jsonify({
        "user_id": user_id,
        "source":  source,
        "count":   len(results),
        "results": results,
    })

@app.route("/api/wishlist/<int:dest_id>", methods=["POST"])
@login_required
def api_toggle_wishlist(dest_id):
    status = toggle_wishlist(session["user_id"], dest_id)
    return jsonify({"status": status, "destination_id": dest_id})

@app.route("/api/wishlist")
@login_required
def api_wishlist():
    return jsonify(get_wishlist(session["user_id"]))

@app.route("/api/favorites/<int:dest_id>", methods=["POST"])
def api_toggle_favorite(dest_id):
    return jsonify({"status": toggle_favorite(dest_id), "destination_id": dest_id})

@app.route("/api/favorites")
def api_favorites():
    return jsonify(get_favorites())

@app.route("/api/newsletter", methods=["POST"])
def api_newsletter():
    body  = request.get_json(force=True)
    email = body.get("email", "").strip()
    if not email or "@" not in email:
        return jsonify({"error": "Invalid email"}), 400
    ok = add_newsletter(email)
    return jsonify({"message": "Subscribed successfully!"}) if ok else (jsonify({"error": "Email already subscribed"}), 409)

# ── ML API endpoints ─────────────────────────────────────────────────────────
@app.route("/api/recommend/content", methods=["POST"])
def api_recommend_content():
    """Content-based: similar destinations to a given destination."""
    body   = request.get_json(force=True)
    dest_id = int(body.get("destination_id", 1))
    top_n   = int(body.get("top_n", 5))
    ids     = get_similar_destinations(dest_id, top_n=top_n)
    dests   = {d["id"]: d for d in get_all_destinations()}
    return jsonify([dests[i] for i in ids if i in dests])


@app.route("/api/recommend/collaborative", methods=["POST"])
@login_required
def api_recommend_collaborative():
    """Collaborative: SVD-based recommendations for logged-in user."""
    body   = request.get_json(force=True)
    top_n  = int(body.get("top_n", 5))
    uid    = session["user_id"]
    ids    = recommend_for_user(uid, top_n=top_n)
    dests  = {d["id"]: d for d in get_all_destinations()}
    return jsonify([dests[i] for i in ids if i in dests])


@app.route("/api/recommend/hybrid", methods=["POST"])
@login_required
def api_recommend_hybrid():
    """Hybrid: weighted content (0.4) + collaborative (0.6) for logged-in user."""
    body        = request.get_json(force=True)
    dest_id     = body.get("destination_id")
    top_n       = int(body.get("top_n", 5))
    uid         = session["user_id"]
    hybrid      = get_hybrid_recommendations(uid, destination_id=dest_id, top_n=top_n)
    dests       = {d["id"]: d for d in get_all_destinations()}
    results     = []
    for r in hybrid:
        dest = dests.get(r["destination_id"])
        if dest:
            results.append({**dest, "hybrid_score": r["final_score"]})
    return jsonify(results)


@app.route("/api/events", methods=["POST"])
def api_events():
    """
    Receives batched behavioral events from the frontend tracker.

    Body: { "events": [ {event_type, destination_id, user_id, ...}, ... ] }

    Accepts up to 50 events per request.
    Returns: { "stored": int, "status": "ok" }
    """
    from tracking.events_db import insert_events
    body   = request.get_json(force=True, silent=True) or {}
    events = body.get("events", [])
    if not isinstance(events, list):
        return jsonify({"error": "events must be a list"}), 400

    # Attach server-side user_id from session if client didn't send one
    uid = session.get("user_id")
    for e in events[:50]:   # hard cap at 50 per batch
        if not e.get("user_id") and uid:
            e["user_id"] = uid

    stored = insert_events(events[:50])
    return jsonify({"stored": stored, "status": "ok"})


@app.route("/api/pipeline/run", methods=["POST"])
@login_required
def api_run_pipeline():
    """
    Manually triggers the retraining pipeline.
    Admin-only in production — add role check as needed.
    Body: { "days": 7 }  (optional)
    """
    from tracking.pipeline import run_pipeline
    body  = request.get_json(force=True, silent=True) or {}
    days  = int(body.get("days", 7))
    report = run_pipeline(days=days)
    status = 200 if report.get("status") == "ok" else 500
    return jsonify(report), status


@app.route("/api/pipeline/stats")
@login_required
def api_pipeline_stats():
    """Returns event counts for the last 7 days."""
    from tracking.events_db import get_event_stats
    return jsonify(get_event_stats(days=7))


@app.route("/api/track", methods=["POST"])
def api_track():
    """
    Gap #1 — Click tracking.
    Called by JS on every destination page view.
    Writes to Firestore 'interactions' collection so trending.py
    _collect_click_scores() has real data to work with.
    Body: { "destination_id": int, "event": "view" | "click" }
    """
    body   = request.get_json(force=True) or {}
    dest_id = body.get("destination_id")
    event   = body.get("event", "view")
    if not dest_id:
        return jsonify({"status": "error"}), 400
    try:
        from firebase_config import db
        from google.cloud import firestore as _fs
        db.collection("interactions").add({
            "destination_id": int(dest_id),
            "event":          event,
            "user_id":        session.get("user_id"),
            "timestamp":      _fs.SERVER_TIMESTAMP,
        })
    except Exception:
        pass
    return jsonify({"status": "ok"})


@app.route("/api/trending")
def api_trending():
    """Trending destinations based on clicks, ratings, wishlist in last 7 days."""
    top_n    = int(request.args.get("top_n", 6))
    trending = get_trending_destinations(top_n=top_n)
    return jsonify(trending)


@app.route("/api/rate", methods=["POST"])
@login_required
def api_rate():
    """
    Submit a user rating for a destination.
    Body: { "destination_id": int, "rating": float (1-5) }
    Writes to Firestore ratings collection and appends to interactions.csv.
    """
    from models.hybrid_ml import submit_rating

    body           = request.get_json(force=True) or {}
    destination_id = body.get("destination_id")
    rating         = body.get("rating")

    if destination_id is None or rating is None:
        return jsonify({"status": "error", "message": "destination_id and rating required"}), 400

    result = submit_rating(
        user_id=session["user_id"],
        destination_id=int(destination_id),
        rating=float(rating),
    )
    return jsonify(result), (200 if result["status"] == "ok" else 400)


@app.route("/api/explain/<int:dest_id>")
@login_required
def api_explain(dest_id):
    """
    GET /api/explain/<dest_id>
    Returns 2-3 human-readable explanation bullets for why this destination
    was recommended to the current user.

    Query params:
        budget, interest, season, climate, travel_style  (optional overrides)
    """
    from models.explainer import explain
    from models.hybrid_ml import load_data
    from models.onboarding import get_profile, profile_to_preferences

    uid     = session["user_id"]
    profile = get_profile(uid) or {}
    prefs   = profile_to_preferences(profile)

    # Allow query-param overrides
    for k in ("budget", "interest", "season", "climate", "travel_style"):
        v = request.args.get(k)
        if v:
            prefs[k] = v

    dest_df, inter_df = load_data()

    # Build a minimal result dict so explainer has scores to work with
    dest_row = dest_df[dest_df["id"] == dest_id]
    if dest_row.empty:
        return jsonify({"error": "Destination not found"}), 404

    # Get actual scores for this user/dest pair
    from models.hybrid_ml import (
        _get_preference_scores, _get_collab_scores_all,
        _build_content_matrix, _minmax
    )
    dest_ids = dest_df["id"].tolist()
    raw_content = _get_preference_scores(prefs, dest_df)
    raw_collab  = _get_collab_scores_all(uid, inter_df, dest_ids)
    norm_c = _minmax(raw_content)
    norm_l = _minmax(raw_collab)

    result = {
        "id":            dest_id,
        "content_score": round(norm_c.get(dest_id, 0.0), 4),
        "collab_score":  round(norm_l.get(dest_id, 0.0), 4),
        "hybrid_score":  round(0.3 * norm_c.get(dest_id, 0.0) + 0.7 * norm_l.get(dest_id, 0.0), 4),
        "source":        "hybrid_30_70",
    }

    reasons = explain(
        user_id=uid,
        dest_id=dest_id,
        result=result,
        preferences=prefs,
        inter_df=inter_df,
        dest_df=dest_df,
    )
    return jsonify({"dest_id": dest_id, "reasons": reasons})


# ── Travel History API ───────────────────────────────────────────────────────
@app.route("/api/history", methods=["GET"])
@login_required
def api_get_history():
    """GET /api/history — returns all logged trips for the current user."""
    from models.travel_history import get_history
    return jsonify(get_history(session["user_id"]))


@app.route("/api/history", methods=["POST"])
@login_required
def api_log_trip():
    """
    POST /api/history — log a past trip.
    Body: { destination_id, visit_date, end_date?, rating?, notes?, would_revisit? }
    """
    from models.travel_history import log_trip
    body = request.get_json(force=True) or {}
    try:
        trip = log_trip(session["user_id"], body)
        return jsonify({"status": "ok", "trip": trip}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": "Failed to log trip"}), 500


@app.route("/api/history/<int:trip_id>", methods=["PUT"])
@login_required
def api_update_trip(trip_id):
    """
    PUT /api/history/<id> — update visit_date, end_date, rating, notes, would_revisit.
    """
    from models.travel_history import update_trip
    body = request.get_json(force=True) or {}
    try:
        trip = update_trip(trip_id, session["user_id"], body)
        if not trip:
            return jsonify({"error": "Trip not found"}), 404
        return jsonify({"status": "ok", "trip": trip})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/history/<int:trip_id>", methods=["DELETE"])
@login_required
def api_delete_trip(trip_id):
    """DELETE /api/history/<id> — remove a logged trip."""
    from models.travel_history import delete_trip
    deleted = delete_trip(trip_id, session["user_id"])
    if not deleted:
        return jsonify({"error": "Trip not found"}), 404
    return jsonify({"status": "ok"})


@app.route("/api/history/preferences", methods=["GET"])
@login_required
def api_history_preferences():
    """
    GET /api/history/preferences
    Returns inferred preference boosts/penalties from travel history.
    Used by the frontend to show the user what the AI has learned.
    """
    from models.travel_history import get_history_preferences
    return jsonify(get_history_preferences(session["user_id"]))


@app.route("/history")
@login_required
def history_page():
    """Travel history page."""
    from models.travel_history import get_history, get_history_preferences
    uid   = session["user_id"]
    trips = get_history(uid)
    prefs = get_history_preferences(uid)
    all_dests = get_all_destinations()
    return render_template("history.html", trips=trips, prefs=prefs,
                           all_destinations=all_dests)


if __name__ == "__main__":
    app.run(debug=True)
