from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from config import config
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

db = SQLAlchemy()
jwt = JWTManager()
socketio = SocketIO()

def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    logger.info(f"Creating app with config: {config_name}")
    logger.info(f"Database URI: {app.config.get('SQLALCHEMY_DATABASE_URI')}")
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    
    # ===== CRITICAL: Handle OPTIONS before CORS =====
    @app.before_request
    def handle_preflight():
        from flask import request
        if request.method == 'OPTIONS':
            from flask import make_response
            response = make_response()
            response.headers.add('Access-Control-Allow-Origin', request.headers.get('Origin', '*'))
            response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
            response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS,PATCH')
            response.headers.add('Access-Control-Allow-Credentials', 'true')
            response.headers.add('Access-Control-Max-Age', '3600')
            return response, 200
    
    # ===== Configure CORS =====
    CORS(app,
        resources={r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "expose_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True,
            "max_age": 3600,
            "send_wildcard": False,
            "vary_header": True
        }},
        intercept_exceptions=False
    )
    
    logger.info("CORS configured successfully")
    
    # Initialize SocketIO with CORS
    socketio.init_app(app, 
        cors_allowed_origins=["http://localhost:3000", "http://localhost:5173"],
        async_mode='threading'
    )
    
    # ===== Register blueprints AFTER CORS =====
    try:
        from app.routes import (
            auth_bp, tournaments_bp, teams_bp, matches_bp, 
            leaderboard_bp, notifications_bp, announcements_bp, admin_bp
        )
        
        app.register_blueprint(auth_bp, url_prefix='/api/auth')
        app.register_blueprint(tournaments_bp, url_prefix='/api/tournaments')
        app.register_blueprint(teams_bp, url_prefix='/api/teams')
        app.register_blueprint(matches_bp, url_prefix='/api/matches')
        app.register_blueprint(leaderboard_bp, url_prefix='/api/leaderboard')
        app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
        app.register_blueprint(announcements_bp, url_prefix='/api/announcements')
        app.register_blueprint(admin_bp, url_prefix='/api/admin')
        
        logger.info("All blueprints registered successfully")
    except Exception as e:
        logger.error(f"Error registering blueprints: {str(e)}")
        raise
    
    try:
        from app import socketio_handlers
        logger.info("Socket handlers imported successfully")
    except Exception as e:
        logger.warning(f"Warning: Socket handlers import error: {str(e)}")
    
    @app.route('/')
    def home():
        return {'message': 'Welcome to Tournament Management API'}
    
    return app