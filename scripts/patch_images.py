"""
scripts/patch_images.py
Adds image URLs to destinations 21-110 in Firestore and updates destinations.csv.

Usage:
    python scripts/patch_images.py
"""

import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
from firebase_config import db

# Unsplash image map for all destinations 1-110
IMAGES = {
    1:   "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",   # Goa Beaches
    2:   "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Leh Ladakh
    3:   "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",   # Kerala Backwaters
    4:   "https://images.unsplash.com/photo-1477587458883-47145ed94245?w=800&q=80",   # Jaipur
    5:   "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80",   # Taj Mahal
    6:   "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",   # Shimla
    7:   "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80",      # Varanasi - Ganga ghats
    8:   "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Rishikesh
    9:   "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",   # Andaman Islands
    10:  "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Coorg
    11:  "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",   # Manali - original seeded image
    12:  "https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80",   # Udaipur - original seeded image
    13:  "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800&q=80",      # Darjeeling - original seeded image
    14:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Mysore - original seeded image
    15:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Ooty - original seeded image
    16:  "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",   # Munnar - original seeded image
    17:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Hampi - original seeded image
    18:  "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",   # Pondicherry - original seeded image
    19:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Spiti Valley - original seeded image
    20:  "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",      # Ranthambore - original seeded image
    21:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Agra - Agra Fort red sandstone
    22:  "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?w=800&q=80",   # Amritsar - Golden Temple
    23:  "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80",   # Jodhpur - blue city
    24:  "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?w=800&q=80",   # Pushkar - camel fair desert lake
    25:  "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",   # Nainital - Himalayan lake hill station
    26:  "https://images.unsplash.com/photo-1500534314209-a25ddb2bd429?w=800&q=80",   # Mussoorie - misty valley forest
    27:  "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Kodaikanal - lake surrounded by hills
    28:  "https://images.unsplash.com/photo-1586500036706-41963de24d8b?w=800&q=80",   # Alleppey - houseboat backwaters
    29:  "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",   # Varkala - cliff beach Kerala
    30:  "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800&q=80",   # Kovalam - lighthouse beach Kerala
    31:  "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",   # Puri - Odisha golden beach
    32:  "https://images.unsplash.com/photo-1621996659490-3275b4d0d951?w=800&q=80",   # Mahabalipuram - Shore Temple sea rocks
    33:  "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?w=800&q=80",   # Khajuraho - temple sculptures
    34:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Ajanta Ellora - rock-cut caves
    35:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Aurangabad - Bibi Ka Maqbara
    36:  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80",   # Kolkata - Howrah Bridge city
    37:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Chennai - Marina Beach city
    38:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Hyderabad - Charminar city
    39:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Pune - Shaniwar Wada fort city
    40:  "https://images.unsplash.com/photo-1529253355930-ddbe423a2ac7?w=800&q=80",   # Mumbai - Marine Drive skyline
    41:  "https://images.unsplash.com/photo-1587474260584-136574528ed5?w=800&q=80",   # Delhi
    42:  "https://images.unsplash.com/photo-1544735716-392fe2489ffa?w=800&q=80",   # Sikkim - Kanchenjunga monastery
    43:  "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Meghalaya - living root bridges/waterfall
    44:  "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",      # Kaziranga
    45:  "https://images.unsplash.com/photo-1448375240586-882707db888b?w=800&q=80",   # Sundarbans - mangrove delta
    46:  "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",      # Jim Corbett
    47:  "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",   # Lansdowne
    48:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Chopta
    49:  "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=800&q=80",   # Valley of Flowers - alpine flower meadow
    50:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Zanskar Valley
    51:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Tawang
    52:  "https://images.unsplash.com/photo-1448375240586-882707db888b?w=800&q=80",   # Majuli Island - river island greenery
    53:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Dzukou Valley
    54:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Lonavala
    55:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Mahabaleshwar
    56:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Pachmarhi
    57:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Mandu
    58:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Orchha
    59:  "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80",      # Bhopal
    60:  "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",   # Lakshadweep
    61:  "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",   # Auli
    62:  "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",   # Chikmagalur
    63:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Coimbatore
    64:  "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?w=800&q=80",   # Tirupati - South Indian temple gopuram
    65:  "https://images.unsplash.com/photo-1621996659490-3275b4d0d951?w=800&q=80",   # Madurai - Meenakshi temple
    66:  "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",   # Kanyakumari
    67:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Rameswaram - coastal temple
    68:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Thanjavur
    69:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Mahabalipuram
    70:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Chettinad
    71:  "https://images.unsplash.com/photo-1545389336-cf090694435e?w=800&q=80",   # Wayanad - tea/forest hills
    72:  "https://images.unsplash.com/photo-1549366021-9f761d450615?w=800&q=80",   # Thekkady - wildlife/elephant
    73:  "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",   # Bekal - fort beach Kerala
    74:  "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800&q=80",   # Gokarna - Om beach
    75:  "https://images.unsplash.com/photo-1555400038-63f5ba517a47?w=800&q=80",   # Hampi - stone chariot ruins
    76:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Badami - cave temple rock
    77:  "https://images.unsplash.com/photo-1590050752117-238cb0fb12b1?w=800&q=80",   # Pattadakal - Chalukya stone temple complex
    78:  "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80",   # Bijapur - Gol Gumbaz dome
    79:  "https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80",   # Belur Halebidu - Hoysala temple
    80:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Shravanabelagola - Gommateshwara
    81:  "https://images.unsplash.com/photo-1549366021-9f761d450615?w=800&q=80",      # Kabini - elephant safari river
    82:  "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",      # Nagarhole - jungle wildlife
    83:  "https://images.unsplash.com/photo-1474511320723-9a56873867b5?w=800&q=80",      # Bandipur - tiger reserve
    84:  "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Sakleshpur - coffee hills mist
    85:  "https://images.unsplash.com/photo-1500534314209-a25ddb2bd429?w=800&q=80",   # Bhimashankar - forest waterfall
    86:  "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800&q=80",   # Tarkarli - clear sea snorkeling
    87:  "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",   # Alibaug - coastal beach
    88:  "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Matheran - hill station forest
    89:  "https://images.unsplash.com/photo-1500534314209-a25ddb2bd429?w=800&q=80",   # Igatpuri - valley greenery
    90:  "https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80",      # Nashik - Godavari ghats
    91:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Ellora - rock-cut caves
    92:  "https://images.unsplash.com/photo-1474511320723-9a56873867b5?w=800&q=80",      # Pench - tiger jungle
    93:  "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?w=800&q=80",      # Kanha - meadow wildlife
    94:  "https://images.unsplash.com/photo-1549366021-9f761d450615?w=800&q=80",      # Bandhavgarh - tiger reserve
    95:  "https://images.unsplash.com/photo-1500534314209-a25ddb2bd429?w=800&q=80",      # Satpura - forest river
    96:  "https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80",   # Chitrakoot - river ghats pilgrimage
    97:  "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80",   # Sanchi - Buddhist stupa
    98:  "https://images.unsplash.com/photo-1555400038-63f5ba517a47?w=800&q=80",   # Gwalior - hilltop fort
    99:  "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",   # Datia - palace fort
    100: "https://images.unsplash.com/photo-1621996659490-3275b4d0d951?w=800&q=80",   # Chanderi - heritage fort
    101: "https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800&q=80",   # Puri Beach - golden sandy beach
    102: "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",   # Chilika Lake - flamingos/lake
    103: "https://images.unsplash.com/photo-1621996659490-3275b4d0d951?w=800&q=80",   # Konark - Sun Temple
    104: "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80",      # Bhubaneswar - Lingaraj temple
    105: "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80",   # Raghurajpur - traditional art/craft village
    106: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=800&q=80",   # Ziro Valley - Apatani rice fields
    107: "https://images.unsplash.com/photo-1448375240586-882707db888b?w=800&q=80",   # Namdapha - dense rainforest
    108: "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",   # Loktak Lake - floating phumdis
    109: "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Moreh - green hilly terrain
    110: "https://images.unsplash.com/photo-1501854140801-50d01698950b?w=800&q=80",   # Khonoma - green terraced Naga village
}

_BASE    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST_CSV = os.path.join(_BASE, "data", "destinations.csv")

def patch_firestore():
    """Update image field on Firestore docs 11-20 (already seeded) and skip 1-10."""
    col = db.collection("destinations")
    updated = 0
    for dest_id, url in IMAGES.items():
        # patch only if doc exists
        doc = col.document(str(dest_id)).get()
        if doc.exists:
            col.document(str(dest_id)).update({"image": url})
            print(f"  [updated] {dest_id}")
            updated += 1
    print(f"  Firestore: {updated} docs updated")

def patch_csv():
    """Add/update image column in destinations.csv."""
    df = pd.read_csv(DEST_CSV)
    df["image"] = df["id"].map(IMAGES)
    df.to_csv(DEST_CSV, index=False)
    print(f"  CSV: image column added/updated for {df['image'].notna().sum()} rows")

if __name__ == "__main__":
    print("Patching images...\n")
    patch_csv()
    patch_firestore()
    print("\nDone! Restart the app to reflect changes.")
