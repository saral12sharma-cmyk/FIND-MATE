import os
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

from .preprocessor import TextPreprocessor

class MatchClassifier:
    """
    Optional second-stage supervised classifier using Logistic Regression.
    Trained on paired candidate features [text_sim, category_agree, loc_sim, date_sim, brand_match, color_match].
    
    Data Integrity Disclaimer:
    Evaluated only when labelled training pairs are provided. 
    Synthetic pairs are explicitly flagged to avoid misleading performance claims.
    """

    def __init__(self):
        self.model = None
        self.is_trained = False
        self.last_metrics = None
        self.feature_names = [
            'text_similarity', 
            'category_agreement', 
            'location_proximity', 
            'date_proximity', 
            'brand_match', 
            'color_match'
        ]

    def extract_pair_features(self, lost: Dict[str, Any], found: Dict[str, Any], matcher) -> np.ndarray:
        """
        Extracts numerical feature vector for a single (lost, found) pair.
        """
        # 1. Text Similarity via TF-IDF Cosine
        t1 = TextPreprocessor.build_rich_text_representation(lost)
        t2 = TextPreprocessor.build_rich_text_representation(found)
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words='english', min_df=1)
        try:
            tfidf = vec.fit_transform([t1, t2])
            text_sim = float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])
        except Exception:
            text_sim = 0.0

        # 2. Category Agreement
        cat_sim, _ = matcher.calculate_category_score(lost.get('category', ''), found.get('category', ''))

        # 3. Location Overlap
        loc_sim, _ = matcher.calculate_location_score(lost.get('location', ''), found.get('location', ''))

        # 4. Date Proximity
        date_sim, _, _ = matcher.calculate_date_score(lost.get('date_lost', ''), found.get('date_found', ''))

        # 5. Brand Match
        b1 = TextPreprocessor.clean_text(lost.get('brand', ''))
        b2 = TextPreprocessor.clean_text(found.get('brand', ''))
        brand_match = 1.0 if (b1 and b2 and b1 == b2) else (0.5 if not b1 or not b2 else 0.0)

        # 6. Color Match
        c1 = TextPreprocessor.clean_text(lost.get('color', ''))
        c2 = TextPreprocessor.clean_text(found.get('color', ''))
        color_match = 1.0 if (c1 and c2 and c1 == c2) else (0.5 if not c1 or not c2 else 0.0)

        return np.array([text_sim, cat_sim, loc_sim, date_sim, brand_match, color_match])

    def train_and_evaluate(self, csv_path: str, matcher) -> Dict[str, Any]:
        """
        Trains Logistic Regression pipeline on paired CSV data.
        Expected columns:
        lost_name, lost_category, lost_desc, lost_color, lost_brand, lost_location, lost_date,
        found_name, found_category, found_desc, found_color, found_brand, found_location, found_date,
        is_match (1 for positive match, 0 for negative non-match)
        """
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Paired evaluation dataset not found at {csv_path}")

        df = pd.read_csv(csv_path)
        required_cols = ['is_match']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Required label column '{col}' missing from paired dataset.")

        feature_rows = []
        labels = []

        for _, row in df.iterrows():
            lost_item = {
                'item_name': str(row.get('lost_name', '')),
                'category': str(row.get('lost_category', '')),
                'description': str(row.get('lost_desc', '')),
                'color': str(row.get('lost_color', '')),
                'brand': str(row.get('lost_brand', '')),
                'location': str(row.get('lost_location', '')),
                'date_lost': str(row.get('lost_date', ''))
            }
            found_item = {
                'item_name': str(row.get('found_name', '')),
                'category': str(row.get('found_category', '')),
                'description': str(row.get('found_desc', '')),
                'color': str(row.get('found_color', '')),
                'brand': str(row.get('found_brand', '')),
                'location': str(row.get('found_location', '')),
                'date_found': str(row.get('found_date', ''))
            }
            feats = self.extract_pair_features(lost_item, found_item, matcher)
            feature_rows.append(feats)
            labels.append(int(row['is_match']))

        X = np.array(feature_rows)
        y = np.array(labels)

        if len(y) < 10 or len(set(y)) < 2:
            raise ValueError("Dataset too small or lacks class diversity for training.")

        # Train/Test Split (70/30) with stratify to preserve positive/negative ratio
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.30, random_state=42, stratify=y
        )

        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('clf', LogisticRegression(C=1.0, max_iter=1000, random_state=42))
        ])

        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)

        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, zero_division=0))
        rec = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))
        cm = confusion_matrix(y_test, y_pred).tolist()

        # Extract learned feature coefficients
        coefficients = pipeline.named_steps['clf'].coef_[0]
        coef_dict = {
            feat: round(float(coef), 3) 
            for feat, coef in zip(self.feature_names, coefficients)
        }

        self.model = pipeline
        self.is_trained = True
        self.last_metrics = {
            'accuracy': round(acc, 4),
            'precision': round(prec, 4),
            'recall': round(rec, 4),
            'f1_score': round(f1, 4),
            'confusion_matrix': cm,
            'train_samples': int(len(y_train)),
            'test_samples': int(len(y_test)),
            'feature_weights': coef_dict,
            'data_provenance': 'Synthetic Paired Benchmark Dataset (Used strictly for pipeline verification; not certified real-world pairs)'
        }
        return self.last_metrics
