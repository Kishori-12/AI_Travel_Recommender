"""
seed_firestore.py
Run once to populate Firestore with dummy data for ML recommendations.

Usage:
    python scripts/seed_firestore.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from firebase_config import db
from google.cloud import firestore as _fs
from datetime import datetime, timedelta
import random

# ── 1. DESTINATIONS (10) ──────────────────────────────────────────────────────
DESTINATIONS = [
    {"id": "1",  "name": "Goa Beaches",      "type": "Beach",     "budget": "Medium", "popularity": 4.8, "season": ["Winter","Spring"],           "speciality": "Famous for beaches and vibrant nightlife",        "image": "/static/images/goa.png",       "description": "Goa is India's smallest state and a top beach destination.", "highlights": ["Baga Beach","Dudhsagar Waterfalls","Old Goa Churches","Anjuna Flea Market","Water Sports"]},
    {"id": "2",  "name": "Leh Ladakh",        "type": "Adventure", "budget": "High",   "popularity": 4.9, "season": ["Summer"],                    "speciality": "High-altitude adventure and dramatic landscapes", "image": "/static/images/leh.png",       "description": "Leh Ladakh is a high-altitude desert in northernmost India.",  "highlights": ["Pangong Tso","Nubra Valley","Khardung La","Thiksey Monastery","Magnetic Hill"]},
    {"id": "3",  "name": "Kerala Backwaters", "type": "Nature",    "budget": "Medium", "popularity": 4.7, "season": ["Winter","Monsoon"],           "speciality": "Serene backwaters and lush greenery",             "image": "/static/images/kerala.png",    "description": "Kerala backwaters are a network of interconnected canals.",   "highlights": ["Alleppey Houseboat","Munnar Tea Gardens","Periyar Sanctuary","Kovalam Beach","Kathakali"]},
    {"id": "4",  "name": "Jaipur",            "type": "Heritage",  "budget": "Low",    "popularity": 4.6, "season": ["Winter","Spring"],           "speciality": "Royal palaces and Rajput heritage",               "image": "/static/images/jaipur.png",    "description": "Known as the Pink City, Jaipur is the capital of Rajasthan.", "highlights": ["Amber Fort","Hawa Mahal","City Palace","Jantar Mantar","Johari Bazaar"]},
    {"id": "5",  "name": "Taj Mahal",         "type": "Heritage",  "budget": "Low",    "popularity": 5.0, "season": ["Winter","Spring","Summer"],  "speciality": "Wonder of the world and Mughal history",          "image": "/static/images/taj-mahal.png", "description": "The Taj Mahal in Agra is one of the Seven Wonders.",          "highlights": ["Main Mausoleum","Sunrise View","Agra Fort","Mehtab Bagh","Fatehpur Sikri"]},
    {"id": "6",  "name": "Shimla",            "type": "Adventure", "budget": "Medium", "popularity": 4.3, "season": ["Summer","Spring"],           "speciality": "Colonial hill station and apple orchards",        "image": "/static/images/shimla.png",    "description": "Shimla was the summer capital of British India.",              "highlights": ["Mall Road","Jakhu Temple","Kufri","Toy Train","Christ Church"]},
    {"id": "7",  "name": "Varanasi",          "type": "Heritage",  "budget": "Low",    "popularity": 4.5, "season": ["Winter"],                    "speciality": "Ancient ghats and spiritual heart of India",      "image": "/static/images/varanasi.png",  "description": "Varanasi is one of the world's oldest inhabited cities.",      "highlights": ["Dashashwamedh Ghat","Ganga Aarti","Kashi Vishwanath","Sarnath","Boat Ride"]},
    {"id": "8",  "name": "Rishikesh",         "type": "Adventure", "budget": "Low",    "popularity": 4.4, "season": ["Spring","Summer"],           "speciality": "Yoga capital and river adventure",                "image": "/static/images/rishikesh.png", "description": "Rishikesh is the Yoga Capital of the World.",                  "highlights": ["White-water Rafting","Laxman Jhula","Beatles Ashram","Bungee Jumping","Triveni Ghat"]},
    {"id": "9",  "name": "Andaman Islands",   "type": "Beach",     "budget": "High",   "popularity": 4.8, "season": ["Winter","Spring"],           "speciality": "Crystal clear waters and coral reefs",            "image": "/static/images/andaman.png",   "description": "Andaman Islands are an archipelago in the Bay of Bengal.",    "highlights": ["Radhanagar Beach","Scuba Diving","Cellular Jail","Ross Island","Elephant Beach"]},
    {"id": "10", "name": "Coorg",             "type": "Nature",    "budget": "Medium", "popularity": 4.2, "season": ["Monsoon","Winter"],          "speciality": "Coffee plantations and misty hills",              "image": "/static/images/coorg.png",     "description": "Coorg is a misty hill district in Karnataka.",                 "highlights": ["Abbey Falls","Raja's Seat","Dubare Elephant Camp","Nagarhole Park","Coffee Tour"]},
]

# ── 2. USERS (15) ─────────────────────────────────────────────────────────────
USERS = [
    {"id": "user_001", "name": "Aarav Sharma",    "email": "aarav@example.com",    "age": 25, "gender": "Male",   "home_state": "Maharashtra", "travel_style": "Adventure"},
    {"id": "user_002", "name": "Priya Patel",     "email": "priya@example.com",    "age": 30, "gender": "Female", "home_state": "Gujarat",     "travel_style": "Nature"},
    {"id": "user_003", "name": "Rohan Mehta",     "email": "rohan@example.com",    "age": 22, "gender": "Male",   "home_state": "Delhi",       "travel_style": "Heritage"},
    {"id": "user_004", "name": "Sneha Iyer",      "email": "sneha@example.com",    "age": 28, "gender": "Female", "home_state": "Tamil Nadu",  "travel_style": "Beach"},
    {"id": "user_005", "name": "Karan Singh",     "email": "karan@example.com",    "age": 35, "gender": "Male",   "home_state": "Punjab",      "travel_style": "Adventure"},
    {"id": "user_006", "name": "Ananya Reddy",    "email": "ananya@example.com",   "age": 27, "gender": "Female", "home_state": "Telangana",   "travel_style": "Nature"},
    {"id": "user_007", "name": "Vikram Nair",     "email": "vikram@example.com",   "age": 32, "gender": "Male",   "home_state": "Kerala",      "travel_style": "Heritage"},
    {"id": "user_008", "name": "Meera Joshi",     "email": "meera@example.com",    "age": 24, "gender": "Female", "home_state": "Rajasthan",   "travel_style": "Heritage"},
    {"id": "user_009", "name": "Arjun Kapoor",    "email": "arjun@example.com",    "age": 29, "gender": "Male",   "home_state": "Mumbai",      "travel_style": "Beach"},
    {"id": "user_010", "name": "Divya Menon",     "email": "divya@example.com",    "age": 26, "gender": "Female", "home_state": "Karnataka",   "travel_style": "Nature"},
    {"id": "user_011", "name": "Rahul Gupta",     "email": "rahul@example.com",    "age": 31, "gender": "Male",   "home_state": "UP",          "travel_style": "Heritage"},
    {"id": "user_012", "name": "Pooja Desai",     "email": "pooja@example.com",    "age": 23, "gender": "Female", "home_state": "Gujarat",     "travel_style": "Beach"},
    {"id": "user_013", "name": "Nikhil Verma",    "email": "nikhil@example.com",   "age": 34, "gender": "Male",   "home_state": "MP",          "travel_style": "Adventure"},
    {"id": "user_014", "name": "Kavya Pillai",    "email": "kavya@example.com",    "age": 21, "gender": "Female", "home_state": "Kerala",      "travel_style": "Nature"},
    {"id": "user_015", "name": "Siddharth Rao",   "email": "siddharth@example.com","age": 33, "gender": "Male",   "home_state": "Andhra",      "travel_style": "Adventure"},
]

# ── 3. RATINGS (75 records) ───────────────────────────────────────────────────
# Realistic ratings based on user travel_style vs destination type
STYLE_DEST_AFFINITY = {
    "Adventure": ["2","6","8"],
    "Nature":    ["3","10","8"],
    "Heritage":  ["4","5","7"],
    "Beach":     ["1","9","3"],
}

def base_rating(user, dest_id):
    style = user["travel_style"]
    favs  = STYLE_DEST_AFFINITY.get(style, [])
    if dest_id in favs:
        return random.choice([4, 4, 5, 5, 5])
    return random.choice([2, 3, 3, 4])

RATINGS = []
for user in USERS:
    # Each user rates 5 random destinations
    dest_ids = random.sample([d["id"] for d in DESTINATIONS], 5)
    for dest_id in dest_ids:
        RATINGS.append({
            "id":             f"rating_{user['id']}_{dest_id}",
            "user_id":        user["id"],
            "destination_id": int(dest_id),
            "rating":         base_rating(user, dest_id),
            "rated_at":       datetime.now() - timedelta(days=random.randint(1, 180)),
        })

# ── 4. REVIEWS (30 records) ───────────────────────────────────────────────────
REVIEW_TEXTS = {
    "1":  ["Amazing beaches and nightlife!", "Loved the seafood and sunsets.", "Perfect for a fun trip with friends."],
    "2":  ["Life-changing experience!", "The landscapes are out of this world.", "Must-do for adventure lovers."],
    "3":  ["So peaceful and beautiful.", "Houseboat experience was magical.", "Nature at its finest."],
    "4":  ["Rich history and culture.", "Amber Fort is breathtaking.", "Great food and shopping."],
    "5":  ["A wonder indeed!", "Sunrise view is unforgettable.", "Every Indian must visit once."],
    "6":  ["Cool weather and great views.", "Toy train ride was amazing.", "Perfect summer getaway."],
    "7":  ["Deeply spiritual experience.", "Ganga Aarti is mesmerizing.", "Ancient and mystical city."],
    "8":  ["Rafting was thrilling!", "Very peaceful ashrams.", "Best place for yoga retreat."],
    "9":  ["Crystal clear waters!", "Best scuba diving in India.", "Paradise on earth."],
    "10": ["Coffee aroma everywhere!", "Misty hills are gorgeous.", "Perfect monsoon destination."],
}

REVIEWS = []
review_users = random.sample(USERS, 10)
for i, user in enumerate(review_users):
    dest_id = str(random.randint(1, 10))
    texts   = REVIEW_TEXTS.get(dest_id, ["Great place!"])
    REVIEWS.append({
        "id":             f"review_{i+1:03d}",
        "user_id":        user["id"],
        "user_name":      user["name"],
        "destination_id": int(dest_id),
        "rating":         base_rating(user, dest_id),
        "text":           random.choice(texts),
        "reviewed_at":    datetime.now() - timedelta(days=random.randint(1, 120)),
    })

# Add 20 more reviews from remaining users
for i in range(20):
    user    = random.choice(USERS)
    dest_id = str(random.randint(1, 10))
    texts   = REVIEW_TEXTS.get(dest_id, ["Great place!"])
    REVIEWS.append({
        "id":             f"review_{i+11:03d}",
        "user_id":        user["id"],
        "user_name":      user["name"],
        "destination_id": int(dest_id),
        "rating":         base_rating(user, dest_id),
        "text":           random.choice(texts),
        "reviewed_at":    datetime.now() - timedelta(days=random.randint(1, 120)),
    })

# ── 5. WISHLIST (45 records) ──────────────────────────────────────────────────
WISHLIST = []
for user in USERS:
    favs    = STYLE_DEST_AFFINITY.get(user["travel_style"], [])
    picks   = favs + random.sample([d["id"] for d in DESTINATIONS if d["id"] not in favs], 1)
    for dest_id in picks:
        WISHLIST.append({
            "id":             f"{user['id']}_{dest_id}",
            "user_id":        user["id"],
            "destination_id": int(dest_id),
            "added_at":       datetime.now() - timedelta(days=random.randint(1, 90)),
        })

# ── 6. RECENT SEARCHES (45 records) ──────────────────────────────────────────
BUDGETS    = ["Low", "Medium", "High"]
INTERESTS  = ["Beach", "Adventure", "Nature", "Heritage"]
SEASONS    = ["Winter", "Spring", "Summer", "Monsoon"]

RECENT_SEARCHES = []
for user in USERS:
    for _ in range(3):
        RECENT_SEARCHES.append({
            "user_id":     user["id"],
            "budget":      random.choice(BUDGETS),
            "interest":    random.choice(INTERESTS),
            "season":      random.choice(SEASONS),
            "searched_at": datetime.now() - timedelta(days=random.randint(1, 60)),
        })

# ── 7. PAGE VIEWS / INTERACTIONS (50 records) ─────────────────────────────────
INTERACTIONS = []
for i in range(50):
    user    = random.choice(USERS)
    dest_id = random.randint(1, 10)
    INTERACTIONS.append({
        "user_id":        user["id"],
        "destination_id": dest_id,
        "event":          random.choice(["view", "view", "view", "click_recommend", "wishlist_add"]),
        "time_spent_sec": random.randint(10, 300),
        "timestamp":      datetime.now() - timedelta(days=random.randint(1, 30)),
    })

# ── SEED FUNCTIONS ────────────────────────────────────────────────────────────
def seed_collection(collection_name, records, id_field=None):
    col   = db.collection(collection_name)
    count = 0
    for rec in records:
        data  = {k: v for k, v in rec.items() if k != id_field}
        doc_id = rec.get(id_field) if id_field else None
        if doc_id:
            col.document(str(doc_id)).set(data)
        else:
            col.add(data)
        count += 1
    print(f"  ✓ {collection_name}: {count} records seeded")

def seed_all():
    print("\n🌱 Seeding Firestore for project: travelrecommander\n")

    seed_collection("destinations",    DESTINATIONS,    id_field="id")
    seed_collection("users",           USERS,           id_field="id")
    seed_collection("ratings",         RATINGS,         id_field="id")
    seed_collection("reviews",         REVIEWS,         id_field="id")
    seed_collection("wishlist",        WISHLIST,        id_field="id")
    seed_collection("recent_searches", RECENT_SEARCHES)
    seed_collection("interactions",    INTERACTIONS)

    total = (len(DESTINATIONS) + len(USERS) + len(RATINGS) +
             len(REVIEWS) + len(WISHLIST) + len(RECENT_SEARCHES) + len(INTERACTIONS))

    print(f"\n✅ Done! Total records seeded: {total}")
    print("\nCollections created:")
    print("  destinations    → 10  (used for filtering & ML features)")
    print("  users           → 15  (user profiles for collaborative filtering)")
    print(f"  ratings         → {len(RATINGS)}  (core ML training data)")
    print(f"  reviews         → {len(REVIEWS)}  (text + rating feedback)")
    print(f"  wishlist        → {len(WISHLIST)}  (implicit feedback signal)")
    print(f"  recent_searches → {len(RECENT_SEARCHES)}  (user preference signals)")
    print(f"  interactions    → {len(INTERACTIONS)}  (page views & click events)")

if __name__ == "__main__":
    seed_all()
