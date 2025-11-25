from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, jwt_required as jwt_optional
from app import db
from app.models.team import Team, TeamInvitation
from app.models.user import User
from app.models.tournament import Tournament, TournamentStatus

teams_bp = Blueprint('teams', __name__)

@teams_bp.route('/', methods=['GET'])
def list_teams():
    """
    List teams - public or user-specific
    Query params:
    - my_teams=true: Get only current user's teams (requires auth)
    - tournament_id=X: Filter by tournament
    - page, per_page: Pagination
    """
    my_teams_flag = request.args.get('my_teams', 'false').lower() == 'true'
    tournament_id = request.args.get('tournament_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    # Check if requesting user-specific teams
    if my_teams_flag:
        # Must be authenticated
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'Authentication required for my_teams'}), 401
        
        try:
            from flask_jwt_extended import decode_token
            token = auth_header.split(' ')[1] if ' ' in auth_header else auth_header
            decoded = decode_token(token)
            current_user_id = int(decoded['sub'])
        except:
            return jsonify({'error': 'Invalid token'}), 401
        
        # Get teams where user is captain
        captain_teams = Team.query.filter_by(captain_id=current_user_id).all()

        # Get teams where user is member
        user = User.query.get(current_user_id)
        member_teams = list(user.teams.all()) if user else []

        all_teams = {team.id: team for team in captain_teams}
        for team in member_teams:
            all_teams[team.id] = team

        teams_list = list(all_teams.values())

        return jsonify({
            'teams': [team.to_dict() for team in teams_list],
            'total': len(teams_list)
        }), 200

    # Public listing
    query = Team.query
    if tournament_id:
        query = query.filter_by(tournament_id=tournament_id)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    teams = [team.to_dict() for team in pagination.items]

    return jsonify({
        'teams': teams,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200


@teams_bp.route('/<int:id>', methods=['GET'])
def get_team(id):
    """Get team details"""
    try:
        team = Team.query.get_or_404(id)
        return jsonify({'team': team.to_dict()}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to fetch team', 'details': str(e)}), 500


@teams_bp.route('/', methods=['POST'])
@jwt_required()
def create_team():
    """Create a new team"""
    try:
        current_user_id = int(get_jwt_identity())
        data = request.get_json()
        
        required_fields = ['name', 'tag', 'tournament_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        tournament_id = int(data['tournament_id'])
        tournament = Tournament.query.get_or_404(tournament_id)
        
        if tournament.status != TournamentStatus.REGISTRATION_OPEN:
            return jsonify({'error': 'Tournament registration is not open'}), 400
        
        existing_team = Team.query.filter_by(
            captain_id=current_user_id,
            tournament_id=tournament_id
        ).first()
        if existing_team:
            return jsonify({'error': 'You already have a team in this tournament'}), 400
        
        team = Team(
            name=data['name'],
            tag=data['tag'].upper(),
            tournament_id=tournament_id,
            captain_id=current_user_id
        )
        
        db.session.add(team)
        db.session.flush()
        
        # Add captain as first member
        current_user = User.query.get(current_user_id)
        team.members.append(current_user)
        
        tournament.current_participants += 1
        
        db.session.commit()
        
        return jsonify({
            'message': 'Team created successfully',
            'team': team.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create team', 'details': str(e)}), 500


@teams_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_team(id):
    """Update team (captain only)"""
    try:
        current_user_id = int(get_jwt_identity())
        team = Team.query.get_or_404(id)
        
        if team.captain_id != current_user_id:
            return jsonify({'error': 'Only team captain can update team'}), 403
        
        data = request.get_json()
        
        if 'name' in data:
            team.name = data['name']
        if 'tag' in data:
            team.tag = data['tag'].upper()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Team updated successfully',
            'team': team.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update team', 'details': str(e)}), 500


@teams_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_team(id):
    """Delete team (captain only)"""
    try:
        current_user_id = int(get_jwt_identity())
        team = Team.query.get_or_404(id)
        
        if team.captain_id != current_user_id:
            return jsonify({'error': 'Only team captain can delete team'}), 403
        
        db.session.delete(team)
        db.session.commit()
        
        return jsonify({'message': 'Team deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete team', 'details': str(e)}), 500

@teams_bp.route('/invitations', methods=['GET'])
@jwt_required()
def get_invitations():
    """Get current user's pending invitations"""
    try:
        current_user_id = int(get_jwt_identity())
        
        invitations = TeamInvitation.query.filter_by(
            invited_user_id=current_user_id,
            status='pending'
        ).all()
        
        return jsonify({
            'invitations': [inv.to_dict() for inv in invitations]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to fetch invitations', 'details': str(e)}), 500


@teams_bp.route('/invitations/<int:invitation_id>/accept', methods=['POST'])
@jwt_required()
def accept_invitation(invitation_id):
    """Accept team invitation"""
    try:
        current_user_id = int(get_jwt_identity())
        invitation = TeamInvitation.query.get_or_404(invitation_id)
        
        if invitation.invited_user_id != current_user_id:
            return jsonify({'error': 'Not authorized'}), 403
        
        invitation.accept()
        
        return jsonify({
            'message': 'Invitation accepted',
            'team': invitation.team.to_dict()
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to accept invitation', 'details': str(e)}), 500


@teams_bp.route('/invitations/<int:invitation_id>/decline', methods=['POST'])
@jwt_required()
def decline_invitation(invitation_id):
    """Decline team invitation"""
    try:
        current_user_id = int(get_jwt_identity())
        invitation = TeamInvitation.query.get_or_404(invitation_id)
        
        if invitation.invited_user_id != current_user_id:
            return jsonify({'error': 'Not authorized'}), 403
        
        invitation.decline()
        
        return jsonify({'message': 'Invitation declined'}), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to decline invitation', 'details': str(e)}), 500

@teams_bp.route('/<int:team_id>/invite', methods=['POST'])
@jwt_required()
def invite_member(team_id):
    """Invite user to team (captain only)"""
    try:
        current_user_id = int(get_jwt_identity())
        data = request.get_json()
        
        team = Team.query.get_or_404(team_id)
        
        if team.captain_id != current_user_id:
            return jsonify({'error': 'Only team captain can invite members'}), 403
        
        username = data.get('username')
        invited_user = User.query.filter_by(username=username).first()
        
        if not invited_user:
            return jsonify({'error': 'User not found'}), 404
        
        if team.is_member(invited_user.id):
            return jsonify({'error': 'User is already a team member'}), 400
        
        existing = TeamInvitation.query.filter_by(
            team_id=team_id,
            invited_user_id=invited_user.id,
            status='pending'
        ).first()
        
        if existing:
            return jsonify({'error': 'Invitation already sent'}), 400
        
        invitation = TeamInvitation(
            team_id=team_id,
            invited_user_id=invited_user.id,
            invited_by_id=current_user_id,
            message=data.get('message', '')
        )
        
        db.session.add(invitation)
        db.session.commit()
        
        # Send notification
        from app.services.notification_service import NotificationService
        current_user = User.query.get(current_user_id)
        NotificationService.notify_team_invitation(
            invited_user_id=invited_user.id,
            team_name=team.name,
            invited_by_name=current_user.full_name,
            team_id=team_id
        )
        
        return jsonify({
            'message': 'Invitation sent successfully',
            'invitation': invitation.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to send invitation', 'details': str(e)}), 500