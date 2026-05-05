"""
scripts/seed_destinations_11_20.py
Seeds destinations 11-20 into Firestore.

Usage:
    python scripts/seed_destinations_11_20.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from firebase_config import db

DESTINATIONS = [
    {
        "id": "11", "name": "Manali", "type": "Adventure", "budget": "Medium",
        "budget_score": 2, "popularity": 4.6, "season_score": 0.65,
        "season": ["Summer", "Spring"], "climate": "cold", "travel_style": "adventure",
        "speciality": "Snow-capped peaks and adventure sports hub",
        "image": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",
        "description": "Manali is a high-altitude Himalayan resort town in Himachal Pradesh.",
        "highlights": ["Rohtang Pass", "Solang Valley", "Hadimba Temple", "Old Manali", "Beas River Rafting"]
    },
    {
        "id": "12", "name": "Udaipur", "type": "Heritage", "budget": "Medium",
        "budget_score": 2, "popularity": 4.7, "season_score": 0.80,
        "season": ["Winter", "Spring"], "climate": "desert", "travel_style": "cultural",
        "speciality": "City of Lakes and royal Rajput palaces",
        "image": "https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80",
        "description": "Udaipur is known as the City of Lakes and is one of Rajasthan's most romantic cities.",
        "highlights": ["Lake Pichola", "City Palace", "Jag Mandir", "Sajjangarh Fort", "Bagore Ki Haveli"]
    },
    {
        "id": "13", "name": "Darjeeling", "type": "Nature", "budget": "Low",
        "budget_score": 1, "popularity": 4.4, "season_score": 0.60,
        "season": ["Spring", "Summer"], "climate": "cold", "travel_style": "relaxation",
        "speciality": "Tea gardens and Himalayan toy train",
        "image": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800&q=80",
        "description": "Darjeeling is a hill station in West Bengal famous for its tea plantations.",
        "highlights": ["Tiger Hill Sunrise", "Darjeeling Himalayan Railway", "Tea Garden Tour", "Batasia Loop", "Peace Pagoda"]
    },
    {
        "id": "14", "name": "Mysore", "type": "Heritage", "budget": "Low",
        "budget_score": 1, "popularity": 4.3, "season_score": 0.75,
        "season": ["Winter", "Spring"], "climate": "tropical", "travel_style": "cultural",
        "speciality": "Royal palaces and Dasara festival",
        "image": "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",
        "description": "Mysore is a city of palaces in Karnataka, famous for its grand Dasara celebrations.",
        "highlights": ["Mysore Palace", "Chamundi Hills", "Brindavan Gardens", "Mysore Zoo", "Devaraja Market"]
    },
    {
        "id": "15", "name": "Ooty", "type": "Nature", "budget": "Low",
        "budget_score": 1, "popularity": 4.2, "season_score": 0.65,
        "season": ["Spring", "Summer"], "climate": "cold", "travel_style": "relaxation",
        "speciality": "Queen of Hill Stations with tea estates",
        "image": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",
        "description": "Ooty is a popular hill station in the Nilgiri Hills of Tamil Nadu.",
        "highlights": ["Ooty Lake", "Botanical Gardens", "Nilgiri Mountain Railway", "Doddabetta Peak", "Rose Garden"]
    },
    {
        "id": "16", "name": "Munnar", "type": "Nature", "budget": "Medium",
        "budget_score": 2, "popularity": 4.5, "season_score": 0.70,
        "season": ["Winter", "Spring"], "climate": "tropical", "travel_style": "relaxation",
        "speciality": "Rolling tea plantations and misty valleys",
        "image": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",
        "description": "Munnar is a hill station in Kerala known for its vast tea estates.",
        "highlights": ["Eravikulam National Park", "Tea Museum", "Mattupetty Dam", "Top Station", "Anamudi Peak"]
    },
    {
        "id": "17", "name": "Hampi", "type": "Heritage", "budget": "Low",
        "budget_score": 1, "popularity": 4.4, "season_score": 0.80,
        "season": ["Winter", "Spring"], "climate": "desert", "travel_style": "cultural",
        "speciality": "UNESCO ruins of the Vijayanagara Empire",
        "image": "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",
        "description": "Hampi is a UNESCO World Heritage Site with ruins of the Vijayanagara Empire.",
        "highlights": ["Virupaksha Temple", "Vittala Temple", "Stone Chariot", "Matanga Hill", "Hampi Bazaar"]
    },
    {
        "id": "18", "name": "Pondicherry", "type": "Beach", "budget": "Medium",
        "budget_score": 2, "popularity": 4.3, "season_score": 0.70,
        "season": ["Winter", "Spring"], "climate": "tropical", "travel_style": "relaxation",
        "speciality": "French colonial charm and serene beaches",
        "image": "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",
        "description": "Pondicherry is a Union Territory with a unique French colonial heritage.",
        "highlights": ["Promenade Beach", "Auroville", "French Quarter", "Sri Aurobindo Ashram", "Paradise Beach"]
    },
    {
        "id": "19", "name": "Spiti Valley", "type": "Adventure", "budget": "High",
        "budget_score": 3, "popularity": 4.7, "season_score": 0.35,
        "season": ["Summer"], "climate": "cold", "travel_style": "adventure",
        "speciality": "Remote cold desert with ancient monasteries",
        "image": "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",
        "description": "Spiti Valley is a cold desert mountain valley in Himachal Pradesh.",
        "highlights": ["Key Monastery", "Chandratal Lake", "Kaza Town", "Pin Valley", "Dhankar Monastery"]
    },
    {
        "id": "20", "name": "Ranthambore", "type": "Nature", "budget": "High",
        "budget_score": 3, "popularity": 4.5, "season_score": 0.65,
        "season": ["Winter", "Spring"], "climate": "desert", "travel_style": "adventure",
        "speciality": "Best tiger safari in India",
        "image": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",
        "description": "Ranthambore is one of India's largest national parks and a top tiger reserve.",
        "highlights": ["Tiger Safari", "Ranthambore Fort", "Padam Lake", "Jogi Mahal", "Bird Watching"]
    },
]

def seed():
    print("Seeding destinations 11-20 into Firestore...\n")
    col = db.collection("destinations")
    for dest in DESTINATIONS:
        doc_id = dest.pop("id")
        col.document(doc_id).set(dest)
        print(f"  [OK] {doc_id} - {dest['name']}")
    print(f"\nDone! {len(DESTINATIONS)} destinations seeded.")

if __name__ == "__main__":
    seed()
