from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from ..models import LostReport, FoundReport, ItemClaim
from ..ml.preprocessor import TextPreprocessor
from ..ml.matcher import ItemMatcher
from .notifications import trigger_auto_notifications

reports_bp = Blueprint('reports', __name__)

def get_db(request):
    """Helper to retrieve DB session stored in app context."""
    return request.environ['db_session']

DEMO_SOURCES = ['Synthetic_Demo', 'Campus_Demo', 'AAI_Reference_Sample']

@reports_bp.route('/check-duplicate', methods=['POST'])
def check_duplicate():
    """
    Compare a candidate report with existing reports of the SAME type to detect duplicates.
    Avoids comparing lost reports against found reports.
    """
    data = request.get_json() or {}
    report_type = str(data.get('report_type', 'lost')).strip().lower()
    item = data.get('item', {})
    threshold = float(data.get('threshold', 0.70))

    if report_type not in ['lost', 'found']:
        return jsonify({'success': False, 'error': "report_type must be 'lost' or 'found'"}), 400

    db: Session = get_db(request)
    matcher = ItemMatcher()

    if report_type == 'lost':
        existing = [r.to_dict(include_contact=True) for r in db.query(LostReport).filter(LostReport.status != 'Closed').all()]
    else:
        existing = [r.to_dict(include_contact=True) for r in db.query(FoundReport).filter(FoundReport.status != 'Closed').all()]

    dup_result = matcher.check_duplicate_report(item, existing, threshold=threshold)
    if dup_result:
        return jsonify({
            'success': True,
            'is_duplicate': True,
            'similarity_score': dup_result['similarity_score'],
            'warning': dup_result['warning'],
            'existing_report': dup_result['existing_report'],
            'scores_breakdown': dup_result['scores_breakdown']
        }), 200

    return jsonify({
        'success': True,
        'is_duplicate': False
    }), 200

@reports_bp.route('/lost', methods=['POST'])
def create_lost_report():
    """Submit a new lost-item report with validation, duplicate detection, and auto-matching notifications."""
    data = request.get_json() or {}
    
    # Required fields validation
    required = ['item_name', 'description', 'location', 'date_lost', 'contact_name']
    missing = [f for f in required if not str(data.get(f, '')).strip()]
    if missing:
        return jsonify({
            'success': False,
            'error': f"Missing required fields: {', '.join(missing)}"
        }), 400

    db: Session = get_db(request)

    # Clean & standardize inputs
    item_name = data.get('item_name', '').strip()
    raw_category = data.get('category', '').strip()
    standardized_cat = TextPreprocessor.standardize_category(raw_category, fallback_text=item_name)
    description = data.get('description', '').strip()
    color = data.get('color', '').strip()
    brand = data.get('brand', '').strip()
    location = data.get('location', '').strip()

    # Duplicate Report Detection (Lost compared ONLY against existing Lost reports)
    force_submit = bool(data.get('force_submit', False))
    if not force_submit:
        existing_lost = [
            r.to_dict(include_contact=True) 
            for r in db.query(LostReport).filter(LostReport.status != 'Closed').all()
        ]
        candidate_dict = {
            'item_name': item_name,
            'category': standardized_cat,
            'description': description,
            'color': color,
            'brand': brand,
            'location': location
        }
        matcher = ItemMatcher()
        dup_result = matcher.check_duplicate_report(candidate_dict, existing_lost, threshold=0.70)
        if dup_result:
            return jsonify({
                'success': False,
                'duplicate_warning': True,
                'warning': "A similar item has already been reported.",
                'similarity_score': dup_result['similarity_score'],
                'existing_report': dup_result['existing_report'],
                'scores_breakdown': dup_result['scores_breakdown']
            }), 409

    report = LostReport(
        item_name=item_name,
        category=standardized_cat,
        description=description,
        color=color,
        brand=brand,
        location=location,
        date_lost=data.get('date_lost', '').strip()[:10],
        contact_name=data.get('contact_name', '').strip(),
        contact_email=data.get('contact_email', '').strip(),
        contact_phone=data.get('contact_phone', '').strip(),
        image_path=data.get('image_path', '').strip(),
        status=data.get('status', 'Open'),
        source="User"
    )

    db.add(report)
    db.commit()

    # Trigger Automatic Match Notifications against candidate found reports
    notifs = trigger_auto_notifications(db, report, 'lost')

    return jsonify({
        'success': True,
        'message': "Lost item report registered successfully.",
        'data': report.to_dict(include_contact=True),
        'notifications_generated': len(notifs)
    }), 201

@reports_bp.route('/found', methods=['POST'])
def create_found_report():
    """Submit a new found-item report with validation, duplicate detection, and auto-matching notifications."""
    data = request.get_json() or {}

    required = ['item_name', 'description', 'location', 'date_found', 'finder_name']
    missing = [f for f in required if not str(data.get(f, '')).strip()]
    if missing:
        return jsonify({
            'success': False,
            'error': f"Missing required fields: {', '.join(missing)}"
        }), 400

    db: Session = get_db(request)

    item_name = data.get('item_name', '').strip()
    raw_category = data.get('category', '').strip()
    standardized_cat = TextPreprocessor.standardize_category(raw_category, fallback_text=item_name)
    description = data.get('description', '').strip()
    color = data.get('color', '').strip()
    brand = data.get('brand', '').strip()
    location = data.get('location', '').strip()

    # Duplicate Report Detection (Found compared ONLY against existing Found reports)
    force_submit = bool(data.get('force_submit', False))
    if not force_submit:
        existing_found = [
            r.to_dict(include_contact=True) 
            for r in db.query(FoundReport).filter(FoundReport.status != 'Closed').all()
        ]
        candidate_dict = {
            'item_name': item_name,
            'category': standardized_cat,
            'description': description,
            'color': color,
            'brand': brand,
            'location': location
        }
        matcher = ItemMatcher()
        dup_result = matcher.check_duplicate_report(candidate_dict, existing_found, threshold=0.70)
        if dup_result:
            return jsonify({
                'success': False,
                'duplicate_warning': True,
                'warning': "A similar item has already been reported.",
                'similarity_score': dup_result['similarity_score'],
                'existing_report': dup_result['existing_report'],
                'scores_breakdown': dup_result['scores_breakdown']
            }), 409

    report = FoundReport(
        item_name=item_name,
        category=standardized_cat,
        description=description,
        color=color,
        brand=brand,
        location=location,
        date_found=data.get('date_found', '').strip()[:10],
        finder_name=data.get('finder_name', '').strip(),
        contact_email=data.get('contact_email', '').strip(),
        contact_phone=data.get('contact_phone', '').strip(),
        handover_info=data.get('handover_info', '').strip(),
        image_path=data.get('image_path', '').strip(),
        status=data.get('status', 'Open'),
        source="User"
    )

    db.add(report)
    db.commit()

    # Trigger Automatic Match Notifications against candidate lost reports
    notifs = trigger_auto_notifications(db, report, 'found')

    return jsonify({
        'success': True,
        'message': "Found item report registered successfully.",
        'data': report.to_dict(include_contact=True),
        'notifications_generated': len(notifs)
    }), 201

@reports_bp.route('/lost', methods=['GET'])
def list_lost_reports():
    """Retrieve all lost reports with optional search and filters."""
    db: Session = get_db(request)
    query = db.query(LostReport)

    # Search query
    q = request.args.get('q', '').strip()
    if q:
        search_pattern = f"%{q}%"
        query = query.filter(
            (LostReport.item_name.ilike(search_pattern)) |
            (LostReport.description.ilike(search_pattern)) |
            (LostReport.location.ilike(search_pattern)) |
            (LostReport.brand.ilike(search_pattern))
        )

    # Category filter
    category = request.args.get('category', '').strip()
    if category and category != 'All':
        query = query.filter(LostReport.category == category)

    # Status filter
    status = request.args.get('status', '').strip()
    if status and status != 'All':
        query = query.filter(LostReport.status == status)

    # Location filter
    location = request.args.get('location', '').strip()
    if location:
        query = query.filter(LostReport.location.ilike(f"%{location}%"))

    # Source filter (Demo, Imported, User)
    source = request.args.get('source', '').strip()
    if source and source != 'All':
        if source == 'Demo':
            query = query.filter(LostReport.source.in_(DEMO_SOURCES))
        elif source == 'Imported':
            query = query.filter(LostReport.source.ilike("CSV_Import%"))
        elif source == 'User':
            query = query.filter(LostReport.source == "User")
        else:
            query = query.filter(LostReport.source == source)

    # Sorting
    query = query.order_by(LostReport.created_at.desc())
    reports = query.all()

    # Public view flag (whether to mask contact info)
    public_view = request.args.get('public', 'false').lower() == 'true'

    return jsonify({
        'success': True,
        'count': len(reports),
        'data': [r.to_dict(include_contact=not public_view) for r in reports]
    }), 200

@reports_bp.route('/found', methods=['GET'])
def list_found_reports():
    """Retrieve all found reports with optional search and filters."""
    db: Session = get_db(request)
    query = db.query(FoundReport)

    q = request.args.get('q', '').strip()
    if q:
        search_pattern = f"%{q}%"
        query = query.filter(
            (FoundReport.item_name.ilike(search_pattern)) |
            (FoundReport.description.ilike(search_pattern)) |
            (FoundReport.location.ilike(search_pattern)) |
            (FoundReport.brand.ilike(search_pattern))
        )

    category = request.args.get('category', '').strip()
    if category and category != 'All':
        query = query.filter(FoundReport.category == category)

    status = request.args.get('status', '').strip()
    if status and status != 'All':
        query = query.filter(FoundReport.status == status)

    location = request.args.get('location', '').strip()
    if location:
        query = query.filter(FoundReport.location.ilike(f"%{location}%"))

    # Source filter (Demo, Imported, User)
    source = request.args.get('source', '').strip()
    if source and source != 'All':
        if source == 'Demo':
            query = query.filter(FoundReport.source.in_(DEMO_SOURCES))
        elif source == 'Imported':
            query = query.filter(FoundReport.source.ilike("CSV_Import%"))
        elif source == 'User':
            query = query.filter(FoundReport.source == "User")
        else:
            query = query.filter(FoundReport.source == source)

    query = query.order_by(FoundReport.created_at.desc())
    reports = query.all()

    public_view = request.args.get('public', 'false').lower() == 'true'

    return jsonify({
        'success': True,
        'count': len(reports),
        'data': [r.to_dict(include_contact=not public_view) for r in reports]
    }), 200

@reports_bp.route('/lost/<int:report_id>', methods=['GET'])
def get_lost_report(report_id):
    """Fetch details of a single lost report."""
    db: Session = get_db(request)
    report = db.query(LostReport).filter(LostReport.id == report_id).first()
    if not report:
        return jsonify({'success': False, 'error': 'Lost report not found.'}), 404
    return jsonify({'success': True, 'data': report.to_dict(include_contact=True)}), 200

@reports_bp.route('/found/<int:report_id>', methods=['GET'])
def get_found_report(report_id):
    """Fetch details of a single found report."""
    db: Session = get_db(request)
    report = db.query(FoundReport).filter(FoundReport.id == report_id).first()
    if not report:
        return jsonify({'success': False, 'error': 'Found report not found.'}), 404
    return jsonify({'success': True, 'data': report.to_dict(include_contact=True)}), 200

@reports_bp.route('/<string:report_type>/<int:report_id>/status', methods=['PATCH'])
def update_report_status(report_type, report_id):
    """Update status of a report (Open, Matched, Recovered, Resolved, Closed)."""
    if report_type not in ['lost', 'found']:
        return jsonify({'success': False, 'error': 'Invalid report type.'}), 400

    data = request.get_json() or {}
    new_status = data.get('status', '').strip()
    valid_statuses = ['Open', 'Matched', 'Recovered', 'Resolved', 'Closed']
    if new_status not in valid_statuses:
        return jsonify({
            'success': False, 
            'error': f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}"
        }), 400

    db: Session = get_db(request)

    # Restriction: Only allow a found item to be marked as Recovered after an item claim is approved
    if report_type == 'found' and new_status == 'Recovered':
        approved_claim = db.query(ItemClaim).filter(
            ItemClaim.found_id == report_id,
            ItemClaim.status == 'Approved'
        ).first()
        if not approved_claim:
            return jsonify({
                'success': False,
                'error': 'Cannot mark found item as Recovered. An item claim must be verified and approved first.'
            }), 400

    model = LostReport if report_type == 'lost' else FoundReport
    report = db.query(model).filter(model.id == report_id).first()
    if not report:
        return jsonify({'success': False, 'error': f"{report_type.capitalize()} report not found."}), 404

    report.status = new_status
    report.updated_at = datetime.now(timezone.utc)
    db.commit()

    return jsonify({
        'success': True,
        'message': f"Report status successfully updated to {new_status}.",
        'data': report.to_dict(include_contact=True)
    }), 200

@reports_bp.route('/<string:report_type>/<int:report_id>', methods=['DELETE'])
def delete_report(report_type, report_id):
    """Delete a report."""
    if report_type not in ['lost', 'found']:
        return jsonify({'success': False, 'error': 'Invalid report type.'}), 400

    db: Session = get_db(request)
    model = LostReport if report_type == 'lost' else FoundReport
    report = db.query(model).filter(model.id == report_id).first()
    if not report:
        return jsonify({'success': False, 'error': 'Report not found.'}), 404

    db.delete(report)
    db.commit()

    return jsonify({
        'success': True,
        'message': f"{report_type.capitalize()} report deleted successfully."
    }), 200
