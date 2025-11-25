from flask import Blueprint, request, jsonify
from app.services.leaderboard_service import LeaderboardService

leaderboard_bp = Blueprint('leaderboard', __name__)

@leaderboard_bp.route('/tournament/<int:tournament_id>', methods=['GET'])
def tournament_leaderboard(tournament_id):
    """
    Get leaderboard for a tournament
    """
    try:
        standings = LeaderboardService.get_tournament_standings(tournament_id)
        return jsonify({'standings': standings}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@leaderboard_bp.route('/global', methods=['GET'])
def global_leaderboard():
    """
    Global leaderboard across all tournaments
    
    Query Params:
    - game_title (optional)
    - limit (optional, default 100)
    """
    game_title = request.args.get('game_title')
    limit = request.args.get('limit', 100, type=int)
    leaderboard = LeaderboardService.get_global_leaderboard(game_title, limit)
    return jsonify({'leaderboard': leaderboard}), 200
