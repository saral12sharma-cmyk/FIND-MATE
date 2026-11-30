from datetime import datetime, timezone
import json
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()

def get_utc_now():
    return datetime.now(timezone.utc)

class LostReport(Base):
    """Database model for user-reported lost items."""
    __tablename__ = 'lost_reports'

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_name = Column(String(120), nullable=False)
    category = Column(String(80), nullable=False, default="Other")
    description = Column(Text, nullable=False)
    color = Column(String(50), nullable=True, default="")
    brand = Column(String(80), nullable=True, default="")
    location = Column(String(150), nullable=False)
    date_lost = Column(String(20), nullable=False)  # ISO string: YYYY-MM-DD
    contact_name = Column(String(100), nullable=False)
    contact_email = Column(String(120), nullable=True, default="")
    contact_phone = Column(String(30), nullable=True, default="")
    image_path = Column(String(255), nullable=True, default="")
    status = Column(String(30), nullable=False, default="Open")  # Open, Matched, Recovered, Closed
    source = Column(String(50), nullable=False, default="User")  # User, CSV_Import
    created_at = Column(DateTime, default=get_utc_now)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

    def to_dict(self, include_contact=True):
        """Serialize LostReport to dictionary."""
        data = {
            'id': self.id,
            'type': 'lost',
            'item_name': self.item_name,
            'category': self.category,
            'description': self.description,
            'color': self.color or "",
            'brand': self.brand or "",
            'location': self.location,
            'date_lost': self.date_lost,
            'image_path': self.image_path or "",
            'status': self.status,
            'source': self.source,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
        if include_contact:
            data['contact_name'] = self.contact_name
            data['contact_email'] = self.contact_email
            data['contact_phone'] = self.contact_phone
        else:
            # Mask contact info for privacy in public search / matching cards
            data['contact_name'] = self.contact_name[:2] + '***' if self.contact_name else 'Anonymous'
            data['contact_email'] = '***@***.com' if self.contact_email else ''
            data['contact_phone'] = '***-***' if self.contact_phone else ''
        return data


class FoundReport(Base):
    """Database model for user-reported or authority-logged found items."""
    __tablename__ = 'found_reports'

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_name = Column(String(120), nullable=False)
    category = Column(String(80), nullable=False, default="Other")
    description = Column(Text, nullable=False)
    color = Column(String(50), nullable=True, default="")
    brand = Column(String(80), nullable=True, default="")
    location = Column(String(150), nullable=False)
    date_found = Column(String(20), nullable=False)  # ISO string: YYYY-MM-DD
    finder_name = Column(String(100), nullable=False)
    contact_email = Column(String(120), nullable=True, default="")
    contact_phone = Column(String(30), nullable=True, default="")
    handover_info = Column(String(255), nullable=True, default="")  # e.g., "Handed to Security Desk Room 102"
    image_path = Column(String(255), nullable=True, default="")
    status = Column(String(30), nullable=False, default="Open")  # Open, Matched, Resolved, Closed
    source = Column(String(50), nullable=False, default="User")  # User, CSV_Import, Synthetic_Demo
    created_at = Column(DateTime, default=get_utc_now)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

    def to_dict(self, include_contact=True):
        """Serialize FoundReport to dictionary."""
        data = {
            'id': self.id,
            'type': 'found',
            'item_name': self.item_name,
            'category': self.category,
            'description': self.description,
            'color': self.color or "",
            'brand': self.brand or "",
            'location': self.location,
            'date_found': self.date_found,
            'handover_info': self.handover_info or "",
            'image_path': self.image_path or "",
            'status': self.status,
            'source': self.source,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
        if include_contact:
            data['finder_name'] = self.finder_name
            data['contact_email'] = self.contact_email
            data['contact_phone'] = self.contact_phone
        else:
            data['finder_name'] = self.finder_name[:2] + '***' if self.finder_name else 'Anonymous'
            data['contact_email'] = '***@***.com' if self.contact_email else ''
            data['contact_phone'] = '***-***' if self.contact_phone else ''
        return data


class MatchRecord(Base):
    """Database model for persisting confirmed or saved match evaluations."""
    __tablename__ = 'match_records'

    id = Column(Integer, primary_key=True, autoincrement=True)
    lost_id = Column(Integer, nullable=False)
    found_id = Column(Integer, nullable=False)
    similarity_score = Column(Float, nullable=False)
    factors_json = Column(Text, nullable=True)  # Detailed breakdown JSON
    status = Column(String(30), nullable=False, default="Candidate")  # Candidate, Confirmed, Rejected, Resolved
    notes = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, default=get_utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'lost_id': self.lost_id,
            'found_id': self.found_id,
            'similarity_score': round(self.similarity_score, 4),
            'factors': json.loads(self.factors_json) if self.factors_json else {},
            'status': self.status,
            'notes': self.notes or "",
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class ItemClaim(Base):
    """Database model for user claim submissions on found items."""
    __tablename__ = 'item_claims'

    id = Column(Integer, primary_key=True, autoincrement=True)
    found_id = Column(Integer, nullable=False, index=True)
    claimant_name = Column(String(100), nullable=False)
    claimant_email = Column(String(120), nullable=False)
    claimant_phone = Column(String(30), nullable=True, default="")
    claim_description = Column(Text, nullable=True, default="")
    verification_details = Column(Text, nullable=False)  # Private proof details
    status = Column(String(30), nullable=False, default="Pending")  # Pending, Under Review, Approved, Rejected
    reviewer_notes = Column(Text, nullable=True, default="")
    reviewed_by = Column(String(100), nullable=True, default="")
    created_at = Column(DateTime, default=get_utc_now)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)

    def to_dict(self, include_verification=False):
        """Serialize ItemClaim. Private verification details omitted by default."""
        data = {
            'id': self.id,
            'found_id': self.found_id,
            'claimant_name': self.claimant_name,
            'claimant_email': self.claimant_email,
            'claimant_phone': self.claimant_phone or "",
            'claim_description': self.claim_description or "",
            'status': self.status,
            'reviewer_notes': self.reviewer_notes or "",
            'reviewed_by': self.reviewed_by or "",
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
        if include_verification:
            data['verification_details'] = self.verification_details
        return data


class Notification(Base):
    """Database model for automated match notifications."""
    __tablename__ = 'notifications'

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipient_email = Column(String(120), nullable=True, default="")
    recipient_name = Column(String(100), nullable=True, default="")
    lost_id = Column(Integer, nullable=False, index=True)
    found_id = Column(Integer, nullable=False, index=True)
    item_name = Column(String(120), nullable=False)
    matched_item_name = Column(String(120), nullable=False)
    similarity_score = Column(Float, nullable=False)
    match_reasons_json = Column(Text, nullable=True)  # List of explanation tags
    matched_item_details_json = Column(Text, nullable=True)  # Matched item summary dict
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=get_utc_now)

    def to_dict(self):
        """Serialize Notification."""
        return {
            'id': self.id,
            'recipient_email': self.recipient_email or "",
            'recipient_name': self.recipient_name or "",
            'lost_id': self.lost_id,
            'found_id': self.found_id,
            'item_name': self.item_name,
            'matched_item_name': self.matched_item_name,
            'similarity_score': round(self.similarity_score, 1),
            'match_reasons': json.loads(self.match_reasons_json) if self.match_reasons_json else [],
            'matched_item_details': json.loads(self.matched_item_details_json) if self.matched_item_details_json else {},
            'is_read': bool(self.is_read),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
