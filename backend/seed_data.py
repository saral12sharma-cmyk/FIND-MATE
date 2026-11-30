import sys
import os
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

if __package__ is None or __package__ == '':
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from backend.models import LostReport, FoundReport, MatchRecord, Base
    from backend.config import Config
else:
    from .models import LostReport, FoundReport, MatchRecord, Base
    from .config import Config

# Tag used for all synthetic demo records
DEMO_SOURCE_TAG = "Synthetic_Demo"
# Legacy demo tags that may exist in older database versions
DEMO_SOURCES = [DEMO_SOURCE_TAG, "Campus_Demo", "AAI_Reference_Sample"]

def get_demo_lost_items():
    """
    Returns a realistic synthetic demo dataset for lost items.
    Categories explicitly include phones, wallets, bags, water bottles, keys, headphones, watches.
    All records are clearly labeled as synthetic demo data.
    """
    now = datetime.now(timezone.utc)
    return [
        # --- PHONES (Electronics) ---
        {
            'item_name': "Apple iPhone 14 Pro",
            'category': "Electronics",
            'description': "Space Black iPhone 14 Pro 128GB with transparent silicone bumper case and hairline screen protector crack.",
            'color': "Space Black",
            'brand': "Apple",
            'location': "Airport Terminal 3 Gate 15",
            'date_lost': (now - timedelta(days=3)).strftime('%Y-%m-%d'),
            'contact_name': "Aarav Sharma (Demo User)",
            'contact_email': "demo.aarav@example.com",
            'contact_phone': "+91 98765 43210",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Samsung Galaxy S23 Ultra",
            'category': "Electronics",
            'description': "Phantom Black Samsung Galaxy S23 with dark olive green Spigen rugged armor case and stylus pen included.",
            'color': "Phantom Black",
            'brand': "Samsung",
            'location': "Airport Food Court Central Seating",
            'date_lost': (now - timedelta(days=5)).strftime('%Y-%m-%d'),
            'contact_name': "Rohan Verma (Demo User)",
            'contact_email': "demo.rohan@example.com",
            'contact_phone': "+91 97234 56789",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WALLETS (Wallets & Purses) ---
        {
            'item_name': "Woodland Brown Leather Wallet",
            'category': "Wallets & Purses",
            'description': "Dark brown tri-fold leather wallet with embossed Woodland tree logo. Contains student ID card, metro card, and receipts.",
            'color': "Brown",
            'brand': "Woodland",
            'location': "Central Library 2nd Floor Study Room",
            'date_lost': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'contact_name': "Neha Gupta (Demo User)",
            'contact_email': "demo.neha@example.com",
            'contact_phone': "+91 99887 76655",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Hidesign Black Leather Slim Cardholder",
            'category': "Wallets & Purses",
            'description': "Black grained leather ultra-slim cardholder wallet with 4 credit card slots and central cash sleeve.",
            'color': "Black",
            'brand': "Hidesign",
            'location': "Student Center Cafeteria Coffee Counter",
            'date_lost': (now - timedelta(days=1)).strftime('%Y-%m-%d'),
            'contact_name': "Pooja Mehta (Demo User)",
            'contact_email': "demo.pooja@example.com",
            'contact_phone': "+91 98111 55443",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- BAGS (Bags & Luggage) ---
        {
            'item_name': "Wildcraft Red Trekking Backpack",
            'category': "Bags & Luggage",
            'description': "Red and black 45L Wildcraft rucksack backpack containing physics notebook, water bottle, and Dell 65W laptop charger.",
            'color': "Red",
            'brand': "Wildcraft",
            'location': "North Campus Bus Terminal Bay 4",
            'date_lost': (now - timedelta(days=6)).strftime('%Y-%m-%d'),
            'contact_name': "Priya Patel (Demo User)",
            'contact_email': "demo.priya@example.com",
            'contact_phone': "+91 98111 22334",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Skybags Blue Cabin Trolley Bag",
            'category': "Bags & Luggage",
            'description': "Cobalt blue hard-shell polycarbonate 4-wheel cabin trolley suitcase with combination lock set to 000.",
            'color': "Blue",
            'brand': "Skybags",
            'location': "Airport Terminal 1 Baggage Claim Belt 2",
            'date_lost': (now - timedelta(days=4)).strftime('%Y-%m-%d'),
            'contact_name': "Karan Kapoor (Demo User)",
            'contact_email': "demo.karan@example.com",
            'contact_phone': "+91 98450 12345",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WATER BOTTLES (Bottles & Containers) ---
        {
            'item_name': "Milton Thermosteel Silver Flask 750ml",
            'category': "Bottles & Containers",
            'description': "Silver stainless steel double-walled insulated vacuum flask water bottle with metallic screw lid and small dent at the base.",
            'color': "Silver",
            'brand': "Milton",
            'location': "Sports Complex Gymnasium Workout Area",
            'date_lost': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'contact_name': "Vikrant Rawat (Demo User)",
            'contact_email': "demo.vikrant@example.com",
            'contact_phone': "+91 98901 23456",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Cello Grip Blue 1L Water Bottle",
            'category': "Bottles & Containers",
            'description': "Translucent royal blue BPA-free plastic sports water bottle with black leakproof flip-top sipper lid and measurement lines.",
            'color': "Blue",
            'brand': "Cello",
            'location': "Lecture Hall Complex Room 101",
            'date_lost': (now - timedelta(days=3)).strftime('%Y-%m-%d'),
            'contact_name': "Divya Joshi (Demo User)",
            'contact_email': "demo.divya@example.com",
            'contact_phone': "+91 97112 34567",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- KEYS (Keys & Locks) ---
        {
            'item_name': "Honda Activa Bike Keys",
            'category': "Keys & Locks",
            'description': "Single Honda scooter ignition key attached to a red woven nylon strap keychain with brass key ring.",
            'color': "Silver",
            'brand': "Honda",
            'location': "Student Cafeteria Parking Lot Area B",
            'date_lost': (now - timedelta(days=1)).strftime('%Y-%m-%d'),
            'contact_name': "Ananya Nair (Demo User)",
            'contact_email': "demo.ananya@example.com",
            'contact_phone': "+91 94455 66778",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Yale Brass Door Key Set",
            'category': "Keys & Locks",
            'description': "Set of 3 Yale brass house keys on a stainless steel ring with a miniature metallic Eiffel Tower souvenir keychain.",
            'color': "Gold",
            'brand': "Yale",
            'location': "Central Library Ground Floor Reading Room",
            'date_lost': (now - timedelta(days=4)).strftime('%Y-%m-%d'),
            'contact_name': "Manish Tiwari (Demo User)",
            'contact_email': "demo.manish@example.com",
            'contact_phone': "+91 98234 56789",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- HEADPHONES (Electronics) ---
        {
            'item_name': "Sony WH-1000XM4 Wireless Headphones",
            'category': "Electronics",
            'description': "Matte black over-ear noise-cancelling headphones in original grey zippered hardshell carrying case with aux cable.",
            'color': "Black",
            'brand': "Sony",
            'location': "Auditorium Main Hall Row 5",
            'date_lost': (now - timedelta(days=5)).strftime('%Y-%m-%d'),
            'contact_name': "Kabir Sen (Demo User)",
            'contact_email': "demo.kabir@example.com",
            'contact_phone': "+91 98300 11223",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Apple AirPods Pro 2 with MagSafe Case",
            'category': "Electronics",
            'description': "White Apple AirPods Pro 2 in white MagSafe wireless charging case with subtle initials 'AS' engraved on lid.",
            'color': "White",
            'brand': "Apple",
            'location': "Airport Terminal 3 Gate 15 Waiting Lounge",
            'date_lost': (now - timedelta(days=3)).strftime('%Y-%m-%d'),
            'contact_name': "Aditi Singhania (Demo User)",
            'contact_email': "demo.aditi@example.com",
            'contact_phone': "+91 99123 45678",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WATCHES (Jewelry & Watches) ---
        {
            'item_name': "Titan Silver Chronograph Watch",
            'category': "Jewelry & Watches",
            'description': "Silver stainless steel metallic analog watch with deep navy blue chronograph dial, date window, and fold-over clasp.",
            'color': "Silver",
            'brand': "Titan",
            'location': "Sports Complex Gymnasium Locker Room",
            'date_lost': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'contact_name': "Rohan Verma (Demo User)",
            'contact_email': "demo.rohan@example.com",
            'contact_phone': "+91 97234 56789",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        }
    ]

def get_demo_found_items():
    """
    Returns a realistic synthetic demo dataset for found items.
    Contains both direct high-similarity matching counterparts (to demonstrate AI matching)
    and partial/unmatched exploration items.
    All records are clearly labeled as synthetic demo data.
    """
    now = datetime.now(timezone.utc)
    return [
        # --- PHONES (Electronics) ---
        {
            'item_name': "Apple iPhone 14 Smartphone",
            'category': "Electronics",
            'description': "Found black iPhone 14 Pro device in clear transparent rubber case on waiting chairs near Gate 15.",
            'color': "Space Black",
            'brand': "Apple",
            'location': "Airport Terminal 3 Gate 15 Waiting Lounge",
            'date_found': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'finder_name': "Vikram Singh (Terminal Security Demo Staff)",
            'contact_email': "demo.lostfound.t3@airport.org",
            'contact_phone': "+91 11 2567 8900",
            'handover_info': "Held securely at Terminal 3 Lost & Found Custody Desk Counter 2",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Samsung Phone in Green Protective Case",
            'category': "Electronics",
            'description': "Samsung smartphone with olive green rugged protective case found resting under dining table 14.",
            'color': "Black",
            'brand': "Samsung",
            'location': "Airport Food Court Dining Hall",
            'date_found': (now - timedelta(days=4)).strftime('%Y-%m-%d'),
            'finder_name': "Housekeeping Staff (Demo)",
            'contact_email': "demo.foodcourt@airport.org",
            'contact_phone': "+91 11 2567 8910",
            'handover_info': "Food Court Supervisor Office Locker",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WALLETS (Wallets & Purses) ---
        {
            'item_name': "Brown Leather Wallet",
            'category': "Wallets & Purses",
            'description': "Woodland brand dark brown leather wallet with student cards, metro card, and cash found under library study carrel.",
            'color': "Brown",
            'brand': "Woodland",
            'location': "Central Library 2nd Floor",
            'date_found': (now - timedelta(days=1)).strftime('%Y-%m-%d'),
            'finder_name': "Sunita Librarian (Demo Staff)",
            'contact_email': "demo.library@campus.edu",
            'contact_phone': "+91 11 2659 1000",
            'handover_info': "Held securely at Central Library Circulation Desk",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Black Slim Leather Cardholder",
            'category': "Wallets & Purses",
            'description': "Black leather slim card sleeve wallet with 4 slots found on cafeteria bar stool.",
            'color': "Black",
            'brand': "Hidesign",
            'location': "Cafeteria Dining Hall Counter",
            'date_found': now.strftime('%Y-%m-%d'),
            'finder_name': "Cafeteria Duty Manager (Demo)",
            'contact_email': "demo.cafeteria@campus.edu",
            'contact_phone': "+91 11 2659 3000",
            'handover_info': "Student Center Lost Property Locker Room 104",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- BAGS (Bags & Luggage) ---
        {
            'item_name': "Red Wildcraft Backpack",
            'category': "Bags & Luggage",
            'description': "Red and black trekking rucksack bag with college study materials, notebooks, and Dell power adapter.",
            'color': "Red",
            'brand': "Wildcraft",
            'location': "North Campus Bus Stand bench",
            'date_found': (now - timedelta(days=5)).strftime('%Y-%m-%d'),
            'finder_name': "Suresh Kumar (Bus Conductor Demo)",
            'contact_email': "demo.transit@citybus.in",
            'contact_phone': "+91 98765 00011",
            'handover_info': "Stored in Transit Lost Property Office Room 12",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Blue Rolling Cabin Bag",
            'category': "Bags & Luggage",
            'description': "Blue hard-sided 4-wheel cabin trolley suitcase left unclaimed near baggage conveyor belt 2.",
            'color': "Blue",
            'brand': "Skybags",
            'location': "Airport Terminal 1 Baggage Reclaim",
            'date_found': (now - timedelta(days=3)).strftime('%Y-%m-%d'),
            'finder_name': "Aviation Baggage Staff (Demo)",
            'contact_email': "demo.baggage.t1@airport.org",
            'contact_phone': "+91 11 2567 1122",
            'handover_info': "Terminal 1 Lost Property Registry Room B",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WATER BOTTLES (Bottles & Containers) ---
        {
            'item_name': "Milton Stainless Steel Flask Water Bottle",
            'category': "Bottles & Containers",
            'description': "Silver 750ml insulated stainless steel thermosteel flask water bottle with metallic lid found near gym bench press.",
            'color': "Silver",
            'brand': "Milton",
            'location': "Sports Complex Gymnasium Workout Hall",
            'date_found': (now - timedelta(days=1)).strftime('%Y-%m-%d'),
            'finder_name': "Gym Trainer Staff (Demo)",
            'contact_email': "demo.sports@campus.edu",
            'contact_phone': "+91 98222 33445",
            'handover_info': "Physical Education Department Lost & Found Box",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Blue Cello 1000ml Sports Water Bottle",
            'category': "Bottles & Containers",
            'description': "Blue translucent 1-liter plastic bottle with black flip-top drinking cap found on front desk in classroom.",
            'color': "Blue",
            'brand': "Cello",
            'location': "Lecture Hall Complex Room 101",
            'date_found': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'finder_name': "Building Janitor Staff (Demo)",
            'contact_email': "demo.facilities@campus.edu",
            'contact_phone': "+91 11 2659 4000",
            'handover_info': "Lecture Complex Caretaker Office",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- KEYS (Keys & Locks) ---
        {
            'item_name': "Two Wheeler Scooter Key",
            'category': "Keys & Locks",
            'description': "Honda vehicle ignition key on red strap keychain found on parking asphalt ground.",
            'color': "Silver",
            'brand': "Honda",
            'location': "Cafeteria Outdoor Parking Ground",
            'date_found': now.strftime('%Y-%m-%d'),
            'finder_name': "Ramesh Guard (Security Demo)",
            'contact_email': "demo.security@campus.edu",
            'contact_phone': "+91 98999 88776",
            'handover_info': "Available at Gate 1 Main Security Control Post",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Set of Brass House Keys",
            'category': "Keys & Locks",
            'description': "Three brass Yale door keys on a metallic ring with small metal Eiffel Tower charm found on reading desk.",
            'color': "Gold",
            'brand': "Yale",
            'location': "Central Library Reading Room",
            'date_found': (now - timedelta(days=3)).strftime('%Y-%m-%d'),
            'finder_name': "Library Desk Attendant (Demo)",
            'contact_email': "demo.library@campus.edu",
            'contact_phone': "+91 11 2659 1000",
            'handover_info': "Circulation Desk Security Drawer",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- HEADPHONES (Electronics) ---
        {
            'item_name': "Sony WH-1000XM4 Noise Cancelling Headphones",
            'category': "Electronics",
            'description': "Grey hard zipper case containing black Sony wireless over-ear headphones found on auditorium seat.",
            'color': "Black",
            'brand': "Sony",
            'location': "Campus Main Auditorium Hall",
            'date_found': (now - timedelta(days=4)).strftime('%Y-%m-%d'),
            'finder_name': "Deepak Sound Engineer (Demo)",
            'contact_email': "demo.avcrew@campus.edu",
            'contact_phone': "+91 94123 45678",
            'handover_info': "Kept in Audio Visual Control Booth Room 201",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Apple AirPods Wireless Earbuds Case",
            'category': "Electronics",
            'description': "White MagSafe wireless charging case with AirPods Pro earphones found on gate seating row.",
            'color': "White",
            'brand': "Apple",
            'location': "Airport Terminal 3 Gate 15 Lounge",
            'date_found': (now - timedelta(days=2)).strftime('%Y-%m-%d'),
            'finder_name': "Gate 15 Airline Ground Attendant (Demo)",
            'contact_email': "demo.groundops@airport.org",
            'contact_phone': "+91 11 2567 4321",
            'handover_info': "Terminal 3 Gate 15 Customer Service Desk",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },

        # --- WATCHES & ACCESSORIES ---
        {
            'item_name': "Titan Mens Analog Wristwatch",
            'category': "Jewelry & Watches",
            'description': "Silver stainless steel chronograph watch with navy blue dial found resting on gym locker bench.",
            'color': "Silver",
            'brand': "Titan",
            'location': "Gymnasium Changing Locker Area",
            'date_found': (now - timedelta(days=1)).strftime('%Y-%m-%d'),
            'finder_name': "Manish Coach (Demo)",
            'contact_email': "demo.sports@campus.edu",
            'contact_phone': "+91 98222 33445",
            'handover_info': "Handed to Physical Education Department office desk",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Ray-Ban Aviator Sunglasses",
            'category': "Accessories & Eyewear",
            'description': "Golden metallic frame aviator sunglasses in dark brown leather pouch found on food court table.",
            'color': "Gold",
            'brand': "Ray-Ban",
            'location': "Airport Terminal 1 Food Court",
            'date_found': (now - timedelta(days=7)).strftime('%Y-%m-%d'),
            'finder_name': "Terminal Housekeeping (Demo)",
            'contact_email': "demo.terminalcare@airport.in",
            'contact_phone': "+91 11 2567 1111",
            'handover_info': "Terminal 1 Lost Property Registry Counter 3",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        },
        {
            'item_name': "Casio Scientific Calculator FX-991EX",
            'category': "Books & Stationery",
            'description': "Black and white scientific engineering calculator left behind after exam session in classroom.",
            'color': "Black",
            'brand': "Casio",
            'location': "Lecture Hall Complex Room 302",
            'date_found': (now - timedelta(days=6)).strftime('%Y-%m-%d'),
            'finder_name': "Invigilator Staff (Demo)",
            'contact_email': "demo.exams@campus.edu",
            'contact_phone': "+91 11 2659 2200",
            'handover_info': "Academic Section Notice Board Office Room 10",
            'status': "Open",
            'source': DEMO_SOURCE_TAG
        }
    ]

def remove_demo_records(db: Session):
    """
    Safely removes only synthetic demo records from the database,
    preserving all user-reported and CSV-imported records intact.
    """
    lost_deleted = db.query(LostReport).filter(LostReport.source.in_(DEMO_SOURCES)).delete(synchronize_session=False)
    found_deleted = db.query(FoundReport).filter(FoundReport.source.in_(DEMO_SOURCES)).delete(synchronize_session=False)
    db.commit()
    return {
        'status': 'success',
        'lost_deleted': lost_deleted,
        'found_deleted': found_deleted,
        'message': f"Removed {lost_deleted} lost and {found_deleted} found synthetic demo records."
    }

def get_database_status(db: Session):
    """
    Returns counts of records categorized by source:
    - Synthetic Demo records
    - CSV-Imported records
    - User-Reported records
    """
    all_lost = db.query(LostReport).all()
    all_found = db.query(FoundReport).all()

    def categorize_source(source_val):
        if not source_val:
            return 'user'
        if source_val in DEMO_SOURCES:
            return 'demo'
        if source_val.startswith('CSV_Import'):
            return 'imported'
        return 'user'

    lost_demo = sum(1 for r in all_lost if categorize_source(r.source) == 'demo')
    lost_imported = sum(1 for r in all_lost if categorize_source(r.source) == 'imported')
    lost_user = sum(1 for r in all_lost if categorize_source(r.source) == 'user')

    found_demo = sum(1 for r in all_found if categorize_source(r.source) == 'demo')
    found_imported = sum(1 for r in all_found if categorize_source(r.source) == 'imported')
    found_user = sum(1 for r in all_found if categorize_source(r.source) == 'user')

    return {
        'total_lost': len(all_lost),
        'total_found': len(all_found),
        'total_records': len(all_lost) + len(all_found),
        'demo_count': lost_demo + found_demo,
        'imported_count': lost_imported + found_imported,
        'user_count': lost_user + found_user,
        'breakdown': {
            'lost': {'demo': lost_demo, 'imported': lost_imported, 'user': lost_user},
            'found': {'demo': found_demo, 'imported': found_imported, 'user': found_user}
        }
    }

def seed_database(db: Session, force: bool = False):
    """
    Seeds database with realistic synthetic demo records for lost & found items.
    Safe and Idempotent:
    - If synthetic demo records already exist and force=False, skips insertion to prevent duplicates.
    - If user or CSV-imported records exist and force=False, preserves them without creating duplicates.
    - If force=True, clears existing demo records before re-inserting, without affecting user/imported records.
    """
    existing_demo_lost = db.query(LostReport).filter(LostReport.source.in_(DEMO_SOURCES)).count()
    existing_demo_found = db.query(FoundReport).filter(FoundReport.source.in_(DEMO_SOURCES)).count()

    if (existing_demo_lost > 0 or existing_demo_found > 0) and not force:
        return {
            'status': 'skipped',
            'message': f"Synthetic demo records already exist ({existing_demo_lost} lost, {existing_demo_found} found). Seeding skipped to avoid duplicates.",
            'demo_lost': existing_demo_lost,
            'demo_found': existing_demo_found
        }

    # If force=True, remove old demo records first
    if force and (existing_demo_lost > 0 or existing_demo_found > 0):
        remove_demo_records(db)

    lost_items_data = get_demo_lost_items()
    found_items_data = get_demo_found_items()

    for item in lost_items_data:
        db.add(LostReport(**item))

    for item in found_items_data:
        db.add(FoundReport(**item))

    db.commit()

    return {
        'status': 'success',
        'lost_seeded': len(lost_items_data),
        'found_seeded': len(found_items_data),
        'message': f"Successfully seeded {len(lost_items_data)} lost and {len(found_items_data)} found synthetic demo records."
    }

def main():
    import argparse
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    parser = argparse.ArgumentParser(
        description="FindMate Safe Database Seeder & Demo Management Tool"
    )
    parser.add_argument(
        '--seed', 
        action='store_true', 
        help="Seed realistic synthetic demo records into the database (safe, skips if present)."
    )
    parser.add_argument(
        '--force', 
        action='store_true', 
        help="Force re-seed demo records (replaces existing demo data without touching user/imported records)."
    )
    parser.add_argument(
        '--clear-demo', 
        action='store_true', 
        help="Remove only synthetic demo records (keeps user and imported dataset records intact)."
    )
    parser.add_argument(
        '--clear-all', 
        action='store_true', 
        help="CAUTION: Delete all records (demo, user, and imported)."
    )
    parser.add_argument(
        '--status', 
        action='store_true', 
        help="Display the current database record count broken down by source (demo vs imported vs user)."
    )

    args = parser.parse_args()

    # Connect to database using configuration
    engine = create_engine(
        Config.SQLALCHEMY_DATABASE_URI,
        connect_args={'check_same_thread': False} if 'sqlite' in Config.SQLALCHEMY_DATABASE_URI else {}
    )
    Base.metadata.create_all(engine)
    SessionClass = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionClass()

    try:
        if args.clear_all:
            l_cnt = session.query(LostReport).delete()
            f_cnt = session.query(FoundReport).delete()
            m_cnt = session.query(MatchRecord).delete()
            session.commit()
            print(f"[FindMate DB] Cleared entire database: {l_cnt} lost, {f_cnt} found, {m_cnt} match records deleted.")
            return

        if args.clear_demo:
            res = remove_demo_records(session)
            print(f"[FindMate DB] {res['message']}")
            status = get_database_status(session)
            print(f"[FindMate DB] Remaining in database: {status['total_lost']} lost, {status['total_found']} found ({status['imported_count']} imported, {status['user_count']} user).")
            return

        if args.status:
            status = get_database_status(session)
            print("\n================ FindMate Database Status ================")
            print(f" Total Lost Reports:     {status['total_lost']}")
            print(f" Total Found Reports:    {status['total_found']}")
            print(f" Total Records:          {status['total_records']}")
            print(" --------------------------------------------------------")
            print(f" Synthetic Demo Records: {status['demo_count']}")
            print(f" CSV-Imported Records:   {status['imported_count']}")
            print(f" User-Reported Records:  {status['user_count']}")
            print("=========================================================\n")
            return

        # Default action or --seed / --force
        res = seed_database(session, force=args.force)
        print(f"[FindMate DB] {res['message']}")
        status = get_database_status(session)
        print(f"[FindMate DB] Current Database: {status['total_lost']} lost, {status['total_found']} found (Demo: {status['demo_count']}, Imported: {status['imported_count']}, User: {status['user_count']}).")

    finally:
        session.close()

if __name__ == '__main__':
    main()
