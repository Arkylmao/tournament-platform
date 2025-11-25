from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token, create_refresh_token
from app import db
from app.models.user import User, UserRole
from datetime import datetime, timedelta
import re
from functools import wraps

auth_bp = Blueprint('auth', __name__)

def validate_registration_data(data):
    """Comprehensive validation for registration data"""
    errors = []
    
    # Required fields
    required_fields = ['username', 'email', 'password', 'first_name', 'last_name']
    for field in required_fields:
        if not data.get(field) or not str(data[field]).strip():
            errors.append(f"{field.replace('_', ' ').title()} is required")
    
    if errors:
        return False, errors
    
    # Validate username
    valid, message = User.validate_username(data['username'])
    if not valid:
        errors.append(message)
    
    # Validate email
    valid, message = User.validate_email(data['email'])
    if not valid:
        errors.append(message)
    
    # Validate password
    valid, message = User.validate_password(data['password'])
    if not valid:
        errors.append(message)
    
    # Validate names
    if not re.match(r'^[a-zA-Z\s-]+$', data['first_name']):
        errors.append("First name can only contain letters, spaces, and hyphens")
    if not re.match(r'^[a-zA-Z\s-]+$', data['last_name']):
        errors.append("Last name can only contain letters, spaces, and hyphens")
    
    return len(errors) == 0, errors

def check_existing_user(username, email):
    """Check if user already exists"""
    errors = []
    
    if User.query.filter_by(username=username).first():
        errors.append("Username already exists")
    if User.query.filter_by(email=email).first():
        errors.append("Email already registered")
    
    return len(errors) == 0, errors

def role_required(roles):
    """Decorator for role-based access control"""
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            user_id = get_jwt_identity()
            user = User.query.get(int(user_id))
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            if not user.is_active:
                return jsonify({'error': 'Account is deactivated'}), 403
            
            # Check if user has required role
            if isinstance(roles, list):
                if user.role not in roles:
                    return jsonify({'error': 'Insufficient permissions'}), 403
            else:
                if user.role != roles:
                    return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user with enhanced security
    Request Body:
    {
        "username": "string",
        "email": "string", 
        "password": "string",
        "first_name": "string",
        "last_name": "string"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate input data
        valid, errors = validate_registration_data(data)
        if not valid:
            return jsonify({'error': 'Validation failed', 'details': errors}), 400
        
        # Check for existing user
        exists, errors = check_existing_user(data['username'], data['email'])
        if not exists:
            return jsonify({'error': 'User already exists', 'details': errors}), 409
        
        # Create new user (force role to player for security)
        user = User(
            username=data['username'].strip(),
            email=data['email'].strip().lower(),
            first_name=data['first_name'].strip(),
            last_name=data['last_name'].strip(),
            role=UserRole.PLAYER  # Force role to player
        )
        
        # Set password (includes validation)
        try:
            user.set_password(data['password'])
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        
        db.session.add(user)
        db.session.commit()
        
        # Generate tokens
        tokens = user.generate_tokens()
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict(),
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token']
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': 'Registration failed',
            'details': str(e)
        }), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login user with enhanced security and rate limiting
    Request Body:
    {
        "username": "string",  // can be username or email
        "password": "string"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        username_or_email = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username_or_email or not password:
            return jsonify({'error': 'Username/email and password are required'}), 400
        
        # Find user by username or email
        user = User.query.filter(
            db.or_(
                User.username == username_or_email,
                User.email == username_or_email.lower()
            )
        ).first()
        
        if not user:
            # Don't reveal whether username/email exists
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check if account is locked
        if user.is_locked():
            return jsonify({
                'error': 'Account is temporarily locked due to too many failed login attempts',
                'locked_until': user.locked_until.isoformat() if user.locked_until else None
            }), 423
        
        # Verify password
        if not user.check_password(password):
            # Save failed attempt (already handled in check_password)
            db.session.commit()
            
            if user.is_locked():
                return jsonify({
                    'error': 'Account is temporarily locked due to too many failed login attempts',
                    'locked_until': user.locked_until.isoformat() if user.locked_until else None
                }), 423
            
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check if account is active
        if not user.is_active:
            return jsonify({'error': 'Account is deactivated. Please contact support.'}), 403
        
        # Generate tokens
        tokens = user.generate_tokens()
        
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict(),
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token']
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Login failed',
            'details': str(e)
        }), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(int(user_id))
        
        if not user or not user.is_active:
            return jsonify({'error': 'Invalid user'}), 401
        
        # Create new access token
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'role': user.role.value,
                'username': user.username,
                'full_name': user.full_name
            },
            expires_delta=timedelta(hours=24)
        )
        
        return jsonify({
            'access_token': access_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token refresh failed'}), 401

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(int(user_id))
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user information'}), 500

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(int(user_id))
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not current_password or not new_password:
            return jsonify({'error': 'Current password and new password are required'}), 400
        
        # Verify current password
        if not user.check_password(current_password):
            return jsonify({'error': 'Current password is incorrect'}), 401
        
        # Set new password (includes validation)
        try:
            user.set_password(new_password)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        
        db.session.commit()
        
        # Generate new tokens for security
        tokens = user.generate_tokens()
        
        return jsonify({
            'message': 'Password changed successfully',
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token']
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': 'Failed to change password',
            'details': str(e)
        }), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (client-side token invalidation)"""
    return jsonify({'message': 'Logged out successfully'}), 200