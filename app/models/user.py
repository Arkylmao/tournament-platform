from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token
from datetime import datetime, timedelta
from enum import Enum
import re
from .associations import team_members

class UserRole(str, Enum):
    ADMIN = 'admin'
    ORGANIZER = 'organizer'
    PLAYER = 'player'

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Role and status
    role = db.Column(db.Enum(UserRole), default=UserRole.PLAYER, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    
    # Security features
    failed_login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    password_changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Stats
    tournaments_won = db.Column(db.Integer, default=0)
    tournaments_participated = db.Column(db.Integer, default=0)
    total_matches_played = db.Column(db.Integer, default=0)
    total_matches_won = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    organized_tournaments = db.relationship('Tournament', backref='organizer', 
                                          lazy='dynamic', cascade='all, delete-orphan')
    captained_teams = db.relationship('Team', backref='captain', lazy='dynamic')
    sent_invitations = db.relationship('TeamInvitation', 
                                     foreign_keys='TeamInvitation.invited_by_id', 
                                     backref='inviter', lazy='dynamic')
    received_invitations = db.relationship('TeamInvitation', 
                                         foreign_keys='TeamInvitation.invited_user_id', 
                                         backref='invitee', lazy='dynamic')
    
    # Security constants
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_DURATION = timedelta(minutes=30)
    
    @staticmethod
    def validate_username(username):
        """Validate username format"""
        if not username or len(username) < 3:
            return False, "Username must be at least 3 characters long"
        if not re.match(r'^[a-zA-Z0-9_-]+$', username):
            return False, "Username can only contain letters, numbers, underscores, and hyphens"
        return True, "Valid username"
    
    @staticmethod
    def validate_email(email):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "Invalid email format"
        return True, "Valid email"
    
    @staticmethod
    def validate_password(password):
        """
        Enhanced password validation:
        - At least 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one number
        - At least one special character
        """
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
        if not re.search(r'[a-z]', password):
            return False, "Password must contain at least one lowercase letter"
        if not re.search(r'[0-9]', password):
            return False, "Password must contain at least one number"
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain at least one special character"
        return True, "Valid password"
    
    def set_password(self, password):
        """Hash and set password with validation"""
        valid, message = self.validate_password(password)
        if not valid:
            raise ValueError(message)
        
        self.password_hash = generate_password_hash(password)
        self.password_changed_at = datetime.utcnow()
        self.failed_login_attempts = 0  # Reset failed attempts on password change
        self.locked_until = None  # Clear any lockout
    
    def check_password(self, password):
        """Check if password is correct with security measures"""
        # Check if account is locked
        if self.is_locked():
            return False
        
        result = check_password_hash(self.password_hash, password)
        
        if result:
            # Reset failed attempts on successful login
            self.failed_login_attempts = 0
            self.locked_until = None
        else:
            # Increment failed attempts
            self.failed_login_attempts += 1
            
            # Lock account if too many failed attempts
            if self.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
                self.locked_until = datetime.utcnow() + self.LOCKOUT_DURATION
        
        return result
    
    def is_locked(self):
        """Check if account is currently locked"""
        if self.locked_until:
            if datetime.utcnow() < self.locked_until:
                return True
            else:
                # Lock has expired, clear it
                self.locked_until = None
                self.failed_login_attempts = 0
        return False
    
    def generate_tokens(self, expires_delta=None):
        """Generate access and refresh tokens with enhanced security"""
        if self.is_locked():
            raise ValueError("Account is temporarily locked due to too many failed login attempts")
        
        if not self.is_active:
            raise ValueError("Account is deactivated")
        
        # Update last login time
        self.last_login = datetime.utcnow()
        
        # Create tokens with user claims
        additional_claims = {
            'role': self.role.value,
            'username': self.username,
            'full_name': self.full_name
        }
        
        access_token = create_access_token(
            identity=str(self.id),
            additional_claims=additional_claims,
            expires_delta=expires_delta or timedelta(hours=24)
        )
        refresh_token = create_refresh_token(
            identity=str(self.id),
            expires_delta=timedelta(days=30)
        )
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    
    @property
    def full_name(self):
        """Get full name"""
        return f"{self.first_name} {self.last_name}".strip()
    
    @property
    def win_rate(self):
        """Calculate win rate percentage"""
        if self.total_matches_played == 0:
            return 0.0
        return round((self.total_matches_won / self.total_matches_played) * 100, 2)
    
    def update_stats(self):
        """Update user statistics"""
        from app.models.team import Team
        from app.models.match import Match
        
        # Count tournaments participated
        self.tournaments_participated = Team.query.filter(
            db.or_(Team.captain_id == self.id, Team.members.any(id=self.id))
        ).count()
        
        # Count tournaments won
        won_teams = Team.query.join(Match, Match.winner_id == Team.id).filter(
            db.or_(Team.captain_id == self.id, Team.members.any(id=self.id))
        ).distinct().count()
        self.tournaments_won = won_teams
        
        db.session.commit()
    
    def can_access_resource(self, required_role):
        """Check if user has required role for resource access"""
        role_hierarchy = {
            UserRole.PLAYER: 1,
            UserRole.ORGANIZER: 2,
            UserRole.ADMIN: 3
        }
        
        user_level = role_hierarchy.get(self.role, 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        return user_level >= required_level and self.is_active
    
    def to_dict(self, include_sensitive=False):
        """Convert user to dictionary with security considerations"""
        data = {
            'id': self.id,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'role': self.role.value,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'tournaments_won': self.tournaments_won,
            'tournaments_participated': self.tournaments_participated,
            'win_rate': self.win_rate,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
        
        if include_sensitive:
            data.update({
                'email': self.email,
                'failed_login_attempts': self.failed_login_attempts,
                'is_locked': self.is_locked()
            })
        
        return data
    
    def __repr__(self):
        return f'<User {self.username}>'