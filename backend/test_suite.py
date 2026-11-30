import unittest
import os
import json
from datetime import datetime, timedelta

from backend.config import Config
from backend.models import Base, LostReport, FoundReport, MatchRecord
from backend.ml.preprocessor import TextPreprocessor
from backend.ml.matcher import ItemMatcher
from backend.ml.classifier import MatchClassifier
from backend.app import create_app

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

class TestFindMateBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.client = cls.app.test_client()

    def test_01_health_check(self):
        """Verify health check endpoint returns 200 OK."""
        res = self.client.get('/api/health')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get('status'), 'healthy')

    def test_02_text_preprocessing(self):
        """Verify text normalization and category standardization."""
        raw = "  Apple iPhone 14 Pro Max (Space-Black)!!  "
        cleaned = TextPreprocessor.clean_text(raw)
        self.assertEqual(cleaned, "apple iphone 14 pro max space black")

        # Category mapping
        cat1 = TextPreprocessor.standardize_category("smartphone")
        self.assertEqual(cat1, "Electronics")

        cat2 = TextPreprocessor.standardize_category("knapsack")
        self.assertEqual(cat2, "Bags & Luggage")

        cat3 = TextPreprocessor.standardize_category("unknown_xyz", fallback_text="Found a Casio wristwatch")
        self.assertEqual(cat3, "Jewelry & Watches")

    def test_03_item_matching_engine(self):
        """Verify TF-IDF cosine similarity and hybrid scoring ranking."""
        matcher = ItemMatcher()

        query_lost = {
            'item_name': "Apple iPhone 14 Pro",
            'category': "Electronics",
            'description': "Black iPhone 14 Pro 128GB in transparent silicone case",
            'color': "Black",
            'brand': "Apple",
            'location': "Terminal 3 Gate 15",
            'date_lost': "2026-03-10"
        }

        candidates = [
            {
                'id': 1,
                'item_name': "iPhone 14 Pro smartphone",
                'category': "Electronics",
                'description': "Black Apple iPhone found on gate 15 seats with clear case",
                'color': "Black",
                'brand': "Apple",
                'location': "Terminal 3 Gate 15",
                'date_found': "2026-03-10"
            },
            {
                'id': 2,
                'item_name': "Blue Umbrella",
                'category': "Clothing & Apparel",
                'description': "Foldable blue umbrella with wooden curved handle",
                'color': "Blue",
                'brand': "",
                'location': "Cafeteria Gate 2",
                'date_found': "2026-03-15"
            }
        ]

        matches = matcher.match_query_against_candidates(query_lost, candidates)
        self.assertGreater(len(matches), 0)
        top_match = matches[0]

        # Top match should be the iPhone (candidate 1)
        self.assertEqual(top_match['found_item']['id'], 1)
        self.assertGreater(top_match['overall_score'], 70.0)
        self.assertIn("Identical category", top_match['tags'])
        self.assertIn("Location match", top_match['tags'])

    def test_04_create_lost_and_found_reports(self):
        """Verify API endpoints for submitting reports with input validation."""
        # 1. Missing required fields
        res_fail = self.client.post('/api/reports/lost', json={
            'item_name': "Test"
            # Missing description, location, date_lost, contact_name
        })
        self.assertEqual(res_fail.status_code, 400)

        # 2. Valid Lost Report
        res_lost = self.client.post('/api/reports/lost', json={
            'item_name': "MacBook Pro 16",
            'category': "Electronics",
            'description': "Silver MacBook Pro with sticker on top lid",
            'color': "Silver",
            'brand': "Apple",
            'location': "CS Lab 1",
            'date_lost': "2026-04-01",
            'contact_name': "Siddharth",
            'contact_email': "sid@example.com"
        })
        self.assertEqual(res_lost.status_code, 201)
        lost_data = res_lost.get_json()['data']
        self.assertIsNotNone(lost_data['id'])

        # 3. Valid Found Report
        res_found = self.client.post('/api/reports/found', json={
            'item_name': "Apple MacBook Laptop",
            'category': "Electronics",
            'description': "Silver Apple MacBook found in CS Lab 1",
            'color': "Silver",
            'brand': "Apple",
            'location': "CS Lab 1",
            'date_found': "2026-04-01",
            'finder_name': "Lab Assistant",
            'handover_info': "Security Office"
        })
        self.assertEqual(res_found.status_code, 201)
        found_data = res_found.get_json()['data']
        self.assertIsNotNone(found_data['id'])

        # 4. Query matching via API
        res_match = self.client.post('/api/match/query', json={
            'lost_id': lost_data['id']
        })
        self.assertEqual(res_match.status_code, 200)
        match_data = res_match.get_json()
        self.assertTrue(match_data['success'])
        self.assertGreater(match_data['count'], 0)

    def test_05_status_update_and_delete(self):
        """Verify report status lifecycle transitions and deletion."""
        # Create a report
        res = self.client.post('/api/reports/lost', json={
            'item_name': "Temporary Item",
            'description': "To be deleted",
            'location': "Library",
            'date_lost': "2026-04-02",
            'contact_name': "Test User"
        })
        item_id = res.get_json()['data']['id']

        # Update status
        patch_res = self.client.patch(f'/api/reports/lost/{item_id}/status', json={
            'status': 'Recovered'
        })
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.get_json()['data']['status'], 'Recovered')

        # Delete report
        del_res = self.client.delete(f'/api/reports/lost/{item_id}')
        self.assertEqual(del_res.status_code, 200)

        # Confirm 404 on get
        get_res = self.client.get(f'/api/reports/lost/{item_id}')
        self.assertEqual(get_res.status_code, 404)

    def test_06_eda_insights_endpoint(self):
        """Verify EDA stats endpoint computes aggregations."""
        res = self.client.get('/api/insights/eda')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('summary', data)
        self.assertIn('category_distribution', data)
        self.assertIn('location_hotspots', data)

    def test_07_classifier_pipeline(self):
        """Verify training and evaluation of Logistic Regression on synthetic benchmark pairs."""
        res = self.client.post('/api/insights/evaluate-classifier')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        metrics = data['metrics']
        self.assertIn('accuracy', metrics)
        self.assertIn('precision', metrics)
        self.assertIn('recall', metrics)
        self.assertIn('f1_score', metrics)
        self.assertIn('confusion_matrix', metrics)
        self.assertIn('data_provenance', metrics)
        self.assertGreater(metrics['accuracy'], 0.70)

    def test_08_synthetic_demo_seeding_and_idempotency(self):
        """Verify synthetic demo records are labeled correctly, cover required categories, and do not duplicate."""
        from backend.seed_data import seed_database, remove_demo_records, get_database_status
        from backend.models import LostReport, FoundReport
        from sqlalchemy.orm import Session
        from sqlalchemy import create_engine

        engine = create_engine(self.app.config['SQLALCHEMY_DATABASE_URI'])
        Base.metadata.create_all(engine)
        db = Session(engine)

        try:
            # 1. Force seed demo items
            seed_res = seed_database(db, force=True)
            self.assertEqual(seed_res['status'], 'success')
            self.assertGreater(seed_res['lost_seeded'], 10)
            self.assertGreater(seed_res['found_seeded'], 10)

            # 2. Check source labeling: ALL demo records must have source == 'Synthetic_Demo'
            demo_lost = db.query(LostReport).filter(LostReport.source == 'Synthetic_Demo').all()
            demo_found = db.query(FoundReport).filter(FoundReport.source == 'Synthetic_Demo').all()
            self.assertEqual(len(demo_lost), seed_res['lost_seeded'])
            self.assertEqual(len(demo_found), seed_res['found_seeded'])

            # Verify NO demo items are labeled as actual AAI records
            aai_records = db.query(FoundReport).filter(FoundReport.source == 'AAI_Reference_Sample').count()
            self.assertEqual(aai_records, 0)

            # 3. Verify required categories are present:
            # wallets, phones, bags, water bottles, keys, headphones
            lost_item_names = [item.item_name.lower() for item in demo_lost]
            lost_categories = [item.category for item in demo_lost]

            # Phones
            self.assertTrue(any('iphone' in name or 'galaxy' in name for name in lost_item_names))
            # Wallets
            self.assertTrue(any('wallet' in name or 'cardholder' in name for name in lost_item_names))
            # Bags
            self.assertTrue(any('backpack' in name or 'bag' in name for name in lost_item_names))
            # Water bottles
            self.assertTrue(any('bottle' in name or 'flask' in name for name in lost_item_names))
            self.assertIn("Bottles & Containers", lost_categories)
            # Keys
            self.assertTrue(any('key' in name for name in lost_item_names))
            # Headphones
            self.assertTrue(any('headphone' in name or 'airpod' in name for name in lost_item_names))

            # 4. Idempotency test: seeding again without force must NOT create duplicates
            count_before_lost = db.query(LostReport).count()
            count_before_found = db.query(FoundReport).count()

            res_repeat = seed_database(db, force=False)
            self.assertEqual(res_repeat['status'], 'skipped')

            count_after_lost = db.query(LostReport).count()
            count_after_found = db.query(FoundReport).count()
            self.assertEqual(count_before_lost, count_after_lost)
            self.assertEqual(count_before_found, count_after_found)

            # 5. Safe removal: remove_demo_records must only remove demo records, preserving user reports
            # Add a user report
            user_report = LostReport(
                item_name="Real User Missing Passport",
                category="IDs & Documents",
                description="Lost blue passport booklet",
                location="Terminal 2 Check-in",
                date_lost="2026-04-10",
                contact_name="Verified Citizen",
                source="User"
            )
            db.add(user_report)
            db.commit()

            # Remove demo records
            clear_res = remove_demo_records(db)
            self.assertEqual(clear_res['status'], 'success')
            self.assertEqual(clear_res['lost_deleted'], count_before_lost)

            # Verify user record is preserved
            remaining_user = db.query(LostReport).filter(LostReport.source == "User").all()
            self.assertEqual(len(remaining_user), 1)
            self.assertEqual(remaining_user[0].item_name, "Real User Missing Passport")

            # Clean up user report
            db.delete(remaining_user[0])
            db.commit()

            # Re-seed demo records for subsequent tests
            seed_database(db, force=True)
        finally:
            db.close()

    def test_09_water_bottle_and_category_matching(self):
        """Verify matching engine correctly compares and ranks water bottle reports."""
        res = self.client.post('/api/match/query', json={
            'lost_item': {
                'item_name': "Milton Thermosteel Silver Flask 750ml",
                'category': "Bottles & Containers",
                'description': "Silver stainless steel insulated flask with metallic lid lost in gym",
                'location': "Sports Complex Gymnasium",
                'date_lost': "2026-04-10"
            }
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreater(data['count'], 0)

        # Top match should be the Milton Stainless Steel Flask
        top = data['matches'][0]
        self.assertIn("milton", top['found_item']['item_name'].lower())
        self.assertGreater(top['overall_score'], 50.0)
        self.assertIn('scores_breakdown', top)
        self.assertIn('text_similarity', top['scores_breakdown'])

    def test_10_dataset_status_and_clear_demo(self):
        """Verify API endpoints for dataset status and safe demo data removal."""
        # Check status endpoint
        res = self.client.get('/api/dataset/status')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        status = data['data']
        self.assertIn('demo_count', status)
        self.assertIn('imported_count', status)
        self.assertIn('user_count', status)
        self.assertGreater(status['demo_count'], 0)

        # Test clear-demo endpoint
        res_clear = self.client.post('/api/dataset/clear-demo')
        self.assertEqual(res_clear.status_code, 200)
        clear_data = res_clear.get_json()
        self.assertTrue(clear_data['success'])

        # Verify status now shows 0 demo records
        res_after = self.client.get('/api/dataset/status')
        status_after = res_after.get_json()['data']
        self.assertEqual(status_after['demo_count'], 0)

        # Re-seed for application usage
        res_reseed = self.client.post('/api/dataset/load-sample', json={'force': True})
        self.assertEqual(res_reseed.status_code, 200)

    def test_11_item_claim_submission_and_privacy(self):
        """Verify claim creation, validation, and private verification answer masking."""
        # 1. Create a found report for claiming
        res_found = self.client.post('/api/reports/found', json={
            'item_name': "Black Leather Fossil Wallet",
            'category': "Wallets & Purses",
            'description': "Found black leather wallet on cafeteria chair",
            'location': "Student Union Cafeteria",
            'date_found': "2026-04-12",
            'finder_name': "Cafeteria Supervisor",
            'contact_email': "custodian@campus.edu",
            'handover_info': "Student Union Office"
        })
        self.assertEqual(res_found.status_code, 201)
        found_id = res_found.get_json()['data']['id']

        # 2. Missing private verification details should fail validation
        res_claim_invalid = self.client.post('/api/claims', json={
            'found_id': found_id,
            'claimant_name': "Pooja Verma",
            'claimant_email': "pooja@example.com"
            # Missing verification_details
        })
        self.assertEqual(res_claim_invalid.status_code, 400)

        # 3. Successful claim submission with private verification answers
        private_proof = "Drivers license ending in 4921, small metallic heart keychain inside coin pouch"
        res_claim = self.client.post('/api/claims', json={
            'found_id': found_id,
            'claimant_name': "Pooja Verma",
            'claimant_email': "pooja@example.com",
            'claimant_phone': "+91 9876543210",
            'claim_description': "Lost during lunch hour at student center",
            'verification_details': private_proof
        })
        self.assertEqual(res_claim.status_code, 201)
        claim_data = res_claim.get_json()['data']
        self.assertEqual(claim_data['status'], 'Pending')
        claim_id = claim_data['id']

        # 4. Public / unauthorized listing must NOT expose private verification answers
        res_list_public = self.client.get(f'/api/claims?found_id={found_id}&role=public')
        self.assertEqual(res_list_public.status_code, 200)
        claims_public = res_list_public.get_json()['data']
        target_public = next(c for c in claims_public if c['id'] == claim_id)
        self.assertNotIn('verification_details', target_public)

        # 5. Authorized reviewer (admin) CAN view private verification answers
        res_list_admin = self.client.get(f'/api/claims?found_id={found_id}&role=admin')
        self.assertEqual(res_list_admin.status_code, 200)
        claims_admin = res_list_admin.get_json()['data']
        target_admin = next(c for c in claims_admin if c['id'] == claim_id)
        self.assertIn('verification_details', target_admin)
        self.assertEqual(target_admin['verification_details'], private_proof)

        # 6. Authorized reviewer (finder matching email) CAN view private verification answers
        res_list_finder = self.client.get(f'/api/claims?found_id={found_id}&role=finder&user_email=custodian@campus.edu')
        self.assertEqual(res_list_finder.status_code, 200)
        claims_finder = res_list_finder.get_json()['data']
        target_finder = next(c for c in claims_finder if c['id'] == claim_id)
        self.assertIn('verification_details', target_finder)

    def test_12_claim_authorization_and_approval_workflow(self):
        """Verify claim status transitions and security checks on claim review and item recovery."""
        # 1. Create a found item and a claim
        res_found = self.client.post('/api/reports/found', json={
            'item_name': "Titan Workwear Chronograph Watch",
            'category': "Jewelry & Watches",
            'description': "Silver watch with blue dial found in library restroom",
            'location': "Central Library 2nd Floor",
            'date_found': "2026-04-14",
            'finder_name': "Library Guard",
            'contact_email': "guard@library.edu"
        })
        found_id = res_found.get_json()['data']['id']

        res_claim = self.client.post('/api/claims', json={
            'found_id': found_id,
            'claimant_name': "Rohit Mehra",
            'claimant_email': "rohit@example.com",
            'verification_details': "Engraved initials 'RM 2024' on the back case, leather strap with 3 holes worn"
        })
        claim_id = res_claim.get_json()['data']['id']

        # 2. Unauthorized attempt to approve claim must return 403 Forbidden
        res_unauth = self.client.patch(f'/api/claims/{claim_id}/status', json={
            'status': 'Approved',
            'role': 'public',
            'reviewer_email': 'stranger@example.com'
        })
        self.assertEqual(res_unauth.status_code, 403)
        self.assertFalse(res_unauth.get_json()['success'])

        # 3. Unauthorized attempt to directly set found item status to 'Recovered' must fail
        # Requirement: "Only allow an item to be marked as Recovered after a claim is approved."
        res_patch_recovered_fail = self.client.patch(f'/api/reports/found/{found_id}/status', json={
            'status': 'Recovered'
        })
        self.assertEqual(res_patch_recovered_fail.status_code, 400)
        self.assertIn("approved", res_patch_recovered_fail.get_json()['error'].lower())

        # 4. Authorized administrator marks claim 'Under Review'
        res_review = self.client.patch(f'/api/claims/{claim_id}/status', json={
            'status': 'Under Review',
            'role': 'admin',
            'reviewer_notes': "Checking back engraving with locker records"
        })
        self.assertEqual(res_review.status_code, 200)
        self.assertEqual(res_review.get_json()['data']['status'], 'Under Review')

        # 5. Authorized finder approves claim
        res_approve = self.client.patch(f'/api/claims/{claim_id}/status', json={
            'status': 'Approved',
            'role': 'finder',
            'reviewer_email': 'guard@library.edu',
            'reviewer_name': 'Library Guard',
            'reviewer_notes': "Engraving confirmed matching claimant ID"
        })
        self.assertEqual(res_approve.status_code, 200)
        self.assertEqual(res_approve.get_json()['data']['status'], 'Approved')

        # 6. Verify found item is now marked as Recovered
        res_found_check = self.client.get(f'/api/reports/found/{found_id}')
        self.assertEqual(res_found_check.status_code, 200)
        self.assertEqual(res_found_check.get_json()['data']['status'], 'Recovered')

    def test_13_automatic_match_notifications(self):
        """Verify report creation triggers actual ML match notifications and prevents duplicates."""
        # 1. Create a found item first
        res_found = self.client.post('/api/reports/found', json={
            'item_name': "Sony WH-1000XM5 Silver Wireless Headphones",
            'category': "Electronics",
            'description': "Silver Sony noise cancelling over-ear headphones in grey hard case",
            'color': "Silver",
            'brand': "Sony",
            'location': "Reading Room 3",
            'date_found': "2026-04-15",
            'finder_name': "Study Room Attendant",
            'contact_email': "attendant@library.edu"
        })
        self.assertEqual(res_found.status_code, 201)
        found_data = res_found.get_json()['data']
        found_id = found_data['id']

        # 2. Create a lost item that strongly matches the found item
        res_lost = self.client.post('/api/reports/lost', json={
            'item_name': "Sony WH-1000XM5 Headphones Silver",
            'category': "Electronics",
            'description': "Silver Sony noise cancelling over-ear headphones left in study hall case",
            'color': "Silver",
            'brand': "Sony",
            'location': "Reading Room 3",
            'date_lost': "2026-04-15",
            'contact_name': "Aditi Rao",
            'contact_email': "aditi@example.com"
        })
        self.assertEqual(res_lost.status_code, 201)
        lost_data = res_lost.get_json()['data']
        lost_id = lost_data['id']

        # 3. Check notifications endpoint for Aditi
        res_notif = self.client.get('/api/notifications?email=aditi@example.com')
        self.assertEqual(res_notif.status_code, 200)
        notif_data = res_notif.get_json()
        self.assertTrue(notif_data['success'])
        self.assertGreater(notif_data['count'], 0)

        # Inspect notification details
        target_notif = next((n for n in notif_data['data'] if n['lost_id'] == lost_id and n['found_id'] == found_id), None)
        self.assertIsNotNone(target_notif)
        self.assertEqual(target_notif['item_name'], "Sony WH-1000XM5 Headphones Silver")
        self.assertIn("Sony", target_notif['matched_item_name'])
        self.assertGreater(target_notif['similarity_score'], 60.0)
        self.assertIsInstance(target_notif['match_reasons'], list)
        self.assertGreater(len(target_notif['match_reasons']), 0)
        self.assertEqual(target_notif['matched_item_details']['location'], "Reading Room 3")
        self.assertFalse(target_notif['is_read'])

        # 4. Duplicate notification prevention: matching engine must never generate duplicate notifications for the same pair
        res_notifs_1 = self.client.get('/api/notifications?email=aditi@example.com')
        notif_count_1 = len([n for n in res_notifs_1.get_json()['data'] if n['lost_id'] == lost_id and n['found_id'] == found_id])
        self.assertEqual(notif_count_1, 1)

        # Create another distinct found report that matches Aditi's lost item
        res_found_2 = self.client.post('/api/reports/found', json={
            'item_name': "Sony WH-1000XM5 Silver Wireless Headphones",
            'category': "Electronics",
            'description': "Silver Sony noise cancelling over-ear headphones in grey hard case",
            'color': "Silver",
            'brand': "Sony",
            'location': "Reading Room 3",
            'date_found': "2026-04-15",
            'finder_name': "Staff Member 2",
            'force_submit': True
        })
        self.assertEqual(res_found_2.status_code, 201)
        found_id_2 = res_found_2.get_json()['data']['id']

        # Verify exactly one notification was created for (lost_id, found_id_2)
        res_notifs_2 = self.client.get('/api/notifications?email=aditi@example.com')
        matching_2 = [n for n in res_notifs_2.get_json()['data'] if n['lost_id'] == lost_id and n['found_id'] == found_id_2]
        self.assertEqual(len(matching_2), 1)

        # And original pair (lost_id, found_id) still has strictly 1 notification
        matching_1_again = [n for n in res_notifs_2.get_json()['data'] if n['lost_id'] == lost_id and n['found_id'] == found_id]
        self.assertEqual(len(matching_1_again), 1)

    def test_14_notifications_read_and_delete_operations(self):
        """Verify notification read marking, mark all read, and deletion."""
        # List notifications
        res = self.client.get('/api/notifications')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        if data['count'] > 0:
            first_notif = data['data'][0]
            notif_id = first_notif['id']

            # Mark single read
            res_read = self.client.patch(f'/api/notifications/{notif_id}/read')
            self.assertEqual(res_read.status_code, 200)
            self.assertTrue(res_read.get_json()['data']['is_read'])

            # Mark all read
            res_all = self.client.post('/api/notifications/mark-all-read')
            self.assertEqual(res_all.status_code, 200)

            # Confirm unread_count is 0
            res_check = self.client.get('/api/notifications?unread_only=true')
            self.assertEqual(res_check.get_json()['unread_count'], 0)

            # Delete notification
            res_del = self.client.delete(f'/api/notifications/{notif_id}')
            self.assertEqual(res_del.status_code, 200)

    def test_15_duplicate_report_detection_and_override(self):
        """Verify duplicate detection generates warnings on similar reports and allows override."""
        # 1. Create a baseline Lost report
        res_orig = self.client.post('/api/reports/lost', json={
            'item_name': "Apple iPad Pro 11-inch Space Gray",
            'category': "Electronics",
            'description': "Apple iPad Pro M2 in magnetic black folio case with Apple Pencil attached",
            'color': "Space Gray",
            'brand': "Apple",
            'location': "Computer Center 3rd Floor",
            'date_lost': "2026-04-18",
            'contact_name': "Deepak",
            'contact_email': "deepak@example.com"
        })
        self.assertEqual(res_orig.status_code, 201)

        # 2. Attempt to create a highly similar duplicate Lost report without force_submit
        res_dup = self.client.post('/api/reports/lost', json={
            'item_name': "Apple iPad Pro 11 Space Gray",
            'category': "Electronics",
            'description': "Lost Apple iPad Pro M2 with black magnetic folio case and pencil",
            'color': "Space Gray",
            'brand': "Apple",
            'location': "Computer Center 3rd Floor",
            'date_lost': "2026-04-18",
            'contact_name': "Deepak Sharma",
            'contact_email': "deepak@example.com"
        })
        self.assertEqual(res_dup.status_code, 409)
        dup_data = res_dup.get_json()
        self.assertTrue(dup_data.get('duplicate_warning'))
        self.assertEqual(dup_data.get('warning'), "A similar item has already been reported.")
        self.assertGreater(dup_data.get('similarity_score'), 70.0)
        self.assertIn('existing_report', dup_data)
        self.assertEqual(dup_data['existing_report']['item_name'], "Apple iPad Pro 11-inch Space Gray")

        # 3. User elects to continue submitting anyway using force_submit: true
        res_forced = self.client.post('/api/reports/lost', json={
            'item_name': "Apple iPad Pro 11 Space Gray",
            'category': "Electronics",
            'description': "Lost Apple iPad Pro M2 with black magnetic folio case and pencil",
            'color': "Space Gray",
            'brand': "Apple",
            'location': "Computer Center 3rd Floor",
            'date_lost': "2026-04-18",
            'contact_name': "Deepak Sharma",
            'contact_email': "deepak@example.com",
            'force_submit': True
        })
        self.assertEqual(res_forced.status_code, 201)
        self.assertTrue(res_forced.get_json()['success'])

        # 4. Verify check-duplicate API directly
        res_check_api = self.client.post('/api/reports/check-duplicate', json={
            'report_type': 'lost',
            'item': {
                'item_name': "Apple iPad Pro 11",
                'category': "Electronics",
                'description': "Lost iPad Pro M2 with pencil",
                'color': "Space Gray",
                'brand': "Apple",
                'location': "Computer Center 3rd Floor"
            }
        })
        self.assertEqual(res_check_api.status_code, 200)
        self.assertTrue(res_check_api.get_json()['is_duplicate'])

        # 5. Requirement: "Avoid comparing lost reports against found reports for duplicate detection."
        # Submitting the same iPad as a FOUND item must NOT be flagged as duplicate of lost reports
        res_found_check = self.client.post('/api/reports/check-duplicate', json={
            'report_type': 'found',
            'item': {
                'item_name': "Apple iPad Pro 11",
                'category': "Electronics",
                'description': "Lost iPad Pro M2 with pencil",
                'color': "Space Gray",
                'brand': "Apple",
                'location': "Computer Center 3rd Floor"
            }
        })
        self.assertEqual(res_found_check.status_code, 200)
        self.assertFalse(res_found_check.get_json()['is_duplicate'])

if __name__ == '__main__':
    unittest.main()

