from app import db
from app.models.team import Team
from app.models.user import User
from app.models.match import Match, MatchStatus
from app.models.tournament import Tournament, TournamentFormat, TournamentStatus
from sqlalchemy import func, desc

class LeaderboardService:
    """Service for generating tournament leaderboards and rankings"""
    
    @staticmethod
    def get_tournament_standings(tournament_id):
        """Get current standings for a tournament"""
        tournament = Tournament.query.get_or_404(tournament_id)
        
        if tournament.format_type == TournamentFormat.ROUND_ROBIN:
            return LeaderboardService._round_robin_standings(tournament)
        elif tournament.format_type == TournamentFormat.SWISS:
            return LeaderboardService._swiss_standings(tournament)
        elif tournament.format_type in [TournamentFormat.SINGLE_ELIMINATION, TournamentFormat.DOUBLE_ELIMINATION]:
            return LeaderboardService._elimination_standings(tournament)
        else:
            raise ValueError(f"Unsupported format for standings: {tournament.format_type}")
    
    @staticmethod
    def _round_robin_standings(tournament):
        """Generate round robin standings"""
        teams = Team.query.filter_by(
            tournament_id=tournament.id,
            is_disqualified=False
        ).order_by(
            desc(Team.points),
            desc(Team.wins),
            desc(Team.win_rate)
        ).all()
        
        standings = []
        for rank, team in enumerate(teams, start=1):
            standings.append({
                'rank': rank,
                'team': team.to_dict(include_members=False),
                'points': team.points,
                'wins': team.wins,
                'losses': team.losses,
                'win_rate': team.win_rate,
                'matches_played': team.match_count
            })
        
        return standings
    
    @staticmethod
    def _swiss_standings(tournament):
        """Generate Swiss system standings"""
        teams = Team.query.filter_by(
            tournament_id=tournament.id,
            is_disqualified=False
        ).order_by(
            desc(Team.points),
            desc(Team.buchholz_score),
            desc(Team.wins)
        ).all()
        
        standings = []
        for rank, team in enumerate(teams, start=1):
            standings.append({
                'rank': rank,
                'team': team.to_dict(include_members=False),
                'points': team.points,
                'wins': team.wins,
                'losses': team.losses,
                'buchholz_score': team.buchholz_score,
                'matches_played': team.match_count
            })
        
        return standings
    
    @staticmethod
    def _elimination_standings(tournament):
        """Generate elimination bracket standings based on placement"""
        teams = Team.query.filter_by(
            tournament_id=tournament.id,
            is_disqualified=False
        ).order_by(
            Team.final_placement.asc().nullslast(),
            desc(Team.wins)
        ).all()
        
        standings = []
        for team in teams:
            standings.append({
                'rank': team.final_placement or 'In Progress',
                'team': team.to_dict(include_members=False),
                'wins': team.wins,
                'losses': team.losses
            })
        
        return standings
    
    @staticmethod
    def calculate_buchholz_scores(tournament_id):
        """Calculate Buchholz scores (tiebreaker) for Swiss system"""
        tournament = Tournament.query.get_or_404(tournament_id)
        
        if tournament.format_type != TournamentFormat.SWISS:
            raise ValueError("Buchholz scores only apply to Swiss tournaments")
        
        teams = tournament.registered_teams
        # Buchholz score = sum of opponent scores
        for team in teams:
            opponents_points = 0
            
            # Get all opponents
            matches = db.session.query(Match).filter(
                db.or_(
                    Match.team1_id == team.id,
                    Match.team2_id == team.id
                ),
                Match.tournament_id == tournament_id,
                Match.status == MatchStatus.COMPLETED
            ).all()
            
            for match in matches:
                opponent_id = match.team2_id if match.team1_id == team.id else match.team1_id
                if opponent_id:
                    opponent = Team.query.get(opponent_id)
                    if opponent:
                        opponents_points += opponent.points
            
            team.buchholz_score = opponents_points
        
        db.session.commit()
    
    @staticmethod
    def get_global_leaderboard(game_title=None, limit=100):
        """Get global leaderboard across all tournaments"""
        query = db.session.query(
            Team.captain_id,
            func.count(Team.id).label('tournaments_played'),
            func.sum(Team.wins).label('total_wins'),
            func.sum(Team.losses).label('total_losses'),
            func.count(func.nullif(Team.final_placement == 1, False)).label('first_place_finishes')
        ).join(Tournament).filter(
            Tournament.status == TournamentStatus.COMPLETED
        )
        
        if game_title:
            query = query.filter(Tournament.game_title == game_title)
        
        query = query.group_by(Team.captain_id).order_by(
            desc('first_place_finishes'),
            desc('total_wins')
        ).limit(limit)
        
        results = query.all()
        
        leaderboard = []
        for rank, result in enumerate(results, start=1):
            from app.models.user import User
            user = User.query.get(result.captain_id)
            if user:
                total_matches = result.total_wins + result.total_losses
                win_rate = (result.total_wins / total_matches * 100) if total_matches > 0 else 0
                
                leaderboard.append({
                    'rank': rank,
                    'user': user.to_dict(),
                    'tournaments_played': result.tournaments_played,
                    'first_place_finishes': result.first_place_finishes,
                    'total_wins': result.total_wins,
                    'total_losses': result.total_losses,
                    'win_rate': round(win_rate, 2)
                })
        
        return leaderboard
