import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DATA_DIR = os.path.abspath(os.path.join(BASE_DIR, '..', 'data'))
os.makedirs(DATA_DIR, exist_ok=True)

class Config:
    """FindMate Backend Configuration Settings."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'findmate-dev-secret-key-2026')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 
        f"sqlite:///{os.path.join(INSTANCE_DIR, 'findmate.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = UPLOAD_FOLDER
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}

    # Machine Learning Default Weights
    # Sum of weights = 1.0. These are configurable at runtime via API query params.
    DEFAULT_WEIGHTS = {
        'text': 0.55,       # Weight for TF-IDF Cosine Similarity of rich text representation
        'category': 0.20,   # Weight for category agreement
        'location': 0.15,   # Weight for location overlap / proximity
        'date': 0.10        # Weight for date proximity / temporal plausibility
    }

    # Minimum similarity threshold to return a candidate match (0.0 to 1.0)
    DEFAULT_MIN_SCORE_THRESHOLD = 0.20

    # Standardized category taxonomy for consistency across reports
    STANDARD_CATEGORIES = [
        "Electronics",
        "Bags & Luggage",
        "Wallets & Purses",
        "Keys & Locks",
        "Clothing & Apparel",
        "Jewelry & Watches",
        "Books & Stationery",
        "IDs & Documents",
        "Accessories & Eyewear",
        "Bottles & Containers",
        "Musical Instruments",
        "Sports Equipment",
        "Other"
    ]
