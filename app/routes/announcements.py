from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.notification import Announcement
from app.models.user import User, UserRole
from app.utils.decorators import roles_required

announcements_bp = Blueprint('announcements', __name__)


@announcements_bp.route('/', methods=['GET'])
def get_announcements():
    """Get announcements (public or tournament-specific)"""
    try:
        tournament_id = request.args.get('tournament_id', type=int)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = Announcement.query
        
        if tournament_id:
            # Tournament-specific announcements
            query = query.filter_by(tournament_id=tournament_id)
        else:
            # Site-wide announcements only
            query = query.filter_by(tournament_id=None)
        
        # Pinned first, then by date
        query = query.order_by(
            Announcement.is_pinned.desc(),
            Announcement.created_at.desc()
        )
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'announcements': [a.to_dict() for a in pagination.items],
            'total': pagination.total,
            'page': page,
            'pages': pagination.pages
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to fetch announcements', 'details': str(e)}), 500


@announcements_bp.route('/', methods=['POST'])
@jwt_required()
@roles_required([UserRole.ADMIN, UserRole.ORGANIZER])
def create_announcement():
    """Create announcement (admin/organizer only)"""
    try:
        current_user_id = int(get_jwt_identity())
        data = request.get_json()
        
        # Validate
        if 'title' not in data or 'content' not in data:
            return jsonify({'error': 'Title and content are required'}), 400
        
        tournament_id = data.get('tournament_id')
        
        # If tournament-specific, verify organizer owns tournament
        if tournament_id:
            from app.models.tournament import Tournament
            tournament = Tournament.query.get_or_404(tournament_id)
            
            current_user = User.query.get(current_user_id)
            if current_user.role != UserRole.ADMIN and tournament.organizer_id != current_user_id:
                return jsonify({'error': 'Not authorized for this tournament'}), 403
        
        announcement = Announcement(
            title=data['title'],
            content=data['content'],
            author_id=current_user_id,
            tournament_id=tournament_id,
            is_pinned=data.get('is_pinned', False)
        )
        
        db.session.add(announcement)
        db.session.commit()
        
        # Optional: Send notifications to relevant users
        if not tournament_id:
            # Site-wide announcement - notify all
            from app.services.notification_service import NotificationService
            NotificationService.broadcast_announcement(
                title=f"New Announcement: {data['title']}",
                message=data['content'][:200]
            )
        
        return jsonify({
            'message': 'Announcement created successfully',
            'announcement': announcement.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create announcement', 'details': str(e)}), 500


@announcements_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
@roles_required([UserRole.ADMIN, UserRole.ORGANIZER])
def update_announcement(id):
    """Update announcement (author/admin only)"""
    try:
        current_user_id = int(get_jwt_identity())
        announcement = Announcement.query.get_or_404(id)
        
        current_user = User.query.get(current_user_id)
        
        # Check authorization
        if current_user.role != UserRole.ADMIN and announcement.author_id != current_user_id:
            return jsonify({'error': 'Not authorized'}), 403
        
        data = request.get_json()
        
        if 'title' in data:
            announcement.title = data['title']
        if 'content' in data:
            announcement.content = data['content']
        if 'is_pinned' in data:
            announcement.is_pinned = data['is_pinned']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Announcement updated successfully',
            'announcement': announcement.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update announcement', 'details': str(e)}), 500


@announcements_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
@roles_required([UserRole.ADMIN, UserRole.ORGANIZER])
def delete_announcement(id):
    """Delete announcement (author/admin only)"""
    try:
        current_user_id = int(get_jwt_identity())
        announcement = Announcement.query.get_or_404(id)
        
        current_user = User.query.get(current_user_id)
        
        if current_user.role != UserRole.ADMIN and announcement.author_id != current_user_id:
            return jsonify({'error': 'Not authorized'}), 403
        
        db.session.delete(announcement)
        db.session.commit()
        
        return jsonify({'message': 'Announcement deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete announcement', 'details': str(e)}), 500