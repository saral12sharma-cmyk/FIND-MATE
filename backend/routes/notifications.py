import json
from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from ..models import Notification, LostReport, FoundReport
from ..ml.matcher import ItemMatcher

notifications_bp = Blueprint('notifications', __name__)

def get_db(request):
    """Helper to retrieve DB session stored in app context."""
    return request.environ['db_session']

def trigger_auto_notifications(db: Session, report, report_type: str, min_match_score: float = 50.0):
    """
    Runs the AI matching algorithm upon report creation and generates notifications
    for any strong candidate matches. Prevents duplicate notifications for the same pair.
    """
    try:
        matcher = ItemMatcher(min_threshold=min_match_score / 100.0)

        if report_type == 'lost':
            # Compare newly created lost report against existing candidate found reports
            candidates_db = db.query(FoundReport).filter(
                FoundReport.status.in_(['Open', 'Matched'])
            ).all()
            if not candidates_db:
                return []

            candidate_dicts = [c.to_dict(include_contact=False) for c in candidates_db]
            lost_dict = report.to_dict(include_contact=True)

            ranked_matches = matcher.match_query_against_candidates(
                lost_item=lost_dict,
                candidate_items=candidate_dicts,
                top_k=10
            )

            created_notifications = []
            for match in ranked_matches:
                score = match.get('overall_score', 0.0)
                if score < min_match_score:
                    continue

                found_item = match['found_item']
                found_id = found_item['id']

                # Prevent duplicate notification for the same pair (lost_id, found_id)
                exists = db.query(Notification).filter_by(
                    lost_id=report.id,
                    found_id=found_id
                ).first()
                if exists:
                    continue

                tags = match.get('tags', [])
                explanations = match.get('explanations', {})
                reasons = list(tags)
                if not reasons:
                    if explanations.get('category'):
                        reasons.append(explanations['category'])
                    if explanations.get('location'):
                        reasons.append(explanations['location'])

                details = {
                    'item_id': found_id,
                    'item_type': 'found',
                    'item_name': found_item.get('item_name', ''),
                    'category': found_item.get('category', ''),
                    'location': found_item.get('location', ''),
                    'date': found_item.get('date_found', ''),
                    'brand': found_item.get('brand', ''),
                    'color': found_item.get('color', ''),
                    'description': (found_item.get('description', '') or '')[:200]
                }

                notif = Notification(
                    recipient_email=report.contact_email or "",
                    recipient_name=report.contact_name or "",
                    lost_id=report.id,
                    found_id=found_id,
                    item_name=report.item_name,
                    matched_item_name=found_item.get('item_name', ''),
                    similarity_score=score,
                    match_reasons_json=json.dumps(reasons),
                    matched_item_details_json=json.dumps(details),
                    is_read=False
                )
                db.add(notif)
                created_notifications.append(notif)

            if created_notifications:
                db.commit()
            return created_notifications

        elif report_type == 'found':
            # Compare newly created found report against existing open lost reports
            lost_candidates = db.query(LostReport).filter(
                LostReport.status.in_(['Open', 'Matched'])
            ).all()
            if not lost_candidates:
                return []

            found_dict = report.to_dict(include_contact=False)
            created_notifications = []

            for lost in lost_candidates:
                lost_dict = lost.to_dict(include_contact=True)
                ranked_matches = matcher.match_query_against_candidates(
                    lost_item=lost_dict,
                    candidate_items=[found_dict],
                    top_k=1
                )

                if not ranked_matches:
                    continue

                match = ranked_matches[0]
                score = match.get('overall_score', 0.0)
                if score < min_match_score:
                    continue

                # Check duplicate notification
                exists = db.query(Notification).filter_by(
                    lost_id=lost.id,
                    found_id=report.id
                ).first()
                if exists:
                    continue

                tags = match.get('tags', [])
                explanations = match.get('explanations', {})
                reasons = list(tags)
                if not reasons:
                    if explanations.get('category'):
                        reasons.append(explanations['category'])
                    if explanations.get('location'):
                        reasons.append(explanations['location'])

                details = {
                    'item_id': report.id,
                    'item_type': 'found',
                    'item_name': report.item_name,
                    'category': report.category,
                    'location': report.location,
                    'date': report.date_found,
                    'brand': report.brand or '',
                    'color': report.color or '',
                    'description': (report.description or '')[:200]
                }

                notif = Notification(
                    recipient_email=lost.contact_email or "",
                    recipient_name=lost.contact_name or "",
                    lost_id=lost.id,
                    found_id=report.id,
                    item_name=lost.item_name,
                    matched_item_name=report.item_name,
                    similarity_score=score,
                    match_reasons_json=json.dumps(reasons),
                    matched_item_details_json=json.dumps(details),
                    is_read=False
                )
                db.add(notif)
                created_notifications.append(notif)

            if created_notifications:
                db.commit()
            return created_notifications

    except Exception as e:
        print(f"[FindMate] Warning in auto-notification trigger: {e}")
        return []

@notifications_bp.route('', methods=['GET'])
def list_notifications():
    """Retrieve notifications with unread counts and optional filtering."""
    db: Session = get_db(request)
    query = db.query(Notification)

    email = request.args.get('email', '').strip()
    if email:
        query = query.filter(Notification.recipient_email.ilike(email))

    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    if unread_only:
        query = query.filter(Notification.is_read == False)

    notifications = query.order_by(Notification.created_at.desc()).all()
    
    # Calculate unread count across all (or the user's) notifications
    unread_count_query = db.query(Notification).filter(Notification.is_read == False)
    if email:
        unread_count_query = unread_count_query.filter(Notification.recipient_email.ilike(email))
    unread_count = unread_count_query.count()

    return jsonify({
        'success': True,
        'count': len(notifications),
        'unread_count': unread_count,
        'data': [n.to_dict() for n in notifications]
    }), 200

@notifications_bp.route('/<int:notification_id>/read', methods=['PATCH'])
def mark_notification_read(notification_id):
    """Mark a single notification as read."""
    db: Session = get_db(request)
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        return jsonify({'success': False, 'error': f'Notification #{notification_id} not found.'}), 404

    notif.is_read = True
    db.commit()

    return jsonify({
        'success': True,
        'message': 'Notification marked as read.',
        'data': notif.to_dict()
    }), 200

@notifications_bp.route('/mark-all-read', methods=['POST'])
def mark_all_read():
    """Mark all notifications (or all for a specific user) as read."""
    db: Session = get_db(request)
    data = request.get_json(silent=True) or {}
    email = data.get('email', request.args.get('email', '')).strip()

    query = db.query(Notification).filter(Notification.is_read == False)
    if email:
        query = query.filter(Notification.recipient_email.ilike(email))

    updated_count = query.update({Notification.is_read: True}, synchronize_session=False)
    db.commit()

    return jsonify({
        'success': True,
        'message': f"Marked {updated_count} notification(s) as read.",
        'count': updated_count
    }), 200

@notifications_bp.route('/<int:notification_id>', methods=['DELETE'])
def delete_notification(notification_id):
    """Delete a notification."""
    db: Session = get_db(request)
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        return jsonify({'success': False, 'error': 'Notification not found.'}), 404

    db.delete(notif)
    db.commit()

    return jsonify({
        'success': True,
        'message': 'Notification deleted successfully.'
    }), 200
