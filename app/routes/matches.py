from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models.match import Match, MatchStatus
from app.utils.decorators import roles_required, tournament_organizer_required
from app.models.user import UserRole, User

matches_bp = Blueprint('matches', __name__)

@matches_bp.route('/', methods=['GET'])
def list_matches():
    """
    List matches with optional filters:
    - tournament_id, round_number, status
    Pagination: page, per_page
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    tournament_id = request.args.get('tournament_id', type=int)
    round_number = request.args.get('round_number', type=int)
    status = request.args.get('status')

    query = Match.query
    if tournament_id:
        query = query.filter_by(tournament_id=tournament_id)
    if round_number:
        query = query.filter_by(round_number=round_number)
    if status:
        query = query.filter_by(status=status)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    matches = [m.to_dict() for m in pagination.items]
    return jsonify({
        'matches': matches,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@matches_bp.route('/<int:id>', methods=['GET'])
def get_match(id):
    """Get single match by ID"""
    match = Match.query.get_or_404(id)
    return jsonify({'match': match.to_dict()}), 200

@matches_bp.route('/<int:id>/start', methods=['POST'])
@jwt_required()
@roles_required(UserRole.ORGANIZER, UserRole.ADMIN)
def start_match(id):
    """Start a match (organizer/admin)"""
    match = Match.query.get_or_404(id)
    try:
        match.start_match()
        return jsonify({'message': 'Match started', 'match': match.to_dict()}), 200
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400

@matches_bp.route('/<int:id>/report', methods=['POST'])
@jwt_required()
@roles_required(UserRole.ORGANIZER, UserRole.ADMIN)
def report_score(id):
    """
    Report score for a match
    
    Body:
    {
      "team1_score": int,
      "team2_score": int
    }
    """
    match = Match.query.get_or_404(id)
    data = request.get_json()
    try:
        match.report_score(data['team1_score'], data['team2_score'])
        return jsonify({'message': 'Score reported', 'match': match.to_dict()}), 200
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400

@matches_bp.route('/<int:id>/complete', methods=['POST'])
@jwt_required()
@roles_required(UserRole.ORGANIZER, UserRole.ADMIN)
def complete_match(id):
    """Complete a match (organizer/admin)"""
    match = Match.query.get_or_404(id)
    try:
        match.complete_match()
        return jsonify({'message': 'Match completed', 'match': match.to_dict()}), 200
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 400

@matches_bp.route('/<int:id>/dispute', methods=['POST'])
@jwt_required()
@roles_required(UserRole.ORGANIZER, UserRole.ADMIN)
def dispute_match(id):
    """
    Dispute a match
    
    Body:
    {
      "notes": "string"
    }
    """
    match = Match.query.get_or_404(id)
    match.dispute(request.json.get('notes'))
    return jsonify({'message': 'Match disputed', 'match': match.to_dict()}), 200

@matches_bp.route('/<int:match_id>/result', methods=['POST'])
@jwt_required()
def submit_result(match_id):
    """Submit match result"""
    try:
        current_user_id = int(get_jwt_identity())
        match = Match.query.get_or_404(match_id)
        data = request.get_json()
        
        team1_score = data.get('team1_score')
        team2_score = data.get('team2_score')
        
        # Validate scores
        if team1_score is None or team2_score is None:
            return jsonify({'error': 'Both scores required'}), 400
        if team1_score < 0 or team2_score < 0:
            return jsonify({'error': 'Negative scores not allowed'}), 400
        if team1_score == team2_score:
            return jsonify({'error': 'No ties allowed'}), 400
        
        # Permission check
        user = User.query.get_or_404(current_user_id)
        is_captain = (
            (match.team1_id and match.team1.captain_id == current_user_id) or
            (match.team2_id and match.team2.captain_id == current_user_id)
        )
        is_admin = user.role.value == 'admin'
        
        if not is_captain and not is_admin:
            return jsonify({'error': 'Only team captains or admin can submit results'}), 403
        
        # Update match
        match.team1_score = team1_score
        match.team2_score = team2_score
        match.winner_id = match.team1_id if team1_score > team2_score else match.team2_id
        match.status = MatchStatus.COMPLETED
        
        # Update team stats
        winner = match.team1 if match.winner_id == match.team1_id else match.team2
        loser = match.team2 if match.winner_id == match.team1_id else match.team1
        winner.wins += 1
        loser.losses += 1
        
        db.session.commit()
        
        return jsonify({
            'message': 'Result submitted',
            'match': match.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
