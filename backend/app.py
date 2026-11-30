import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from werkzeug.utils import secure_filename
import uuid

import sys

if __package__ is None or __package__ == '':
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from backend.config import Config, UPLOAD_FOLDER, BASE_DIR
    from backend.models import Base
    from backend.routes.reports import reports_bp
    from backend.routes.matching import matching_bp
    from backend.routes.dataset import dataset_bp
    from backend.routes.insights import insights_bp
    from backend.routes.claims import claims_bp
    from backend.routes.notifications import notifications_bp
    from backend.seed_data import seed_database
else:
    from .config import Config, UPLOAD_FOLDER, BASE_DIR
    from .models import Base
    from .routes.reports import reports_bp
    from .routes.matching import matching_bp
    from .routes.dataset import dataset_bp
    from .routes.insights import insights_bp
    from .routes.claims import claims_bp
    from .routes.notifications import notifications_bp
    from .seed_data import seed_database

def create_app(config_class=Config):
    """Application factory for FindMate Flask Backend."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Enable Cross-Origin Resource Sharing for modern React frontend
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Setup SQLAlchemy Engine & Session
    engine = create_engine(
        app.config['SQLALCHEMY_DATABASE_URI'],
        connect_args={'check_same_thread': False} if 'sqlite' in app.config['SQLALCHEMY_DATABASE_URI'] else {}
    )
    # Create tables if not exist
    Base.metadata.create_all(engine)

    SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

    @app.before_request
    def setup_session():
        request.environ['db_session'] = SessionLocal()

    @app.teardown_appcontext
    def teardown_session(exception=None):
        SessionLocal.remove()

    # Automatically seed sample items if database is freshly initialized
    with app.app_context():
        db_init_session = SessionLocal()
        try:
            seed_database(db_init_session, force=False)
        except Exception as e:
            print(f"[FindMate] Seed initialization note: {e}")
        finally:
            db_init_session.close()

    # Register API Blueprints
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(matching_bp, url_prefix='/api/match')
    app.register_blueprint(dataset_bp, url_prefix='/api/dataset')
    app.register_blueprint(insights_bp, url_prefix='/api/insights')
    app.register_blueprint(claims_bp, url_prefix='/api/claims')
    app.register_blueprint(notifications_bp, url_prefix='/api/notifications')

    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'system': 'FindMate AI Lost & Found Matching Engine',
            'version': '1.0.0',
            'engine': 'TF-IDF + Cosine Similarity + Hybrid Multi-Factor Scoring'
        }), 200

    # Image upload endpoint
    @app.route('/api/upload', methods=['POST'])
    def upload_image():
        if 'image' not in request.files:
            return jsonify({'success': False, 'error': 'No image file provided.'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Empty filename.'}), 400

        ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
        if ext not in Config.ALLOWED_EXTENSIONS:
            return jsonify({
                'success': False, 
                'error': f"File type not permitted. Allowed: {', '.join(Config.ALLOWED_EXTENSIONS)}"
            }), 400

        unique_filename = f"{uuid.uuid4().hex[:12]}_{secure_filename(file.filename)}"
        target_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(target_path)

        return jsonify({
            'success': True,
            'filename': unique_filename,
            'image_url': f"/api/uploads/{unique_filename}"
        }), 201

    # Serve uploaded images
    @app.route('/api/uploads/<filename>', methods=['GET'])
    def get_uploaded_file(filename):
        return send_from_directory(UPLOAD_FOLDER, filename)

    # Optional static serving for built React frontend
    frontend_dist = os.path.abspath(os.path.join(BASE_DIR, '..', 'frontend', 'dist'))
    if os.path.exists(frontend_dist):
        @app.route('/', defaults={'path': ''})
        @app.route('/<path:path>')
        def serve_frontend(path):
            if path != "" and os.path.exists(os.path.join(frontend_dist, path)):
                return send_from_directory(frontend_dist, path)
            return send_from_directory(frontend_dist, 'index.html')

    # Error Handlers
    @app.errorhandler(404)
    def handle_404(e):
        return jsonify({'success': False, 'error': 'Resource or endpoint not found.'}), 404

    @app.errorhandler(413)
    def handle_413(e):
        return jsonify({'success': False, 'error': 'Uploaded file exceeds maximum permitted size (16MB).'}), 413

    @app.errorhandler(500)
    def handle_500(e):
        return jsonify({'success': False, 'error': 'An internal server error occurred.'}), 500

    return app

if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get('PORT', 5000))
    print(f"\n==================================================")
    print(f" FindMate Backend Running on http://127.0.0.1:{port}")
    print(f" REST API: /api/reports, /api/match, /api/dataset")
    print(f"==================================================\n")
    app.run(host='0.0.0.0', port=port, debug=True)
