import os
import logging
from datetime import timedelta
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager, get_jwt_identity, jwt_required
from flask_cors import CORS
from flask_mail import Mail
from flask_socketio import SocketIO, emit, join_room, leave_room
from dotenv import load_dotenv
import redis
from flask_caching import Cache

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-this')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://username:password@localhost/tournament_db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-change-this')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
app.config['JWT_ALGORITHM'] = 'HS256'

# Mail configuration
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', '587'))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER')

# CORS configuration
app.config['CORS_ORIGINS'] = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')

# Redis configuration for caching and sessions
app.config['REDIS_URL'] = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

# Cache configuration
app.config['CACHE_TYPE'] = 'RedisCache'
app.config['CACHE_REDIS_URL'] = app.config['REDIS_URL']
app.config['CACHE_DEFAULT_TIMEOUT'] = 300

# Initialize extensions
db = SQLAlchemy(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)
mail = Mail(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialize Redis client for real-time features
try:
    redis_client = redis.from_url(app.config['REDIS_URL'])
    redis_client.ping()
    app.config['REDIS_AVAILABLE'] = True
except:
    redis_client = None
    app.config['REDIS_AVAILABLE'] = False
    logging.warning("Redis not available, some features may be limited")

# Initialize cache
cache = Cache(app)

# Configure CORS
cors = CORS(app, 
    origins=app.config['CORS_ORIGINS'],
    supports_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
)

# Configure logging
if os.getenv('FLASK_ENV') == 'production':
    logging.basicConfig(level=logging.INFO)
else:
    logging.basicConfig(level=logging.DEBUG)

# JWT error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({
        'error': 'Token has expired',
        'message': 'Please log in again'
    }), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({
        'error': 'Invalid token',
        'message': 'Token signature verification failed'
    }), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({
        'error': 'Authorization required',
        'message': 'Request does not contain an access token'
    }), 401

@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    return jsonify({
        'error': 'Token has been revoked',
        'message': 'Please log in again'
    }), 401

# Socket.IO events for real-time updates
@socketio.on('connect')
def handle_connect():
    logging.info(f"Client connected: {request.sid}")
    emit('connected', {'message': 'Connected to tournament server'})

@socketio.on('disconnect')
def handle_disconnect():
    logging.info(f"Client disconnected: {request.sid}")

@socketio.on('join_tournament')
def handle_join_tournament(data):
    tournament_id = data.get('tournament_id')
    if tournament_id:
        room = f'tournament_{tournament_id}'
        join_room(room)
        emit('joined_tournament', {'tournament_id': tournament_id, 'room': room})

@socketio.on('leave_tournament')
def handle_leave_tournament(data):
    tournament_id = data.get('tournament_id')
    if tournament_id:
        room = f'tournament_{tournament_id}'
        leave_room(room)
        emit('left_tournament', {'tournament_id': tournament_id, 'room': room})

@socketio.on('join_match')
def handle_join_match(data):
    match_id = data.get('match_id')
    if match_id:
        room = f'match_{match_id}'
        join_room(room)
        emit('joined_match', {'match_id': match_id, 'room': room})

# Utility function to broadcast tournament updates
def broadcast_tournament_update(tournament_id, update_type, message, data=None):
    """Broadcast tournament updates to connected clients"""
    room = f'tournament_{tournament_id}'
    update_data = {
        'type': 'tournament_update',
        'tournament_id': tournament_id,
        'update_type': update_type,
        'message': message,
        'timestamp': datetime.utcnow().isoformat(),
        'data': data or {}
    }
    socketio.emit('tournament_update', update_data, room=room)

# Utility function to broadcast match updates
def broadcast_match_update(match_id, tournament_id, status, score=None):
    """Broadcast match updates to connected clients"""
    room = f'match_{match_id}'
    tournament_room = f'tournament_{tournament_id}'
    
    update_data = {
        'type': 'match_update',
        'match_id': match_id,
        'tournament_id': tournament_id,
        'status': status,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if score:
        update_data['score'] = score
    
    socketio.emit('match_update', update_data, room=room)
    socketio.emit('match_update', update_data, room=tournament_room)

# Import models after db initialization
from app.models import *

# Import routes after app initialization
from app.routes import *

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(tournaments_bp, url_prefix='/api/tournaments')
app.register_blueprint(teams_bp, url_prefix='/api/teams')
app.register_blueprint(matches_bp, url_prefix='/api/matches')
app.register_blueprint(leaderboard_bp, url_prefix='/api/leaderboards')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
app.register_blueprint(announcements_bp, url_prefix='/api/announcements')
app.register_blueprint(admin_bp, url_prefix='/api/admin')

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Resource not found',
        'message': 'The requested resource does not exist'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({
        'error': 'Internal server error',
        'message': 'Something went wrong on our end'
    }), 500

@app.errorhandler(429)
def rate_limit_handler(error):
    return jsonify({
        'error': 'Rate limit exceeded',
        'message': 'Too many requests. Please try again later.'
    }), 429

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0',
        'redis_available': app.config.get('REDIS_AVAILABLE', False)
    })

# Root endpoint
@app.route('/', methods=['GET'])
def root():
    return jsonify({
        'message': 'Tournament Management API',
        'version': '1.0.0',
        'documentation': '/api/docs',
        'health': '/api/health'
    })

# Run the application
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5001))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    if debug:
        app.run(debug=True, port=port)
    else:
        socketio.run(app, host='0.0.0.0', port=port, debug=False)