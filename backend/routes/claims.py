from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import re

from ..models import FoundReport, ItemClaim

claims_bp = Blueprint('claims', __name__)

def get_db(request):
    """Helper to retrieve DB session stored in app context."""
    return request.environ['db_session']

def is_authorized_reviewer(user_email: str, user_role: str, user_name: str, found_report: FoundReport) -> bool:
    """
    Check if the user is authorized to review or approve claims for a found item:
    1. Authorized administrator (role == 'admin')
    2. The original finder (email matches contact_email or name matches finder_name)
    """
    if str(user_role or '').strip().lower() in ['admin', 'administrator', 'staff']:
        return True

    user_email_clean = str(user_email or '').strip().lower()
    finder_email_clean = str(found_report.contact_email or '').strip().lower()
    if user_email_clean and finder_email_clean and user_email_clean == finder_email_clean:
        return True

    user_name_clean = str(user_name or '').strip().lower()
    finder_name_clean = str(found_report.finder_name or '').strip().lower()
    if user_name_clean and finder_name_clean and user_name_clean == finder_name_clean:
        return True

    return False

@claims_bp.route('', methods=['POST'])
def submit_claim():
    """Submit a new claim on a found item with private verification details."""
    data = request.get_json() or {}
    db: Session = get_db(request)

    found_id = data.get('found_id')
    claimant_name = str(data.get('claimant_name', '')).strip()
    claimant_email = str(data.get('claimant_email', '')).strip()
    claimant_phone = str(data.get('claimant_phone', '')).strip()
    claim_description = str(data.get('claim_description', '')).strip()
    verification_details = str(data.get('verification_details', '')).strip()

    # Validation
    if not found_id:
        return jsonify({'success': False, 'error': 'found_id is required.'}), 400

    found = db.query(FoundReport).filter(FoundReport.id == found_id).first()
    if not found:
        return jsonify({'success': False, 'error': f'Found report #{found_id} not found.'}), 404

    if found.status in ['Closed', 'Recovered']:
        return jsonify({
            'success': False, 
            'error': f'This item is already marked as {found.status} and is no longer accepting claims.'
        }), 400

    if not claimant_name:
        return jsonify({'success': False, 'error': 'Claimant name is required.'}), 400

    if not claimant_email:
        return jsonify({'success': False, 'error': 'Claimant email is required.'}), 400

    if not verification_details:
        return jsonify({
            'success': False, 
            'error': 'Private verification details are required (e.g. unique scratches, stickers, contents, serial numbers).'
        }), 400

    claim = ItemClaim(
        found_id=found_id,
        claimant_name=claimant_name,
        claimant_email=claimant_email,
        claimant_phone=claimant_phone,
        claim_description=claim_description,
        verification_details=verification_details,
        status='Pending'
    )
    db.add(claim)
    db.commit()

    return jsonify({
        'success': True,
        'message': 'Item claim submitted successfully. The item custodian or finder will review your verification details.',
        'data': claim.to_dict(include_verification=True)
    }), 201

@claims_bp.route('', methods=['GET'])
def list_claims():
    """
    List claims with authorization check for private verification details.
    Only the original finder, the claimant themselves, or an admin can view private details.
    """
    db: Session = get_db(request)
    query = db.query(ItemClaim)

    found_id = request.args.get('found_id')
    if found_id:
        try:
            query = query.filter(ItemClaim.found_id == int(found_id))
        except ValueError:
            return jsonify({'success': False, 'error': 'Invalid found_id.'}), 400

    status = request.args.get('status', '').strip()
    if status and status != 'All':
        query = query.filter(ItemClaim.status == status)

    claimant_email = request.args.get('claimant_email', '').strip()
    if claimant_email:
        query = query.filter(ItemClaim.claimant_email.ilike(claimant_email))

    user_email = request.args.get('user_email', '').strip().lower()
    user_role = request.args.get('role', '').strip().lower()
    user_name = request.args.get('user_name', '').strip()

    claims = query.order_by(ItemClaim.created_at.desc()).all()

    # Pre-fetch found reports for authorization verification
    found_ids = list({c.found_id for c in claims})
    found_map = {}
    if found_ids:
        found_items = db.query(FoundReport).filter(FoundReport.id.in_(found_ids)).all()
        found_map = {f.id: f for f in found_items}

    serialized = []
    for c in claims:
        found_rep = found_map.get(c.found_id)
        # Determine whether to expose private verification details
        is_admin = (user_role in ['admin', 'administrator', 'staff'])
        is_finder = (found_rep and is_authorized_reviewer(user_email, user_role, user_name, found_rep))
        is_own_claim = (user_email and c.claimant_email.strip().lower() == user_email)

        can_view_private = is_admin or is_finder or is_own_claim
        c_dict = c.to_dict(include_verification=can_view_private)
        c_dict['found_item'] = {
            'id': found_rep.id,
            'item_name': found_rep.item_name,
            'category': found_rep.category,
            'location': found_rep.location,
            'status': found_rep.status,
            'finder_name': found_rep.finder_name
        } if found_rep else None

        serialized.append(c_dict)

    return jsonify({
        'success': True,
        'count': len(serialized),
        'data': serialized
    }), 200

@claims_bp.route('/<int:claim_id>', methods=['GET'])
def get_claim(claim_id):
    """Retrieve details of a single claim."""
    db: Session = get_db(request)
    claim = db.query(ItemClaim).filter(ItemClaim.id == claim_id).first()
    if not claim:
        return jsonify({'success': False, 'error': f'Claim #{claim_id} not found.'}), 404

    found = db.query(FoundReport).filter(FoundReport.id == claim.found_id).first()
    user_email = request.args.get('user_email', '').strip().lower()
    user_role = request.args.get('role', '').strip().lower()
    user_name = request.args.get('user_name', '').strip()

    is_admin = (user_role in ['admin', 'administrator', 'staff'])
    is_finder = (found and is_authorized_reviewer(user_email, user_role, user_name, found))
    is_own_claim = (user_email and claim.claimant_email.strip().lower() == user_email)

    can_view_private = is_admin or is_finder or is_own_claim
    claim_dict = claim.to_dict(include_verification=can_view_private)
    claim_dict['found_item'] = found.to_dict(include_contact=is_admin or is_finder) if found else None

    return jsonify({
        'success': True,
        'data': claim_dict
    }), 200

@claims_bp.route('/<int:claim_id>/status', methods=['PATCH'])
def review_claim(claim_id):
    """
    Review a claim: update status (Pending, Under Review, Approved, Rejected).
    Enforces authorization: Only the original finder or an administrator can review/approve.
    When a claim is Approved, the found report is marked as Recovered.
    """
    data = request.get_json() or {}
    db: Session = get_db(request)

    claim = db.query(ItemClaim).filter(ItemClaim.id == claim_id).first()
    if not claim:
        return jsonify({'success': False, 'error': f'Claim #{claim_id} not found.'}), 404

    found = db.query(FoundReport).filter(FoundReport.id == claim.found_id).first()
    if not found:
        return jsonify({'success': False, 'error': 'Associated found item record not found.'}), 404

    new_status = data.get('status', '').strip()
    valid_statuses = ['Pending', 'Under Review', 'Approved', 'Rejected']
    if new_status not in valid_statuses:
        return jsonify({
            'success': False,
            'error': f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}"
        }), 400

    user_email = data.get('reviewer_email', request.headers.get('X-User-Email', ''))
    user_role = data.get('role', request.headers.get('X-User-Role', ''))
    user_name = data.get('reviewer_name', request.headers.get('X-User-Name', ''))

    # Authorization Check
    if not is_authorized_reviewer(user_email, user_role, user_name, found):
        return jsonify({
            'success': False,
            'error': 'Unauthorized: Only the original finder or an authorized administrator can review or approve claims.'
        }), 403

    reviewer_notes = data.get('reviewer_notes', '').strip()

    claim.status = new_status
    if reviewer_notes:
        claim.reviewer_notes = reviewer_notes
    claim.reviewed_by = user_name or user_email or ('Administrator' if user_role == 'admin' else 'Finder')
    claim.updated_at = datetime.now(timezone.utc)

    # When a claim is Approved, mark the found item as Recovered and reject other pending claims
    if new_status == 'Approved':
        found.status = 'Recovered'
        found.updated_at = datetime.now(timezone.utc)

        # Update other pending/under-review claims for this item
        other_claims = db.query(ItemClaim).filter(
            ItemClaim.found_id == claim.found_id,
            ItemClaim.id != claim.id,
            ItemClaim.status.in_(['Pending', 'Under Review'])
        ).all()
        for oc in other_claims:
            oc.status = 'Rejected'
            oc.reviewer_notes = "Another verified claim was approved for this item."
            oc.updated_at = datetime.now(timezone.utc)

    db.commit()

    return jsonify({
        'success': True,
        'message': f"Claim #{claim.id} status updated to '{new_status}'.",
        'data': claim.to_dict(include_verification=True)
    }), 200

@claims_bp.route('/found/<int:found_id>/summary', methods=['GET'])
def get_found_claims_summary(found_id):
    """Get count and status breakdown of claims for a specific found item."""
    db: Session = get_db(request)
    claims = db.query(ItemClaim).filter(ItemClaim.found_id == found_id).all()
    
    approved_claim = next((c for c in claims if c.status == 'Approved'), None)
    
    return jsonify({
        'success': True,
        'found_id': found_id,
        'total_claims': len(claims),
        'pending_claims': sum(1 for c in claims if c.status == 'Pending'),
        'under_review_claims': sum(1 for c in claims if c.status == 'Under Review'),
        'approved_claims': sum(1 for c in claims if c.status == 'Approved'),
        'rejected_claims': sum(1 for c in claims if c.status == 'Rejected'),
        'has_approved_claim': approved_claim is not None
    }), 200
