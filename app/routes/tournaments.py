from flask import Blueprint, request, jsonify, make_response
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.tournament import (
    Tournament, TournamentStatus, TournamentFormat,
    TournamentParticipant, TournamentVisibility, tournament_to_dict)
from app.models.team import Team
from app.models.user import User, UserRole
from app.utils.decorators import roles_required, tournament_organizer_required
from app.services.bracket_generator import BracketGenerator
from datetime import datetime
import logging
import traceback

logger = logging.getLogger(__name__)

tournaments_bp = Blueprint('tournaments', __name__)

@tournaments_bp.before_request
def handle_preflight():
    if request.method == 'OPTIONS':
        response = make_response()
        response.headers.add('Access-Control-Allow-Origin', 'http://localhost:3000')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

@tournaments_bp.route('/', methods=['GET'])
def get_tournaments():
    """
    Get all tournaments with optional filtering
    
    Query Parameters:
    - status: filter by status (upcoming, in_progress, etc.)
    - game_title: filter by game
    - format_type: filter by format
    - page: page number (default 1)
    - per_page: items per page (default 20)
    """
    try:
        # Get query parameters
        status = request.args.get('status')
        game_title = request.args.get('game_title')
        format_type = request.args.get('format_type')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Build query
        query = Tournament.query
        
        if status:
            query = query.filter_by(status=status)
        if game_title:
            query = query.filter(Tournament.game_title.ilike(f'%{game_title}%'))
        if format_type:
            query = query.filter_by(format_type=format_type)
        
        # Order by most recent first
        query = query.order_by(Tournament.created_at.desc())
        
        # Paginate
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        tournaments = [tournament_to_dict(t) for t in pagination.items]

        # SYNC: Update current_participants for each tournament
        for tournament in pagination.items:
            actual_count = TournamentParticipant.query.filter_by(
                tournament_id=tournament.id
            ).count()
            if tournament.current_participants != actual_count:
                tournament.current_participants = actual_count

        # Commit all at once
        db.session.commit()

        
        return jsonify({
            'tournaments': tournaments,
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to fetch tournaments', 'details': str(e)}), 500


@tournaments_bp.route('/<int:id>', methods=['GET'])
def get_tournament(id):
    """Get tournament by ID"""
    try:
        tournament = Tournament.query.get_or_404(id)
        return jsonify({
            'tournament': tournament_to_dict(tournament, include_bracket=True)
            
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to fetch tournament', 'details': str(e)}), 500


@tournaments_bp.route('/', methods=['POST'])
@jwt_required()
@roles_required(UserRole.ORGANIZER, UserRole.ADMIN)
def create_tournament():
    """
    Create a new tournament
    
    Request Body:
    {
        "name": "string",
        "description": "string",
        "game_title": "string",
        "format_type": "single_elimination|double_elimination|round_robin|swiss",
        "max_participants": int,
        "min_participants": int,
        "registration_start": "ISO datetime",
        "registration_end": "ISO datetime",
        "tournament_start": "ISO datetime",
        "tournament_end": "ISO datetime" (optional),
        "rules": "string" (optional),
        "prize_pool": float (optional),
        "prize_currency": "string" (optional),
        "visibility": "public|private|invite_only" (optional)
    }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'game_title', 'format_type', 'max_participants', 
                          'min_participants', 'registration_start', 'registration_end', 
                          'tournament_start']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Parse dates
        try:
            registration_start = datetime.fromisoformat(data['registration_start'].replace('Z', '+00:00'))
            registration_end = datetime.fromisoformat(data['registration_end'].replace('Z', '+00:00'))
            tournament_start = datetime.fromisoformat(data['tournament_start'].replace('Z', '+00:00'))
            tournament_end = None
            if data.get('tournament_end'):
                tournament_end = datetime.fromisoformat(data['tournament_end'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use ISO format'}), 400
        
        # Validate dates
        if registration_end <= registration_start:
            return jsonify({'error': 'Registration end must be after registration start'}), 400
        if tournament_start <= registration_end:
            return jsonify({'error': 'Tournament start must be after registration end'}), 400
        
        max_participants = int(data['max_participants'])
        min_participants = int(data['min_participants'])

        # Validate participant numbers
        if min_participants > max_participants:
            return jsonify({'error': 'Min participants cannot exceed max participants'}), 400
        
        # Create tournament
        tournament = Tournament(
            name=data['name'],
            description=data.get('description', ''),
            game_title=data['game_title'],
            format_type=data['format_type'],
            max_participants=data['max_participants'],
            min_participants=data['min_participants'],
            registration_start=registration_start,
            registration_end=registration_end,
            tournament_start=tournament_start,
            tournament_end=tournament_end,
            rules=data.get('rules'),
            prize_pool=data.get('prize_pool'),
            prize_currency=data.get('prize_currency', 'USD'),
            visibility=data.get('visibility', 'public'),
            organizer_id=int(current_user_id),
            status=TournamentStatus.UPCOMING
        )
        
        # Set Swiss rounds if applicable
        if tournament.format_type == TournamentFormat.SWISS:
            tournament.swiss_rounds = data.get('swiss_rounds', 5)
        
        db.session.add(tournament)
        db.session.commit()
        
        return jsonify({
            'message': 'Tournament created successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=False)
        }), 201
        
    except Exception as e:
        logging.error(traceback.format_exc())
        db.session.rollback()
        return jsonify({'error': 'Tournament creation failed', 'details': str(e)}), 500

@tournaments_bp.route('/<int:tournament_id>', methods=['PUT'])
@jwt_required()
def update_tournament(tournament_id):
    try:
        current_user_id = get_jwt_identity()
        tournament = Tournament.query.get_or_404(tournament_id)
        current_user = User.query.get_or_404(current_user_id)
        
        # Permission check - allow admin OR organizer
        is_admin = str(current_user.role) == 'admin'  # Convert enum to string
        is_organizer = tournament.organizer_id == int(current_user_id)
        
        logger.info(f"Update attempt: User {current_user_id}, Role: {current_user.role}, Is Admin: {is_admin}, Is Organizer: {is_organizer}")
        
        if not (is_admin or is_organizer):
            logger.warning(f"Unauthorized update attempt by user {current_user_id}")
            return jsonify({'error': 'Unauthorized - only organizer or admin can update'}), 403
        
        data = request.get_json()
        
        # Update tournament fields
        if 'name' in data:
            tournament.name = data['name']
        if 'game_title' in data:
            tournament.game_title = data['game_title']
        if 'description' in data:
            tournament.description = data['description']
        if 'rules' in data:
            tournament.rules = data['rules']
        if 'format_type' in data:
            tournament.format_type = data['format_type']
        if 'max_participants' in data:
            tournament.max_participants = data['max_participants']
        
        db.session.commit()
        logger.info(f"Tournament {tournament_id} updated successfully")
        return jsonify({'message': 'Tournament updated', 'tournament': tournament_to_dict(tournament, include_bracket=False)}), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Update tournament error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@tournaments_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
@tournament_organizer_required
def delete_tournament(id):
    """Delete tournament (only organizer/admin)"""
    try:
        tournament = Tournament.query.get_or_404(id)
        
        # Can't delete if tournament has started
        if tournament.status in [TournamentStatus.IN_PROGRESS, TournamentStatus.COMPLETED]:
            return jsonify({'error': 'Cannot delete tournament that has started or completed'}), 400
        
        db.session.delete(tournament)
        db.session.commit()
        
        return jsonify({
            'message': 'Tournament deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Tournament deletion failed', 'details': str(e)}), 500


@tournaments_bp.route('/<int:id>/start-registration', methods=['POST'])
@jwt_required()
def start_tournament_registration(id):
    """
    Start or reopen tournament registration
    Only tournament organizer can perform this action
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_id = int(current_user_id) # Convert to int
        
        tournament = Tournament.query.get_or_404(id)
        
        # Verify organizer
        if tournament.organizer_id != current_user_id:
            return jsonify({'error': 'Only tournament organizer can perform this action'}), 403
        
        # Check if we're still within registration period
        from datetime import datetime
        now = datetime.utcnow()
        if now > tournament.registration_end:
            return jsonify({'error': 'Registration period has ended'}), 400
        
        # Allow starting from UPCOMING or REGISTRATION_CLOSED
        if tournament.status not in [TournamentStatus.UPCOMING, TournamentStatus.REGISTRATION_CLOSED]:
            return jsonify({'error': f'Cannot start registration from status: {tournament.status}'}), 400
        
        # Update status
        tournament.status = TournamentStatus.REGISTRATION_OPEN
        db.session.commit()
        
        return jsonify({
            'message': 'Registration opened successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=False)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to start registration', 'details': str(e)}), 500

@tournaments_bp.route('/<int:id>/close-registration', methods=['POST'])
@jwt_required()
def close_tournament_registration(id):
    """
    Close tournament registration
    Only tournament organizer can perform this action
    """
    try:
        current_user_id = get_jwt_identity()
        current_user_id = int(current_user_id)  # Convert to int
        
        tournament = Tournament.query.get_or_404(id)
        
        # Verify organizer
        if tournament.organizer_id != current_user_id:
            return jsonify({'error': 'Only tournament organizer can perform this action'}), 403
        
        # Check if registration is open
        if tournament.status != TournamentStatus.REGISTRATION_OPEN:
            return jsonify({'error': 'Registration is not currently open'}), 400
        
        # Update status
        tournament.status = TournamentStatus.REGISTRATION_CLOSED
        db.session.commit()
        
        return jsonify({
            'message': 'Registration closed successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=False)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to close registration', 'details': str(e)}), 500

@tournaments_bp.route('/<int:tournament_id>/generate-bracket', methods=['POST'])
@jwt_required()
def generate_bracket(tournament_id):
    """Generate bracket for tournament"""
    try:
        current_user_id = int(get_jwt_identity())
        tournament = Tournament.query.get_or_404(tournament_id)
        current_user = User.query.get_or_404(current_user_id)
        
        # Permission: organizer or admin
        if tournament.organizer_id != current_user_id and current_user.role.value != 'admin':
            return jsonify({'error': 'Only organizer or admin can generate bracket'}), 403
        
        # Check registration is closed
        if tournament.status != TournamentStatus.REGISTRATION_CLOSED:
            return jsonify({'error': 'Registration must be closed first'}), 400
        
        # Get registered teams
        participants = TournamentParticipant.query.filter_by(
            tournament_id=tournament_id).all()
        teams = [Team.query.get(p.team_id) for p in participants]
        
        if len(teams) < tournament.min_participants:
            return jsonify({
                'error': f'Not enough teams. Need {tournament.min_participants}, have {len(teams)}'
            }), 400
        
        # Generate matches based on format
        bracket_gen = BracketGenerator()
        matches = bracket_gen.generate_bracket(tournament, teams)
        
        # Save all matches
        for match in matches:
            db.session.add(match)
        
        tournament.status = TournamentStatus.IN_PROGRESS
        tournament.bracket_generated = True
        db.session.commit()
        
        return jsonify({
            'message': f'Bracket generated with {len(matches)} matches',
            'total_matches': len(matches)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@tournaments_bp.route('/<int:tournament_id>/bracket', methods=['GET'])
def get_bracket(tournament_id):
    """Get tournament bracket with all matches"""
    try:
        tournament = Tournament.query.get_or_404(tournament_id)
        
        if not tournament.bracket_generated:
            return jsonify({'error': 'Bracket not generated yet'}), 404
        
        # Get all matches for this tournament
        from app.models.match import Match
        matches = Match.query.filter_by(tournament_id=tournament_id).order_by(
            Match.round_number, Match.match_number).all()
        
        # Group by round
        rounds = {}
        for match in matches:
            round_num = match.round_number
            if round_num not in rounds:
                rounds[round_num] = []
            rounds[round_num].append(match.to_dict())
        
        return jsonify({
            'bracket': {
                'tournament_id': tournament_id,
                'format': str(tournament.format_type),
                'rounds': rounds,
                'total_rounds': len(rounds),
                'total_matches': len(matches)
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@tournaments_bp.route('/<int:id>/start', methods=['POST'])
@jwt_required()
@tournament_organizer_required
def start_tournament(id):
    """Start the tournament"""
    try:
        tournament = Tournament.query.get_or_404(id)
        tournament.start_tournament()
        
        return jsonify({
            'message': 'Tournament started successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=True)
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to start tournament', 'details': str(e)}), 500

@tournaments_bp.route('/<int:tournament_id>/participants', methods=['GET'])
def get_tournament_participants(tournament_id):
    try:
        tournament = Tournament.query.get(tournament_id)
        if not tournament:
            return jsonify({'error': 'Tournament not found'}), 404
        
        # Get all teams registered for this tournament
        participants = db.session.query(Team).join(
            TournamentParticipant
        ).filter(
            TournamentParticipant.tournament_id == tournament_id
        ).all()
        
        return jsonify({
            'participants': [team.to_dict() for team in participants],
            'total': len(participants)
        }), 200
        
    except Exception as e:
        logger.error(f"Get participants error: {str(e)}")
        return jsonify({'error': 'Failed to get participants', 'details': str(e)}), 500

@tournaments_bp.route('/<int:tournament_id>/register', methods=['POST'])
@jwt_required()
def register_team_for_tournament(tournament_id):
    """Register a team for a tournament"""
    try:
        current_user_id = get_jwt_identity()
        current_user_id = int(current_user_id)
        data = request.get_json()
        team_id = data.get('team_id')
        
        if not team_id:
            return jsonify({'error': 'team_id is required'}), 400
        
        tournament = Tournament.query.get_or_404(tournament_id)
        team = Team.query.get_or_404(team_id)
        
        # Verify user is team captain
        if team.captain_id != current_user_id:
            return jsonify({'error': 'Only team captain can register'}), 403
        
        # Check if tournament is accepting registrations
        if not tournament.can_register():
            return jsonify({'error': 'Tournament is not accepting registrations'}), 400
        
        # Use the Tournament model's register method
        participant = tournament.register_team(team_id)
        
        return jsonify({
            'message': 'Team registered successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=False)
        }), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@tournaments_bp.route('/<int:tournament_id>/unregister', methods=['DELETE'])
@jwt_required()
def unregister_from_tournament(tournament_id):
    """Unregister current user's team from tournament"""
    try:
        current_user_id = int(get_jwt_identity())
        tournament = Tournament.query.get_or_404(tournament_id)
        
        # Find user's team in this tournament
        participant = TournamentParticipant.query.join(Team).filter(
            TournamentParticipant.tournament_id == tournament_id,
            Team.captain_id == current_user_id
        ).first()
        
        if not participant:
            return jsonify({'error': 'No team registered'}), 404
        
        # Use tournament's unregister method
        tournament.unregister_team(participant.team_id)
        
        return jsonify({
            'message': 'Team unregistered successfully',
            'tournament': tournament_to_dict(tournament, include_bracket=False)
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        logger.error(f"Unregistration error: {str(e)}")
        return jsonify({'error': str(e)}), 500