import re
from typing import Optional

class TextPreprocessor:
    """
    Handles textual data normalization, missing value imputation,
    and category standardization for the FindMate ML matching pipeline.
    """

    # Category taxonomy synonym dictionary
    CATEGORY_SYNONYMS = {
        "Electronics": [
            "phone", "mobile", "cellphone", "smartphone", "iphone", "samsung", 
            "laptop", "macbook", "charger", "powerbank", "earphone", "airpod", 
            "headphones", "tablet", "ipad", "camera", "smartwatch", "kindle", "electronic"
        ],
        "Bags & Luggage": [
            "bag", "backpack", "knapsack", "satchel", "suitcase", "trolley", "luggage", "duffle", 
            "handbag", "briefcase", "rucksack", "tote", "pouch", "baggage"
        ],
        "Wallets & Purses": [
            "wallet", "purse", "clutch", "coin pouch", "money clip", "cardholder"
        ],
        "Keys & Locks": [
            "key", "keys", "keychain", "car key", "bike key", "lock", "padlock", "fob"
        ],
        "Clothing & Apparel": [
            "jacket", "coat", "hoodie", "sweater", "shirt", "pants", "jeans", 
            "cap", "hat", "scarf", "gloves", "shoe", "shoes", "umbrella", "shawl"
        ],
        "Jewelry & Watches": [
            "watch", "wristwatch", "ring", "chain", "necklace", "earring", 
            "bracelet", "bangle", "gold", "silver", "pendant"
        ],
        "Books & Stationery": [
            "book", "notebook", "diary", "textbook", "pen", "pencil", 
            "calculator", "folder", "register", "stationery"
        ],
        "IDs & Documents": [
            "id", "card", "identity", "passport", "license", "pan", "aadhar", 
            "driving license", "voter id", "atm", "debit card", "credit card", "certificate"
        ],
        "Accessories & Eyewear": [
            "glasses", "sunglasses", "spectacles", "specs", "goggles", "belt", "hairband"
        ],
        "Bottles & Containers": [
            "bottle", "flask", "water bottle", "thermos", "tumbler", "sipper", "hydro flask", "milton", "tupperware", "container"
        ],
        "Musical Instruments": [
            "guitar", "flute", "keyboard", "violin", "harmonica", "ukulele", "instrument"
        ],
        "Sports Equipment": [
            "racket", "ball", "bat", "badminton", "cricket", "gym", "football", "skateboard"
        ]
    }

    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Normalize raw text:
        - Convert None/NaN to empty string
        - Lowercase
        - Remove excessive punctuation while preserving alphanumeric tokens & model numbers
        - Collapse multiple whitespaces
        """
        if text is None or not isinstance(text, str):
            return ""
        
        # Lowercase
        text = text.lower()
        
        # Replace hyphens and underscores with spaces to keep word boundaries
        text = re.sub(r'[-_]', ' ', text)
        
        # Remove special characters except alphanumeric and whitespace
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        
        # Collapse multiple whitespace characters into a single space
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    @classmethod
    def standardize_category(cls, raw_category: Optional[str], fallback_text: str = "") -> str:
        """
        Standardizes an arbitrary category string into one of the controlled categories.
        If the raw_category is missing or unrecognized, examines the fallback text (name/description).
        """
        cleaned_cat = cls.clean_text(raw_category)
        
        # Exact or partial match on known synonyms
        for standard_cat, synonyms in cls.CATEGORY_SYNONYMS.items():
            if cleaned_cat == cls.clean_text(standard_cat):
                return standard_cat
            for syn in synonyms:
                if syn in cleaned_cat:
                    return standard_cat
                    
        # If raw_category wasn't conclusive, inspect fallback text (e.g. item name)
        cleaned_fallback = cls.clean_text(fallback_text)
        if cleaned_fallback:
            for standard_cat, synonyms in cls.CATEGORY_SYNONYMS.items():
                for syn in synonyms:
                    # Token match in fallback text
                    if re.search(r'\b' + re.escape(syn) + r'\b', cleaned_fallback):
                        return standard_cat
                        
        return "Other"

    @classmethod
    def build_rich_text_representation(cls, item_dict: dict) -> str:
        """
        Synthesizes a high-signal text representation for vectorization.
        Combines item name, standardized category, brand, color, and description.
        Weighting emphasis is given by repeating higher-salience attributes (name and brand).
        """
        name = cls.clean_text(item_dict.get('item_name', ''))
        category = cls.clean_text(item_dict.get('category', ''))
        brand = cls.clean_text(item_dict.get('brand', ''))
        color = cls.clean_text(item_dict.get('color', ''))
        description = cls.clean_text(item_dict.get('description', ''))
        location = cls.clean_text(item_dict.get('location', ''))

        # Name and brand carry high discriminative power, so we include them with emphasis
        tokens = [
            name,
            name,           # Repeat name to boost term frequency in TF-IDF
            brand,
            brand,          # Repeat brand
            color,
            category,
            description,
            location
        ]
        
        combined = " ".join([t for t in tokens if t])
        return re.sub(r'\s+', ' ', combined).strip()
