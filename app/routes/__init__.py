from .auth import auth_bp
from .tournaments import tournaments_bp
from .teams import teams_bp
from .matches import matches_bp
from .leaderboard import leaderboard_bp
from .notifications import notifications_bp
from .announcements import announcements_bp
from .admin import admin_bp

__all__ = [
    'auth_bp',
    'tournaments_bp',
    'teams_bp',
    'matches_bp',
    'leaderboard_bp',
    'notifications_bp',
    'announcements_bp',
    'admin_bp'
]
