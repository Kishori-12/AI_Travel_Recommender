# 🌍 AI Travel Recommender

An intelligent travel recommendation platform that helps users discover destinations based on their preferences, budget, travel interests, and behavior. The system combines Machine Learning-based recommendations with real-time travel information to deliver more relevant travel suggestions.

## ✨ Features

### 1. Personalized Travel Recommendations
- Recommends destinations based on budget, interests, and travel season.
- Uses user preferences and travel history to personalize results.
- Provides recommendations for new users using fallback strategies.

### 2. Hybrid Recommendation System
Combines multiple recommendation techniques:

- **Content-Based Filtering:** Recommends destinations based on similarities in destination features and user preferences.
- **Collaborative Filtering:** Uses user interaction and rating patterns to identify relevant destinations.
- **Hybrid Filtering:** Combines content-based and collaborative recommendation scores.
- **Popularity-Based Fallback:** Provides recommendations when sufficient user interaction data is unavailable.

### 3. Real-Time Travel Information
- Flight price information.
- Weather information for destinations.
- Travel safety and advisory information.
- Additional recommendation scoring using travel context.

### 4. User Authentication and Profiles
- Firebase Authentication integration.
- Google authentication support.
- User registration and login.
- Personalized onboarding and travel preferences.

### 5. User Interaction and Engagement
- Save destinations to a wishlist.
- Add destination ratings.
- View recent searches.
- Explore trending destinations.
- Track destination interactions.

### 6. Analytics and Recommendation Pipeline
- Collects user interaction events.
- Tracks destination views and clicks.
- Supports recommendation pipeline execution.
- Includes scheduled pipeline execution as an optional feature.

---

## 🧠 Recommendation System Architecture

The application uses a hybrid recommendation approach to improve personalization.

```mermaid
flowchart TD
    A[User] --> B[Travel Preferences]
    B --> C[User Profile and History]
    C --> D[Content-Based Filtering]
    C --> E[Collaborative Filtering]
    D --> F[Hybrid Recommendation Engine]
    E --> F
    F --> G[Popularity Fallback]
    G --> H[Real-Time Enrichment]
    H --> I[Flight Price]
    H --> J[Weather Information]
    H --> K[Safety Advisory]
    I --> L[Final Recommendations]
    J --> L
    K --> L
    L --> M[Personalized Destinations]
```

The system can use different recommendation sources depending on the available user data:

- `hybrid` – Combined recommendation results.
- `content_cold_start` – Content-based recommendations when collaborative data is insufficient.
- `popularity_fallback` – Popular destinations when personalized data is unavailable.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Authentication | Firebase Authentication, Firebase Admin SDK |
| Database | Firebase Firestore, SQLite |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| API Development | Flask REST APIs |
| Background Tasks | APScheduler |
| HTTP Requests | Requests |
| Version Control | Git, GitHub |

## 🏗️ Project Structure

```text
AI_Travel_Recommender/
│
├── app.py                  # Main Flask application
├── firebase_config.py      # Firebase configuration
├── requirements.txt        # Python dependencies
│
├── models/                 # Recommendation and ML modules
│   ├── destination.py
│   ├── recommendation.py
│   ├── content_based.py
│   ├── collaborative.py
│   ├── hybrid.py
│   ├── hybrid_ml.py
│   ├── onboarding.py
│   ├── travel_history.py
│   └── trending.py
│
├── realtime/               # Real-time travel information
│   ├── flight_client.py
│   ├── weather_client.py
│   ├── advisory_client.py
│   └── realtime_scorer.py
│
├── tracking/               # User interaction tracking
│   ├── events_db.py
│   └── pipeline.py
│
├── database/               # Database-related resources
├── data/                   # Dataset and travel data
├── lib/                    # Shared libraries
├── utils/                  # Utility modules
├── scripts/                # Supporting scripts
├── static/                 # CSS, JavaScript and assets
├── templates/              # HTML templates
│
├── artifacts/              # Supporting project artifacts
├── package.json            # Workspace configuration
├── pnpm-workspace.yaml     # pnpm workspace configuration
├── tsconfig.json           # TypeScript configuration
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

Make sure you have the following installed:

- Python 3.10 or later
- Git
- pip
- Firebase project with the required authentication and Firestore configuration

### 1. Clone the Repository

```bash
git clone https://github.com/Kishori-12/AI_Travel_Recommender.git
```

### 2. Navigate to the Project Directory

```bash
cd AI_Travel_Recommender
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

**macOS/Linux:**
```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Firebase

Configure your Firebase project and provide the required Firebase credentials for the backend.

Make sure Firebase Authentication and Cloud Firestore are configured appropriately.

**Important:** Never commit Firebase service account credentials or private API keys to GitHub.

### 6. Configure Environment Variables

Set a secure Flask session secret before running the application.

**Windows PowerShell:**
```powershell
$env:SECRET_KEY="your-secure-secret-key"
```

**macOS/Linux:**
```bash
export SECRET_KEY="your-secure-secret-key"
```

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

---

## 🔌 API Endpoints

The application provides REST API endpoints for destination discovery, recommendations, authentication, and user interactions.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/destinations` | Retrieve destinations |
| GET | `/api/destinations/<id>` | Retrieve destination details |
| POST | `/api/recommend` | Generate recommendations |
| GET/POST | `/api/recommend/ml` | Generate ML recommendations |
| POST | `/api/recommend/content` | Content-based recommendations |
| POST | `/api/recommend/collaborative` | Collaborative recommendations |
| POST | `/api/recommend/hybrid` | Hybrid recommendations |
| GET | `/api/realtime/destination/<id>` | Retrieve real-time travel information |
| GET | `/api/wishlist` | Retrieve user wishlist |
| POST | `/api/wishlist/<id>` | Update wishlist |
| POST | `/api/rate` | Submit destination rating |
| GET | `/api/trending` | Retrieve trending destinations |
| POST | `/api/events` | Record user interaction events |

Some endpoints require an authenticated user session.

## 📈 Future Improvements

- Improve recommendation accuracy with larger and more diverse datasets.
- Enhance cold-start recommendations for new users.
- Add more travel service integrations.
- Improve recommendation evaluation and performance monitoring.
- Expand destination coverage and travel insights.
- Enhance scalability and deployment readiness.

## 🎯 Project Objective

The main objective of this project is to explore how Machine Learning and personalized recommendation techniques can improve travel discovery.

By combining user preferences, collaborative behavior, destination similarities, and real-time travel information, the platform aims to make travel planning more personalized and convenient.

## 👩‍💻 Author

**Kishori Birari**

GitHub: [@Kishori-12](https://github.com/Kishori-12)

---

⭐ If you find this project interesting, consider giving the repository a star!
