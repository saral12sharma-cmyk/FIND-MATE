import json
from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session

from ..models import LostReport, FoundReport, MatchRecord
from ..ml.matcher import ItemMatcher
from ..config import Config

matching_bp = Blueprint('matching', __name__)

def get_db(request):
    return request.environ['db_session']

@matching_bp.route('/query', methods=['POST'])
def query_matches():
    """
    Evaluates candidate found items against a lost item query.
    Can accept either:
    1. 'lost_id': ID of an existing lost report in the database, OR
    2. 'lost_item': Dictionary containing item_name, category, description, location, date_lost, etc.
    """
    data = request.get_json() or {}
    db: Session = get_db(request)

    lost_id = data.get('lost_id')
    lost_item = None

    if lost_id:
        report = db.query(LostReport).filter(LostReport.id == lost_id).first()
        if not report:
            return jsonify({'success': False, 'error': f"Lost report with ID {lost_id} not found."}), 404
        lost_item = report.to_dict(include_contact=True)
    elif 'lost_item' in data:
        lost_item = data['lost_item']
        if not str(lost_item.get('item_name', '')).strip() and not str(lost_item.get('description', '')).strip():
            return jsonify({'success': False, 'error': "Item name or description is required for matching."}), 400
    else:
        return jsonify({'success': False, 'error': "Either 'lost_id' or 'lost_item' must be provided."}), 400

    # Retrieve candidate found reports
    # Include all Open and Matched items (exclude Closed / Resolved)
    candidate_query = db.query(FoundReport).filter(FoundReport.status != 'Closed')
    candidates_db = candidate_query.all()

    if not candidates_db:
        return jsonify({
            'success': True,
            'count': 0,
            'matches': [],
            'query_item': lost_item,
            'message': "No candidate found items currently registered in the database. Please report found items or load sample data."
        }), 200

    # Convert candidates to dicts
    # Note: mask contact info in candidate list for privacy
    candidates = [c.to_dict(include_contact=False) for c in candidates_db]

    # Custom weights and threshold if provided by client
    weights = data.get('weights', Config.DEFAULT_WEIGHTS)
    min_threshold = float(data.get('min_threshold', Config.DEFAULT_MIN_SCORE_THRESHOLD))
    top_k = int(data.get('top_k', 15))

    matcher = ItemMatcher(weights=weights, min_threshold=min_threshold)
    ranked_matches = matcher.match_query_against_candidates(
        lost_item=lost_item,
        candidate_items=candidates,
        top_k=top_k
    )

    return jsonify({
        'success': True,
        'count': len(ranked_matches),
        'query_item': lost_item,
        'matches': ranked_matches,
        'weights_used': matcher.weights,
        'min_threshold': min_threshold,
        'message': f"Found {len(ranked_matches)} candidate matches ranked by similarity score."
    }), 200

@matching_bp.route('/confirm', methods=['POST'])
def confirm_match():
    """
    Saves a match between a lost report and a found report,
    optionally updating their statuses to 'Matched'.
    """
    data = request.get_json() or {}
    lost_id = data.get('lost_id')
    found_id = data.get('found_id')
    score = float(data.get('score', 0.0))
    factors = data.get('factors', {})
    notes = data.get('notes', '')

    if not lost_id or not found_id:
        return jsonify({'success': False, 'error': "Both lost_id and found_id are required."}), 400

    db: Session = get_db(request)

    lost = db.query(LostReport).filter(LostReport.id == lost_id).first()
    found = db.query(FoundReport).filter(FoundReport.id == found_id).first()

    if not lost or not found:
        return jsonify({'success': False, 'error': "One or both reports do not exist."}), 404

    # Update reports status
    lost.status = 'Matched'
    found.status = 'Matched'

    match_record = MatchRecord(
        lost_id=lost_id,
        found_id=found_id,
        similarity_score=score,
        factors_json=json.dumps(factors),
        status='Confirmed',
        notes=notes
    )
    db.add(match_record)
    db.commit()

    return jsonify({
        'success': True,
        'message': "Match confirmed and reports updated to 'Matched'.",
        'data': match_record.to_dict()
    }), 201

@matching_bp.route('/records', methods=['GET'])
def list_match_records():
    """Retrieve saved match records with associated item summaries."""
    db: Session = get_db(request)
    records = db.query(MatchRecord).order_by(MatchRecord.created_at.desc()).all()
    
    results = []
    for r in records:
        r_dict = r.to_dict()
        lost = db.query(LostReport).filter(LostReport.id == r.lost_id).first()
        found = db.query(FoundReport).filter(FoundReport.id == r.found_id).first()
        r_dict['lost_item'] = lost.to_dict(include_contact=True) if lost else None
        r_dict['found_item'] = found.to_dict(include_contact=True) if found else None
        results.append(r_dict)

    return jsonify({
        'success': True,
        'count': len(results),
        'data': results
    }), 200
