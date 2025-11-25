from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from app.models.user import User, UserRole

def roles_required(*allowed_roles):
    """
    Decorator to restrict access based on user roles.
    Usage: @roles_required(UserRole.ADMIN, UserRole.ORGANIZER)
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                current_user_id = get_jwt_identity()
                if not current_user_id:
                    return jsonify({'error': 'Authentication required'}), 401
                
                user = User.query.get(current_user_id)
                if not user:
                    return jsonify({'error': 'User not found'}), 404
                
                if not user.is_active:
                    return jsonify({'error': 'Account is disabled'}), 403
                
                # Check if user role is in allowed roles
                allowed_role_values = [role.value if isinstance(role, UserRole) else role 
                       for role in allowed_roles]
                if user.role.value not in allowed_role_values:
                    return jsonify({'error': 'Insufficient permissions'}), 403
                
                return fn(*args, **kwargs)
            except Exception as e:
                return jsonify({'error': 'Authorization failed', 'details': str(e)}), 500
        return wrapper
    return decorator

def tournament_organizer_required(fn):
    """
    Decorator to ensure user is the tournament organizer or admin.
    Expects tournament_id in route parameters.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        from app.models.tournament import Tournament
        
        try:
            current_user_id = get_jwt_identity()
            if not current_user_id:
                return jsonify({'error': 'Authentication required'}), 401
            
            user = User.query.get(current_user_id)
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            tournament_id = kwargs.get('tournament_id') or kwargs.get('id')
            if not tournament_id:
                return jsonify({'error': 'Tournament ID required'}), 400
            
            tournament = Tournament.query.get_or_404(tournament_id)
            
            # Allow if user is admin or tournament organizer
            if user.role != UserRole.ADMIN and tournament.organizer_id != current_user_id:
                return jsonify({'error': 'Only tournament organizer can perform this action'}), 403
            
            return fn(*args, **kwargs)
        except Exception as e:
            return jsonify({'error': 'Authorization failed', 'details': str(e)}), 500
    return wrapper

def team_captain_required(fn):
    """
    Decorator to ensure user is the team captain or admin.
    Expects team_id in route parameters.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        from app.models.team import Team
        
        try:
            current_user_id = get_jwt_identity()
            if not current_user_id:
                return jsonify({'error': 'Authentication required'}), 401
            
            user = User.query.get(current_user_id)
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            team_id = kwargs.get('team_id') or kwargs.get('id')
            if not team_id:
                return jsonify({'error': 'Team ID required'}), 400
            
            team = Team.query.get_or_404(team_id)
            
            # Allow if user is admin or team captain
            if user.role != UserRole.ADMIN and team.captain_id != current_user_id:
                return jsonify({'error': 'Only team captain can perform this action'}), 403
            
            return fn(*args, **kwargs)
        except Exception as e:
            return jsonify({'error': 'Authorization failed', 'details': str(e)}), 500
    return wrapper