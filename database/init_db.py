from firebase_config import db

DESTINATIONS = [
  {"id":"1","name":"Goa Beaches","type":"Beach","budget":"Medium","popularity":4.8,
   "season":["Winter","Spring"],"speciality":"Famous for beaches and vibrant nightlife",
   "image":"https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80",
   "description":"Goa is India's smallest state and a top beach destination. With golden sands, swaying palms, Portuguese-era churches, and a buzzing nightlife, it offers something for every traveller. The northern beaches like Baga and Calangute are lively, while the south — Palolem and Agonda — are serene and pristine.",
   "highlights":["Baga & Calangute Beach","Dudhsagar Waterfalls","Old Goa Churches","Anjuna Flea Market","Water Sports"],
   "gallery":["https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&q=80","https://images.unsplash.com/photo-1587922546307-776227941871?w=800&q=80","https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d245374.3!2d73.7898!3d15.2993!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3bbfba106336b741%3A0xd3138d7f7b2a3c5e!2sGoa!5e0!3m2!1sen!2sin!4v1700000001",
   "tips":"Avoid monsoon for beach activities. Carry sunscreen and stay hydrated."},

  {"id":"2","name":"Leh Ladakh","type":"Adventure","budget":"High","popularity":4.9,
   "season":["Summer"],"speciality":"High-altitude adventure and dramatic landscapes",
   "image":"https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",
   "description":"Leh Ladakh is a high-altitude desert in the northernmost part of India, bordering Tibet and Pakistan. Known for its stark moon-like landscapes, ancient Buddhist monasteries, and the world's highest motorable roads, it is a bucket-list destination for adventure seekers and spiritual travellers alike.",
   "highlights":["Pangong Tso Lake","Nubra Valley","Khardung La Pass","Thiksey Monastery","Magnetic Hill"],
   "gallery":["https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80","https://images.unsplash.com/photo-1571401835393-8c5f35328320?w=800&q=80","https://images.unsplash.com/photo-1598091383021-15ddea10925d?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d425315.2!2d77.5771!3d34.1526!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x38fdeb5f0a6f5b3f%3A0x1234567890abcdef!2sLeh%2C+Ladakh!5e0!3m2!1sen!2sin!4v1700000002",
   "tips":"Acclimatise for 2 days before trekking. Carry warm layers even in summer."},

  {"id":"3","name":"Kerala Backwaters","type":"Nature","budget":"Medium","popularity":4.7,
   "season":["Winter","Monsoon"],"speciality":"Serene backwaters and lush greenery",
   "image":"https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80",
   "description":"Kerala's backwaters are a network of interconnected canals, rivers, lakes, and inlets formed by more than 900 km of waterways. A houseboat cruise through Alleppey is one of India's most iconic experiences, drifting past paddy fields, coconut groves, and traditional fishing villages.",
   "highlights":["Alleppey Houseboat","Munnar Tea Gardens","Periyar Wildlife Sanctuary","Kovalam Beach","Kathakali Dance"],
   "gallery":["https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?w=800&q=80","https://images.unsplash.com/photo-1593693397690-362cb9666fc2?w=800&q=80","https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d252144.5!2d76.3388!3d9.4981!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3b08764e5e5e5e5e%3A0xabcdef1234567890!2sAlleppey%2C+Kerala!5e0!3m2!1sen!2sin!4v1700000003",
   "tips":"Book houseboats in advance during peak season (Dec-Jan)."},

  {"id":"4","name":"Jaipur","type":"Heritage","budget":"Low","popularity":4.6,
   "season":["Winter","Spring"],"speciality":"Royal palaces and Rajput heritage",
   "image":"https://images.unsplash.com/photo-1477587458883-47145ed94245?w=800&q=80",
   "description":"Known as the Pink City, Jaipur is the capital of Rajasthan and a jewel of India's Golden Triangle. Its rose-tinted sandstone architecture, magnificent forts, and vibrant bazaars make it one of the most photographed cities in the world. The city blends royal heritage with modern energy.",
   "highlights":["Amber Fort","Hawa Mahal","City Palace","Jantar Mantar","Johari Bazaar"],
   "gallery":["https://images.unsplash.com/photo-1477587458883-47145ed94245?w=800&q=80","https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80","https://images.unsplash.com/photo-1524492412937-b28074a5d7da?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d228171.5!2d75.7873!3d26.9124!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x396c4adf4c57e281%3A0xce1c63a0cf22e09!2sJaipur%2C+Rajasthan!5e0!3m2!1sen!2sin!4v1700000004",
   "tips":"Hire a local guide at Amber Fort for the best experience."},

  {"id":"5","name":"Taj Mahal","type":"Heritage","budget":"Low","popularity":5.0,
   "season":["Winter","Spring","Summer"],"speciality":"Wonder of the world and Mughal history",
   "image":"https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80",
   "description":"The Taj Mahal in Agra is one of the Seven Wonders of the World and a UNESCO World Heritage Site. Built by Mughal Emperor Shah Jahan in memory of his wife Mumtaz Mahal, this ivory-white marble mausoleum is the pinnacle of Mughal architecture. It glows golden at sunrise and silver under moonlight.",
   "highlights":["Main Mausoleum","Sunrise View","Agra Fort","Mehtab Bagh","Fatehpur Sikri"],
   "gallery":["https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80","https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80","https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d3549.8!2d78.0421!3d27.1751!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x39747121d702ff6d%3A0xdd2ae4803f767dde!2sTaj+Mahal!5e0!3m2!1sen!2sin!4v1700000005",
   "tips":"Visit at sunrise for the best light and fewest crowds. Closed on Fridays."},

  {"id":"6","name":"Shimla","type":"Adventure","budget":"Medium","popularity":4.3,
   "season":["Summer","Spring"],"speciality":"Colonial hill station and apple orchards",
   "image":"https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80",
   "description":"Shimla, the capital of Himachal Pradesh, was the summer capital of British India. Perched at 2,200 metres, it offers cool mountain air, colonial architecture along the famous Mall Road, and stunning Himalayan views. The toy train ride from Kalka is a UNESCO-listed heritage experience.",
   "highlights":["Mall Road","Jakhu Temple","Kufri","Kalka-Shimla Toy Train","Christ Church"],
   "gallery":["https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800&q=80","https://images.unsplash.com/photo-1597074866923-dc0589150358?w=800&q=80","https://images.unsplash.com/photo-1617859047452-8510bcf207fd?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d109836.5!2d77.1734!3d31.1048!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3904e1db5b8a4b4b%3A0x1234abcd5678ef90!2sShimla%2C+Himachal+Pradesh!5e0!3m2!1sen!2sin!4v1700000006",
   "tips":"Book hotels early in summer. Carry a light jacket even in May."},

  {"id":"7","name":"Varanasi","type":"Heritage","budget":"Low","popularity":4.5,
   "season":["Winter"],"speciality":"Ancient ghats and spiritual heart of India",
   "image":"https://images.unsplash.com/photo-1561361058-c24cecae35ca?w=800&q=80",
   "description":"Varanasi, also known as Kashi or Benares, is one of the world's oldest continuously inhabited cities. Situated on the banks of the sacred Ganges, it is the spiritual capital of India. The evening Ganga Aarti ceremony, the ancient ghats, and the narrow winding lanes filled with temples create an otherworldly atmosphere.",
   "highlights":["Dashashwamedh Ghat","Ganga Aarti","Kashi Vishwanath Temple","Sarnath","Boat Ride at Dawn"],
   "gallery":["https://images.unsplash.com/photo-1561361058-c24cecae35ca?w=800&q=80","https://images.unsplash.com/photo-1570168007204-dfb528c6958f?w=800&q=80","https://images.unsplash.com/photo-1545126913-c3e0e5e5e5e5?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d115059.5!2d82.9739!3d25.3176!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x398e2db76febcf4d%3A0x68131710c447b3e0!2sVaranasi%2C+Uttar+Pradesh!5e0!3m2!1sen!2sin!4v1700000007",
   "tips":"Take a dawn boat ride on the Ganges. Dress modestly near temples."},

  {"id":"8","name":"Rishikesh","type":"Adventure","budget":"Low","popularity":4.4,
   "season":["Spring","Summer"],"speciality":"Yoga capital and river adventure",
   "image":"https://images.unsplash.com/photo-1591018533408-a8dfc5a1a2e5?w=800&q=80",
   "description":"Rishikesh, nestled in the foothills of the Himalayas along the Ganges, is the Yoga Capital of the World. It attracts spiritual seekers, adventure lovers, and backpackers alike. From white-water rafting and bungee jumping to ashram retreats and the iconic Laxman Jhula bridge, it offers a unique blend of thrill and tranquillity.",
   "highlights":["White-water Rafting","Laxman Jhula","Beatles Ashram","Bungee Jumping","Triveni Ghat Aarti"],
   "gallery":["https://images.unsplash.com/photo-1591018533408-a8dfc5a1a2e5?w=800&q=80","https://images.unsplash.com/photo-1600100397608-4b9a3e9b2b2b?w=800&q=80","https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d55696.5!2d78.2676!3d30.0869!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3909419c3b0b3b0b%3A0xabcdef0123456789!2sRishikesh%2C+Uttarakhand!5e0!3m2!1sen!2sin!4v1700000008",
   "tips":"Rafting season is Sept-June. Avoid during heavy monsoon."},

  {"id":"9","name":"Andaman Islands","type":"Beach","budget":"High","popularity":4.8,
   "season":["Winter","Spring"],"speciality":"Crystal clear waters and coral reefs",
   "image":"https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",
   "description":"The Andaman and Nicobar Islands are an archipelago of 572 islands in the Bay of Bengal. With turquoise waters, pristine white-sand beaches, and some of Asia's best coral reefs, they are a paradise for divers and snorkellers. Radhanagar Beach on Havelock Island is consistently rated one of Asia's best beaches.",
   "highlights":["Radhanagar Beach","Scuba Diving","Cellular Jail","Ross Island","Elephant Beach Snorkelling"],
   "gallery":["https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80","https://images.unsplash.com/photo-1519046904884-53103b34b206?w=800&q=80","https://images.unsplash.com/photo-1473116763249-2faaef81ccda?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d1013893.5!2d92.7902!3d11.7401!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x308872b3b3b3b3b3%3A0x1234567890abcdef!2sAndaman+Islands!5e0!3m2!1sen!2sin!4v1700000009",
   "tips":"Obtain a Restricted Area Permit before visiting. Book ferries in advance."},

  {"id":"10","name":"Coorg","type":"Nature","budget":"Medium","popularity":4.2,
   "season":["Monsoon","Winter"],"speciality":"Coffee plantations and misty hills",
   "image":"https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80",
   "description":"Coorg, also known as Kodagu, is a misty hill district in Karnataka often called the Scotland of India. Famous for its sprawling coffee and spice plantations, dense forests, and the Cauvery river, it is a haven for nature lovers. The Kodava people have a rich warrior culture and unique cuisine.",
   "highlights":["Abbey Falls","Raja's Seat","Dubare Elephant Camp","Nagarhole National Park","Coffee Plantation Tour"],
   "gallery":["https://images.unsplash.com/photo-1582510003544-4d00b7f74220?w=800&q=80","https://images.unsplash.com/photo-1600100397608-4b9a3e9b2b2b?w=800&q=80","https://images.unsplash.com/photo-1566552881560-0be862a7c445?w=800&q=80"],
   "map_embed":"https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d125020.5!2d75.7382!3d12.3375!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3ba517b3b3b3b3b3%3A0xabcdef1234567890!2sCoorg%2C+Karnataka!5e0!3m2!1sen!2sin!4v1700000010",
   "tips":"Best explored by renting a bike. Carry rain gear during monsoon."},
]

def init_db():
    """Seeds destinations into Firestore if they don't exist yet."""
    col = db.collection("destinations")
    for dest in DESTINATIONS:
        doc_id = dest["id"]
        ref    = col.document(doc_id)
        # Force update to include new fields
        payload = {k: v for k, v in dest.items() if k != "id"}
        ref.set(payload)
    print("Firestore seeded.")

if __name__ == "__main__":
    init_db()
