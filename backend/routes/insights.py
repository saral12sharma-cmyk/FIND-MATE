import os
from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from sqlalchemy import func
from collections import Counter

from ..models import LostReport, FoundReport, MatchRecord
from ..ml.classifier import MatchClassifier
from ..ml.matcher import ItemMatcher
from ..config import DATA_DIR, Config

insights_bp = Blueprint('insights', __name__)

def get_db(request):
    return request.environ['db_session']

# Global singleton for classifier to cache evaluation results
_classifier_instance = MatchClassifier()

@insights_bp.route('/eda', methods=['GET'])
def get_eda_insights():
    """
    Computes real-time Exploratory Data Analysis metrics across
    Lost and Found reports in the database for frontend visualization.
    """
    db: Session = get_db(request)

    lost_reports = db.query(LostReport).all()
    found_reports = db.query(FoundReport).all()
    matches = db.query(MatchRecord).all()

    total_lost = len(lost_reports)
    total_found = len(found_reports)
    total_matches = len(matches)
    total_recovered = db.query(LostReport).filter(LostReport.status.in_(['Recovered', 'Matched'])).count()

    # Category distributions
    lost_categories = Counter([r.category for r in lost_reports])
    found_categories = Counter([r.category for r in found_reports])
    
    # Merge all unique categories
    all_categories = sorted(list(set(list(lost_categories.keys()) + list(found_categories.keys()))))
    category_chart = [
        {
            'category': cat,
            'lost': lost_categories.get(cat, 0),
            'found': found_categories.get(cat, 0),
            'total': lost_categories.get(cat, 0) + found_categories.get(cat, 0)
        }
        for cat in all_categories
    ]

    # Location hotspots (Top 10)
    locations = [r.location for r in lost_reports + found_reports if r.location]
    loc_counter = Counter(locations)
    top_locations = [
        {'location': loc, 'count': count}
        for loc, count in loc_counter.most_common(10)
    ]

    # Status distribution
    status_counter = Counter([r.status for r in lost_reports + found_reports])
    status_chart = [
        {'status': status, 'count': count}
        for status, count in status_counter.items()
    ]

    # Monthly timelines
    dates = []
    for r in lost_reports:
        if r.date_lost:
            dates.append((r.date_lost[:7], 'lost'))
    for r in found_reports:
        if r.date_found:
            dates.append((r.date_found[:7], 'found'))
    
    months = sorted(list(set([d[0] for d in dates if len(d[0]) == 7])))[-12:]
    timeline_chart = []
    for m in months:
        l_cnt = sum(1 for d in dates if d[0] == m and d[1] == 'lost')
        f_cnt = sum(1 for d in dates if d[0] == m and d[1] == 'found')
        timeline_chart.append({'month': m, 'lost': l_cnt, 'found': f_cnt})

    return jsonify({
        'success': True,
        'summary': {
            'total_lost': total_lost,
            'total_found': total_found,
            'total_reports': total_lost + total_found,
            'total_matches_logged': total_matches,
            'total_recovered': total_recovered,
            'recovery_rate': round((total_recovered / max(1, total_lost)) * 100, 1)
        },
        'category_distribution': category_chart,
        'location_hotspots': top_locations,
        'status_distribution': status_chart,
        'timeline': timeline_chart
    }), 200

@insights_bp.route('/ml-pipeline', methods=['GET'])
def get_ml_pipeline_info():
    """
    Returns mathematical and architectural documentation of the ML matching pipeline
    for students preparing for technical project viva.
    """
    return jsonify({
        'success': True,
        'pipeline_steps': [
            {
                'step': 1,
                'name': 'Input Normalization & Text Preprocessing',
                'description': 'Converts all textual fields to lowercase, collapses extraneous whitespace, strips noise characters while preserving model numbers (e.g., iPhone 13, ThinkPad X1), and standardizes synonyms into canonical taxonomy categories.'
            },
            {
                'step': 2,
                'name': 'Document Synthesis (Rich Representation)',
                'description': 'Combines Item Name, Brand, Color, Category, Description, and Location into an engineered document string. High-salience tokens (Name and Brand) are given frequency emphasis.'
            },
            {
                'step': 3,
                'name': 'TF-IDF Vectorization',
                'formula': 'TF-IDF(t, d, D) = TF(t, d) * (ln((1 + |D|) / (1 + DF(t))) + 1)',
                'description': 'Calculates Term Frequency - Inverse Document Frequency with unigrams and bigrams (1, 2) and sublinear TF scaling (1 + log(TF)) to penalize frequent words and highlight distinctive keywords.'
            },
            {
                'step': 4,
                'name': 'Cosine Similarity Computation',
                'formula': 'cos_sim(u, v) = (u . v) / (||u|| * ||v||)',
                'description': 'Computes the cosine of the angle between query vector and candidate item vectors in Euclidean space, yielding a scale-invariant similarity in range [0, 1].'
            },
            {
                'step': 5,
                'name': 'Hybrid Multi-Factor Scoring',
                'formula': 'S_overall = w_text * S_text + w_cat * S_cat + w_loc * S_loc + w_date * S_date',
                'weights': Config.DEFAULT_WEIGHTS,
                'description': 'Blends textual similarity with category agreement, tokenized location overlap, and exponential date decay (exp(-lambda * delta_days)) so candidates found reasonably after loss date are scored favorably without hard filtering.'
            },
            {
                'step': 6,
                'name': 'Explainability Generation',
                'description': 'Generates transparent factor breakdown pills (e.g. text similarity %, location proximity, category agreement) and clarifies that similarity is an algorithmic aid, not ground-truth physical certification.'
            }
        ],
        'second_stage_classifier': {
            'algorithm': 'Logistic Regression with Standard Scaler',
            'features': ['text_similarity', 'category_agreement', 'location_proximity', 'date_proximity', 'brand_match', 'color_match'],
            'purpose': 'Supervised candidate re-ranking when labelled pairs are available.'
        }
    }), 200

@insights_bp.route('/evaluate-classifier', methods=['POST'])
def evaluate_classifier():
    """
    Triggers training and cross-validation of the second-stage Logistic Regression model
    on the benchmark paired dataset and returns standard evaluation metrics.
    """
    csv_path = os.path.join(DATA_DIR, 'synthetic_evaluation_pairs.csv')
    if not os.path.exists(csv_path):
        return jsonify({
            'success': False,
            'error': f"Evaluation dataset not found at {csv_path}."
        }), 404

    matcher = ItemMatcher()
    try:
        metrics = _classifier_instance.train_and_evaluate(csv_path, matcher)
        return jsonify({
            'success': True,
            'metrics': metrics
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f"Evaluation pipeline failed: {str(e)}"
        }), 500
