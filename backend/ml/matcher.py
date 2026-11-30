import math
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .preprocessor import TextPreprocessor

class ItemMatcher:
    """
    Core AI matching engine that evaluates candidate Found reports against a Lost query
    using TF-IDF text vectorization, cosine similarity, category agreement,
    location overlap, and date proximity heuristics.
    """

    def __init__(self, weights: Dict[str, float] = None, min_threshold: float = 0.20):
        # Default weights documented in Viva & project specs
        self.weights = weights or {
            'text': 0.55,       # Weight for TF-IDF Cosine Similarity
            'category': 0.20,   # Weight for category agreement
            'location': 0.15,   # Weight for location overlap
            'date': 0.10        # Weight for date proximity
        }
        # Normalize weights to sum exactly to 1.0
        total_w = sum(self.weights.values())
        if total_w > 0:
            self.weights = {k: v / total_w for k, v in self.weights.items()}
            
        self.min_threshold = min_threshold

    def calculate_category_score(self, lost_cat: str, found_cat: str) -> Tuple[float, str]:
        """
        Calculates category agreement.
        Handles broad/missing categories gracefully without hard excluding valid candidates.
        """
        c1 = TextPreprocessor.standardize_category(lost_cat)
        c2 = TextPreprocessor.standardize_category(found_cat)
        
        if c1 == c2:
            return 1.0, f"Exact category match ({c1})"
        elif c1 == "Other" or c2 == "Other":
            return 0.5, "Broad or unspecified category"
        else:
            return 0.2, f"Category mismatch ({c1} vs {c2})"

    def calculate_location_score(self, loc1: str, loc2: str) -> Tuple[float, str]:
        """
        Computes location overlap based on token overlap (Jaccard similarity) and substring containment.
        Neutral score (0.5) if either location is missing.
        """
        l1 = TextPreprocessor.clean_text(loc1)
        l2 = TextPreprocessor.clean_text(loc2)

        if not l1 or not l2:
            return 0.5, "Location unspecified"

        if l1 == l2:
            return 1.0, "Identical location reported"

        tokens1 = set(l1.split())
        tokens2 = set(l2.split())

        intersection = tokens1.intersection(tokens2)
        if intersection:
            jaccard = len(intersection) / len(tokens1.union(tokens2))
            # Substring match bonus
            is_sub = (l1 in l2) or (l2 in l1)
            score = min(1.0, jaccard + (0.3 if is_sub else 0.1))
            common_words = ", ".join(list(intersection)[:3])
            return score, f"Location proximity match (shared: '{common_words}')"

        return 0.2, "Different locations reported"

    def calculate_date_score(self, date_lost_str: str, date_found_str: str) -> Tuple[float, Optional[int], str]:
        """
        Evaluates temporal plausibility:
        - Found date on or after lost date: exponential decay score = exp(-lambda * delta_days).
        - Found date slightly before lost date (within 5 days): soft decay to accommodate memory errors.
        - Missing or unparseable dates: returns 0.5 (neutral fallback).
        """
        if not date_lost_str or not date_found_str:
            return 0.5, None, "Date information incomplete"

        try:
            d_lost = datetime.strptime(str(date_lost_str).strip()[:10], "%Y-%m-%d")
            d_found = datetime.strptime(str(date_found_str).strip()[:10], "%Y-%m-%d")
        except Exception:
            return 0.5, None, "Invalid date format"

        delta_days = (d_found - d_lost).days

        if delta_days >= 0:
            # Item found after or on the day lost: decay factor lambda = 0.04
            # 0 days: 1.00, 3 days: 0.88, 7 days: 0.75, 14 days: 0.57, 30 days: 0.30
            decay_rate = 0.04
            score = math.exp(-decay_rate * delta_days)
            if delta_days == 0:
                explanation = "Found on the same date reported lost"
            elif delta_days == 1:
                explanation = "Found 1 day after reported lost"
            else:
                explanation = f"Found {delta_days} days after reported lost"
            return score, delta_days, explanation
        else:
            # Found date is earlier than lost date (reporting inaccuracy)
            abs_delta = abs(delta_days)
            if abs_delta <= 5:
                # Soft penalty for slight memory offset
                score = math.exp(-0.25 * abs_delta)
                explanation = f"Found {abs_delta} days before stated lost date (possible reporting discrepancy)"
            else:
                score = 0.1
                explanation = f"Reported found {abs_delta} days before lost date"
            return score, delta_days, explanation

    def match_query_against_candidates(
        self,
        lost_item: Dict[str, Any],
        candidate_items: List[Dict[str, Any]],
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Executes the end-to-end matching pipeline:
        1. Formulates rich text representations for query and candidates.
        2. Fits TF-IDF vectorizer and computes cosine similarity.
        3. Computes multi-factor scores (category, location, date).
        4. Blends scores into a weighted hybrid score.
        5. Generates human-explainable factors and sorts top candidates.
        """
        if not candidate_items:
            return []

        # 1. Build rich representations
        lost_text = TextPreprocessor.build_rich_text_representation(lost_item)
        candidate_texts = [
            TextPreprocessor.build_rich_text_representation(cand)
            for cand in candidate_items
        ]

        # 2. TF-IDF Vectorization
        # Use unigrams & bigrams, English stopwords, sublinear TF scaling
        corpus = [lost_text] + candidate_texts
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words='english',
            sublinear_tf=True,
            min_df=1
        )
        tfidf_matrix = vectorizer.fit_transform(corpus)
        query_vec = tfidf_matrix[0:1]
        cand_vecs = tfidf_matrix[1:]

        # Cosine similarity array [1 x N] -> [N]
        cos_sims = cosine_similarity(query_vec, cand_vecs)[0]

        # 3. Hybrid Multi-Factor Scoring
        ranked_results = []
        for idx, cand in enumerate(candidate_items):
            text_sim = float(cos_sims[idx])

            cat_score, cat_exp = self.calculate_category_score(
                lost_item.get('category', ''),
                cand.get('category', '')
            )

            loc_score, loc_exp = self.calculate_location_score(
                lost_item.get('location', ''),
                cand.get('location', '')
            )

            date_score, delta_days, date_exp = self.calculate_date_score(
                lost_item.get('date_lost', ''),
                cand.get('date_found', '')
            )

            # Weighted sum formula: S = w_text*S_text + w_cat*S_cat + w_loc*S_loc + w_date*S_date
            overall_score = (
                self.weights['text'] * text_sim +
                self.weights['category'] * cat_score +
                self.weights['location'] * loc_score +
                self.weights['date'] * date_score
            )
            # Clip between 0.0 and 1.0
            overall_score = max(0.0, min(1.0, overall_score))

            # Filter below threshold
            if overall_score < self.min_threshold:
                continue

            # Build human-explainable tags & factors
            explanation_tags = []
            if text_sim >= 0.70:
                explanation_tags.append("High text similarity")
            elif text_sim >= 0.40:
                explanation_tags.append("Moderate text overlap")

            if cat_score == 1.0:
                explanation_tags.append("Identical category")

            if loc_score >= 0.70:
                explanation_tags.append("Location match")

            if delta_days is not None and 0 <= delta_days <= 3:
                explanation_tags.append("Close timeframe")

            ranked_results.append({
                'found_item': cand,
                'overall_score': round(overall_score * 100, 1),
                'scores_breakdown': {
                    'text_similarity': round(text_sim * 100, 1),
                    'category_agreement': round(cat_score * 100, 1),
                    'location_proximity': round(loc_score * 100, 1),
                    'date_proximity': round(date_score * 100, 1)
                },
                'explanations': {
                    'category': cat_exp,
                    'location': loc_exp,
                    'date': date_exp
                },
                'tags': explanation_tags,
                'disclaimer': "This score reflects relative feature & textual similarity and is not a guarantee of physical item identity."
            })

        # Sort descending by overall score
        ranked_results.sort(key=lambda x: x['overall_score'], reverse=True)

        return ranked_results[:top_k]

    def check_duplicate_report(
        self,
        new_item: Dict[str, Any],
        existing_reports: List[Dict[str, Any]],
        threshold: float = 0.70
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluates a new report against existing reports of the SAME type to detect duplicates.
        Compares Item Name, Description, Category, Color, Brand, and Location.
        Returns duplicate warning details if similarity >= threshold, else None.
        """
        if not existing_reports:
            return None

        new_text = TextPreprocessor.build_rich_text_representation(new_item)
        existing_texts = [
            TextPreprocessor.build_rich_text_representation(item)
            for item in existing_reports
        ]

        corpus = [new_text] + existing_texts
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words='english',
            sublinear_tf=True,
            min_df=1
        )
        try:
            tfidf_matrix = vectorizer.fit_transform(corpus)
            cos_sims = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])[0]
        except Exception:
            return None

        new_cat = new_item.get('category', '')
        new_loc = new_item.get('location', '')
        new_brand = TextPreprocessor.clean_text(new_item.get('brand', ''))
        new_color = TextPreprocessor.clean_text(new_item.get('color', ''))

        best_score = 0.0
        best_match = None
        best_breakdown = None

        for idx, exist_item in enumerate(existing_reports):
            # Skip comparing against itself if updating an existing report with same ID
            if exist_item.get('id') and new_item.get('id') and exist_item.get('id') == new_item.get('id'):
                continue

            text_sim = float(cos_sims[idx])

            cat_score, _ = self.calculate_category_score(
                new_cat,
                exist_item.get('category', '')
            )

            loc_score, _ = self.calculate_location_score(
                new_loc,
                exist_item.get('location', '')
            )

            exist_brand = TextPreprocessor.clean_text(exist_item.get('brand', ''))
            if new_brand and exist_brand:
                brand_score = 1.0 if new_brand in exist_brand or exist_brand in new_brand else 0.2
            else:
                brand_score = 0.5

            exist_color = TextPreprocessor.clean_text(exist_item.get('color', ''))
            if new_color and exist_color:
                color_score = 1.0 if new_color in exist_color or exist_color in new_color else 0.2
            else:
                color_score = 0.5

            # If categories are strongly mismatched, penalize heavily
            cat_penalty = 1.0
            std_new_cat = TextPreprocessor.standardize_category(new_cat)
            std_exist_cat = TextPreprocessor.standardize_category(exist_item.get('category', ''))
            if std_new_cat != "Other" and std_exist_cat != "Other" and std_new_cat != std_exist_cat:
                cat_penalty = 0.35

            dup_score = (
                0.55 * text_sim +
                0.20 * cat_score +
                0.15 * loc_score +
                0.05 * brand_score +
                0.05 * color_score
            ) * cat_penalty

            dup_score = max(0.0, min(1.0, dup_score))

            if dup_score > best_score:
                best_score = dup_score
                best_match = exist_item
                best_breakdown = {
                    'text_similarity': round(text_sim * 100, 1),
                    'category_agreement': round(cat_score * 100, 1),
                    'location_proximity': round(loc_score * 100, 1),
                    'brand_agreement': round(brand_score * 100, 1),
                    'color_agreement': round(color_score * 100, 1)
                }

        if best_match and best_score >= threshold:
            return {
                'is_duplicate': True,
                'similarity_score': round(best_score * 100, 1),
                'existing_report': best_match,
                'warning': "A similar item has already been reported.",
                'scores_breakdown': best_breakdown
            }

        return None
