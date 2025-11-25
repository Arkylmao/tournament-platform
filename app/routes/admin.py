from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.user import User, UserRole
from app.models.tournament import Tournament
from app.models.team import Team
from app.utils.decorators import roles_required

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@roles_required([UserRole.ADMIN])
def list_users():
    """List all users with filters (admin only)"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        role = request.args.get('role')
        search = request.args.get('search')
        
        query = User.query
        
        if role:
            query = query.filter_by(role=UserRole[role.upper()])
        
        if search:
            query = query.filter(
                (User.username.ilike(f'%{search}%')) |
                (User.email.ilike(f'%{search}%')) |
                (User.first_name.ilike(f'%{search}%')) |
                (User.last_name.ilike(f'%{search}%'))
            )
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'users': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'page': page,
            'pages': pagination.pages
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to list users', 'details': str(e)}), 500


@admin_bp.route('/users/<int:user_id>/ban', methods=['POST'])
@jwt_required()
@roles_required([UserRole.ADMIN])
def ban_user(user_id):
    """Ban a user (admin only)"""
    try:
        user = User.query.get_or_404(user_id)
        user.is_active = False
        db.session.commit()
        
        return jsonify({'message': f'User {user.username} has been banned'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to ban user', 'details': str(e)}), 500


@admin_bp.route('/users/<int:user_id>/unban', methods=['POST'])
@jwt_required()
@roles_required([UserRole.ADMIN])
def unban_user(user_id):
    """Unban a user (admin only)"""
    try:
        user = User.query.get_or_404(user_id)
        user.is_active = True
        db.session.commit()
        
        return jsonify({'message': f'User {user.username} has been unbanned'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to unban user', 'details': str(e)}), 500


@admin_bp.route('/users/<int:user_id>/role', methods=['PUT'])
@jwt_required()
@roles_required([UserRole.ADMIN])
def change_user_role(user_id):
    """Change user role (admin only)"""
    try:
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        if 'role' not in data:
            return jsonify({'error': 'Role is required'}), 400
        
        try:
            new_role = UserRole[data['role'].upper()]
        except KeyError:
            return jsonify({'error': 'Invalid role'}), 400
        
        user.role = new_role
        db.session.commit()
        
        return jsonify({
            'message': f'User role updated to {new_role.value}',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update role', 'details': str(e)}), 500


@admin_bp.route('/stats', methods=['GET'])
@jwt_required()
@roles_required([UserRole.ADMIN])
def get_platform_stats():
    """Get platform statistics (admin only)"""
    try:
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        total_tournaments = Tournament.query.count()
        active_tournaments = Tournament.query.filter(
            Tournament.status.in_(['registration_open', 'ongoing'])
        ).count()
        total_teams = Team.query.count()
        
        return jsonify({
            'users': {
                'total': total_users,
                'active': active_users
            },
            'tournaments': {
                'total': total_tournaments,
                'active': active_tournaments
            },
            'teams': {
                'total': total_teams
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to fetch stats', 'details': str(e)}), 500