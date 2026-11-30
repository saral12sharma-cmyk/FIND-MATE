import os
import io
from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
import pandas as pd
from datetime import datetime

from ..models import FoundReport, LostReport
from ..ml.preprocessor import TextPreprocessor
from ..config import Config, DATA_DIR, UPLOAD_FOLDER

dataset_bp = Blueprint('dataset', __name__)

def get_db(request):
    return request.environ['db_session']

# Target schema fields available in FindMate
TARGET_FIELDS = [
    {'key': 'item_name', 'label': 'Item Name', 'required': True, 'type': 'text'},
    {'key': 'category', 'label': 'Category', 'required': False, 'type': 'text'},
    {'key': 'description', 'label': 'Description', 'required': True, 'type': 'text'},
    {'key': 'color', 'label': 'Color', 'required': False, 'type': 'text'},
    {'key': 'brand', 'label': 'Brand', 'required': False, 'type': 'text'},
    {'key': 'location', 'label': 'Location / Airport / City', 'required': True, 'type': 'text'},
    {'key': 'date', 'label': 'Date (YYYY-MM-DD or standard)', 'required': False, 'type': 'date'},
    {'key': 'finder_or_contact', 'label': 'Finder / Contact Name', 'required': False, 'type': 'text'},
    {'key': 'handover_info', 'label': 'Handover / Custody Info', 'required': False, 'type': 'text'}
]

def auto_detect_mapping(columns):
    """Suggests intelligent mappings based on common column naming patterns."""
    mapping = {}
    lower_cols = {c.lower().replace('_', ' ').replace('-', ' ').strip(): c for c in columns}

    rules = {
        'item_name': ['item', 'item name', 'item description', 'name', 'article', 'lost item', 'found item'],
        'category': ['category', 'item category', 'type', 'classification'],
        'description': ['description', 'details', 'item details', 'item description', 'particulars', 'remarks'],
        'color': ['color', 'colour'],
        'brand': ['brand', 'make', 'company', 'manufacturer'],
        'location': ['airport city', 'city', 'location', 'airport', 'station', 'place', 'found at', 'lost at'],
        'date': ['date', 'date of item found', 'date found', 'date lost', 'found date', 'lost date', 'day'],
        'finder_or_contact': ['finder', 'finder name', 'reported by', 'owner', 'contact person'],
        'handover_info': ['handover info', 'custody', 'remarks', 'status remarks', 'deposit location']
    }

    for target_key, candidate_names in rules.items():
        for cand in candidate_names:
            if cand in lower_cols:
                mapping[target_key] = lower_cols[cand]
                break

    # If description is unmapped, fallback to item_name column or vice-versa
    if 'description' not in mapping and 'item_name' in mapping:
        mapping['description'] = mapping['item_name']
    elif 'item_name' not in mapping and 'description' in mapping:
        mapping['item_name'] = mapping['description']

    return mapping

@dataset_bp.route('/inspect-csv', methods=['POST'])
def inspect_csv():
    """
    Uploads a CSV file or specifies a server sample path,
    parses column headers and returns first 5 rows with auto-detected mapping.
    """
    if 'file' in request.files:
        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'success': False, 'error': 'Only CSV files are supported.'}), 400
        
        # Save temporarily
        temp_path = os.path.join(UPLOAD_FOLDER, f"temp_{int(datetime.utcnow().timestamp())}_{file.filename}")
        file.save(temp_path)
    else:
        # Check if pre-existing sample path requested
        data = request.get_json() or {}
        sample_name = data.get('sample_name')
        if sample_name == 'aai':
            temp_path = os.path.join(DATA_DIR, 'aai_airport_lost_found_sample.csv')
        else:
            return jsonify({'success': False, 'error': 'No CSV file or sample specified.'}), 400

    if not os.path.exists(temp_path):
        return jsonify({'success': False, 'error': 'CSV file not found on server.'}), 404

    try:
        df = pd.read_csv(temp_path, nrows=100)
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to parse CSV: {str(e)}"}), 400

    columns = list(df.columns)
    preview_data = df.head(5).fillna('').to_dict(orient='records')
    suggested = auto_detect_mapping(columns)

    return jsonify({
        'success': True,
        'file_ref': os.path.basename(temp_path),
        'total_preview_rows': len(preview_data),
        'columns': columns,
        'preview': preview_data,
        'suggested_mapping': suggested,
        'target_fields': TARGET_FIELDS
    }), 200

@dataset_bp.route('/import-csv', methods=['POST'])
def import_csv():
    """
    Imports records from the inspected CSV into database
    according to user-confirmed column mapping.
    """
    data = request.get_json() or {}
    file_ref = data.get('file_ref', '')
    mapping = data.get('mapping', {})
    report_type = data.get('report_type', 'found')  # 'found' or 'lost'

    # Locate file
    file_path = os.path.join(UPLOAD_FOLDER, file_ref)
    if not os.path.exists(file_path):
        # Check data dir
        file_path = os.path.join(DATA_DIR, file_ref)
        if not os.path.exists(file_path):
            return jsonify({'success': False, 'error': 'Referenced CSV file does not exist.'}), 404

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to read CSV: {str(e)}"}), 400

    db: Session = get_db(request)

    item_name_col = mapping.get('item_name')
    desc_col = mapping.get('description')
    loc_col = mapping.get('location')
    date_col = mapping.get('date')
    cat_col = mapping.get('category')
    color_col = mapping.get('color')
    brand_col = mapping.get('brand')
    contact_col = mapping.get('finder_or_contact')
    handover_col = mapping.get('handover_info')

    if not item_name_col or not loc_col:
        return jsonify({
            'success': False,
            'error': "Mandatory mappings for 'Item Name' and 'Location' are required."
        }), 400

    imported_count = 0
    cleaned_count = 0
    skipped_duplicates = 0
    skipped_invalid = 0

    seen_fingerprints = set()

    for _, row in df.iterrows():
        raw_name = str(row.get(item_name_col, '')).strip()
        if not raw_name or raw_name.lower() in ['nan', 'null', 'none']:
            skipped_invalid += 1
            continue

        raw_loc = str(row.get(loc_col, '')).strip()
        if not raw_loc or raw_loc.lower() in ['nan', 'null', 'none']:
            raw_loc = "Unknown Location"

        raw_desc = str(row.get(desc_col, '')).strip() if desc_col else raw_name
        if not raw_desc or raw_desc.lower() in ['nan', 'null', 'none']:
            raw_desc = raw_name

        raw_cat = str(row.get(cat_col, '')).strip() if cat_col else ""
        standard_cat = TextPreprocessor.standardize_category(raw_cat, fallback_text=raw_name)

        raw_color = str(row.get(color_col, '')).strip() if color_col else ""
        if raw_color.lower() in ['nan', 'null', 'none']:
            raw_color = ""

        raw_brand = str(row.get(brand_col, '')).strip() if brand_col else ""
        if raw_brand.lower() in ['nan', 'null', 'none']:
            raw_brand = ""

        # Parse date
        raw_date = str(row.get(date_col, '')).strip() if date_col else ""
        formatted_date = datetime.utcnow().strftime('%Y-%m-%d')
        if raw_date and raw_date.lower() not in ['nan', 'null', 'none']:
            try:
                # Try standard pandas parse
                parsed_dt = pd.to_datetime(raw_date, errors='coerce')
                if not pd.isna(parsed_dt):
                    formatted_date = parsed_dt.strftime('%Y-%m-%d')
            except Exception:
                pass

        # Deduplication fingerprint
        fingerprint = f"{raw_name.lower()}_{raw_loc.lower()}_{formatted_date}"
        if fingerprint in seen_fingerprints:
            skipped_duplicates += 1
            continue
        seen_fingerprints.add(fingerprint)

        source_label = f"CSV_Import ({os.path.basename(file_path)})"

        if report_type == 'found':
            finder_name = str(row.get(contact_col, 'Airport Authority / Staff')).strip()
            handover_info = str(row.get(handover_col, 'Logged at Transit Lost & Found Counter')).strip()

            record = FoundReport(
                item_name=raw_name[:120],
                category=standard_cat,
                description=raw_desc,
                color=raw_color[:50],
                brand=raw_brand[:80],
                location=raw_loc[:150],
                date_found=formatted_date,
                finder_name=finder_name[:100] if finder_name else "Airport Authority / Staff",
                handover_info=handover_info[:255],
                status='Open',
                source=source_label
            )
        else:
            contact_name = str(row.get(contact_col, 'Anonymous Claimant')).strip()
            record = LostReport(
                item_name=raw_name[:120],
                category=standard_cat,
                description=raw_desc,
                color=raw_color[:50],
                brand=raw_brand[:80],
                location=raw_loc[:150],
                date_lost=formatted_date,
                contact_name=contact_name[:100] if contact_name else "Anonymous Claimant",
                status='Open',
                source=source_label
            )

        db.add(record)
        imported_count += 1
        cleaned_count += 1

    db.commit()

    return jsonify({
        'success': True,
        'message': f"CSV import finished. {imported_count} records imported.",
        'stats': {
            'total_rows_read': len(df),
            'imported': imported_count,
            'cleaned': cleaned_count,
            'skipped_duplicates': skipped_duplicates,
            'skipped_invalid': skipped_invalid
        }
    }), 200

@dataset_bp.route('/load-sample', methods=['POST'])
def load_sample_data():
    """Seeds the database with representative synthetic demo records."""
    from ..seed_data import seed_database
    data = request.get_json(silent=True) or {}
    force = bool(data.get('force', False))
    db: Session = get_db(request)
    result = seed_database(db, force=force)
    return jsonify({
        'success': True,
        'message': result.get('message', "Synthetic demo records loaded successfully."),
        'data': result
    }), 200

@dataset_bp.route('/clear-demo', methods=['POST'])
def clear_demo_data():
    """Removes only synthetic demo records, preserving imported and user reports."""
    from ..seed_data import remove_demo_records
    db: Session = get_db(request)
    result = remove_demo_records(db)
    return jsonify({
        'success': True,
        'message': result.get('message', "Synthetic demo records removed successfully."),
        'data': result
    }), 200

@dataset_bp.route('/status', methods=['GET'])
def get_dataset_status():
    """Returns the current breakdown of records by source (demo, imported, user)."""
    from ..seed_data import get_database_status
    db: Session = get_db(request)
    status = get_database_status(db)
    return jsonify({
        'success': True,
        'data': status
    }), 200
