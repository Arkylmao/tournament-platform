import math
import random
from app import db
from app.models.match import Match, MatchStatus
from app.models.team import Team
from app.models.tournament import TournamentFormat, TournamentStatus

class BracketGenerator:
    """Service for generating tournament brackets"""
    
    @staticmethod
    def generate_bracket(tournament):
        """Generate bracket based on tournament format"""
        if tournament.format_type == TournamentFormat.SINGLE_ELIMINATION:
            return BracketGenerator._generate_single_elimination(tournament)
        elif tournament.format_type == TournamentFormat.DOUBLE_ELIMINATION:
            return BracketGenerator._generate_double_elimination(tournament)
        elif tournament.format_type == TournamentFormat.ROUND_ROBIN:
            return BracketGenerator._generate_round_robin(tournament)
        elif tournament.format_type == TournamentFormat.SWISS:
            return BracketGenerator._generate_swiss_first_round(tournament)
        else:
            raise ValueError(f"Unsupported format: {tournament.format_type}")
    
    @staticmethod
    def _generate_single_elimination(tournament):
        """Generate single elimination bracket"""
        teams = tournament.registered_teams
        num_teams = len(teams)
        
        if num_teams < tournament.min_participants:
            raise ValueError(f"Need at least {tournament.min_participants} teams")
        
        # Seed teams
        BracketGenerator._seed_teams(teams)
        
        # Calculate number of rounds
        total_rounds = math.ceil(math.log2(num_teams))
        tournament.total_rounds = total_rounds
        
        # Calculate byes needed
        next_power_of_2 = 2 ** total_rounds
        byes_needed = next_power_of_2 - num_teams
        
        # Create bracket structure
        bracket = {
            'format': 'single_elimination',
            'total_rounds': total_rounds,
            'rounds': []
        }
        
        # Generate first round matches
        matches = []
        match_number = 0
        teams_with_byes = teams[:byes_needed]
        teams_to_play = teams[byes_needed:]
        
        # Create matches for teams without byes
        for i in range(0, len(teams_to_play), 2):
            if i + 1 < len(teams_to_play):
                match = Match(
                    tournament_id=tournament.id,
                    team1_id=teams_to_play[i].id,
                    team2_id=teams_to_play[i + 1].id,
                    round_number=1,
                    match_number=match_number,
                    bracket_position='main',
                    status=MatchStatus.SCHEDULED
                )
                db.session.add(match)
                matches.append(match)
                match_number += 1
        
        # Create bye matches for seeded teams
        for team in teams_with_byes:
            match = Match(
                tournament_id=tournament.id,
                team1_id=team.id,
                winner_id=team.id,
                round_number=1,
                match_number=match_number,
                bracket_position='main',
                status=MatchStatus.COMPLETED,
                is_bye=True
            )
            db.session.add(match)
            match_number += 1
        
        bracket['rounds'].append({
            'round_number': 1,
            'matches': [m.to_dict() for m in matches]
        })
        
        # Generate placeholder matches for subsequent rounds
        for round_num in range(2, total_rounds + 1):
            num_matches = 2 ** (total_rounds - round_num)
            round_matches = []
            
            for i in range(num_matches):
                match = Match(
                    tournament_id=tournament.id,
                    round_number=round_num,
                    match_number=i,
                    bracket_position='finals' if round_num == total_rounds else 'main',
                    status=MatchStatus.SCHEDULED
                )
                db.session.add(match)
                round_matches.append(match)
            
            bracket['rounds'].append({
                'round_number': round_num,
                'matches': len(matches)
            })
        
        tournament.bracket_data = bracket
        tournament.current_round = 1
        db.session.commit()
        
        return bracket
    
    @staticmethod
    def _generate_double_elimination(tournament):
        """Generate double elimination bracket"""
        teams = tournament.registered_teams
        num_teams = len(teams)
        
        if num_teams < tournament.min_participants:
            raise ValueError(f"Need at least {tournament.min_participants} teams")
        
        BracketGenerator._seed_teams(teams)
        
        # Calculate rounds for upper bracket
        upper_rounds = math.ceil(math.log2(num_teams))
        lower_rounds = (upper_rounds - 1) * 2
        total_rounds = upper_rounds + lower_rounds + 1  # +1 for grand finals
        
        tournament.total_rounds = total_rounds
        
        bracket = {
            'format': 'double_elimination',
            'total_rounds': total_rounds,
            'upper_bracket': [],
            'lower_bracket': [],
            'grand_finals': None
        }
        
        # Generate upper bracket first round
        match_number = 0
        for i in range(0, num_teams, 2):
            if i + 1 < num_teams:
                match = Match(
                    tournament_id=tournament.id,
                    team1_id=teams[i].id,
                    team2_id=teams[i + 1].id,
                    round_number=1,
                    match_number=match_number,
                    bracket_position='upper_bracket',
                    status=MatchStatus.SCHEDULED
                )
                db.session.add(match)
                match_number += 1
        
        # Create placeholder lower bracket matches
        lower_match_number = 0
        for round_num in range(1, lower_rounds + 1):
            num_matches = max(1, num_teams // (2 ** ((round_num + 1) // 2)))
            for i in range(num_matches):
                match = Match(
                    tournament_id=tournament.id,
                    round_number=round_num,
                    match_number=lower_match_number,
                    bracket_position='lower_bracket',
                    status=MatchStatus.SCHEDULED
                )
                db.session.add(match)
                lower_match_number += 1
        
        # Grand finals
        grand_finals = Match(
            tournament_id=tournament.id,
            round_number=total_rounds,
            match_number=0,
            bracket_position='grand_finals',
            status=MatchStatus.SCHEDULED
        )
        db.session.add(grand_finals)
        
        tournament.bracket_data = bracket
        tournament.current_round = 1
        db.session.commit()
        
        return bracket
    
    @staticmethod
    def _generate_round_robin(tournament):
        """Generate round robin bracket"""
        teams = tournament.registered_teams
        num_teams = len(teams)
        
        if num_teams < tournament.min_participants:
            raise ValueError(f"Need at least {tournament.min_participants} teams")
        
        # In round robin, each team plays every other team once
        total_rounds = num_teams - 1 if num_teams % 2 == 0 else num_teams
        tournament.total_rounds = total_rounds
        
        bracket = {
            'format': 'round_robin',
            'total_rounds': total_rounds,
            'rounds': []
        }
        
        # Generate all matches
        matches_created = set()
        round_number = 1
        
        for i, team1 in enumerate(teams):
            for j, team2 in enumerate(teams):
                if i < j:  # Avoid duplicate pairings
                    match_key = tuple(sorted([team1.id, team2.id]))
                    if match_key not in matches_created:
                        match = Match(
                            tournament_id=tournament.id,
                            team1_id=team1.id,
                            team2_id=team2.id,
                            round_number=round_number,
                            match_number=len(matches_created),
                            bracket_position='round_robin',
                            status=MatchStatus.SCHEDULED
                        )
                        db.session.add(match)
                        matches_created.add(match_key)
        
        tournament.bracket_data = bracket
        tournament.current_round = 1
        db.session.commit()
        
        return bracket
    
    @staticmethod
    def _generate_swiss_first_round(tournament):
        """Generate first round of Swiss system"""
        teams = tournament.registered_teams
        num_teams = len(teams)
        
        if num_teams < tournament.min_participants:
            raise ValueError(f"Need at least {tournament.min_participants} teams")
        
        # Calculate number of rounds (typically log2(n) rounded up)
        if not tournament.swiss_rounds:
            tournament.swiss_rounds = math.ceil(math.log2(num_teams))
        
        tournament.total_rounds = tournament.swiss_rounds
        
        # Shuffle teams for first round random pairing
        random.shuffle(teams)
        
        bracket = {
            'format': 'swiss',
            'total_rounds': tournament.swiss_rounds,
            'current_round': 1,
            'rounds': []
        }
        
        # Generate first round matches
        match_number = 0
        for i in range(0, num_teams - 1, 2):
            match = Match(
                tournament_id=tournament.id,
                team1_id=teams[i].id,
                team2_id=teams[i + 1].id,
                round_number=1,
                match_number=match_number,
                bracket_position='swiss',
                status=MatchStatus.SCHEDULED
            )
            db.session.add(match)
            match_number += 1
        
        # Handle bye if odd number of teams
        if num_teams % 2 == 1:
            bye_match = Match(
                tournament_id=tournament.id,
                team1_id=teams[-1].id,
                winner_id=teams[-1].id,
                round_number=1,
                match_number=match_number,
                bracket_position='swiss',
                status=MatchStatus.COMPLETED,
                is_bye=True
            )
            db.session.add(bye_match)
            teams[-1].points += 3  # Award points for bye
        
        tournament.bracket_data = bracket
        tournament.current_round = 1
        db.session.commit()
        
        return bracket
    
    @staticmethod
    def generate_swiss_next_round(tournament):
        """Generate next round of Swiss system based on current standings"""
        if tournament.format_type != TournamentFormat.SWISS:
            raise ValueError("Tournament is not Swiss format")
        
        current_round = tournament.current_round
        if current_round >= tournament.swiss_rounds:
            raise ValueError("All Swiss rounds completed")
        
        # Get teams sorted by points (Swiss standings)
        teams = tournament.registered_teams
        teams.sort(key=lambda t: (t.points, t.buchholz_score), reverse=True)

        # Track who has played whom
        played_against = {team.id: set() for team in teams}
        for match in tournament.matches.filter_by(status=MatchStatus.COMPLETED).all():
            if match.team1_id and match.team2_id:
                played_against[match.team1_id].add(match.team2_id)
                played_against[match.team2_id].add(match.team1_id)
        
        # Pair teams with similar records who haven't played each other
        paired = set()
        matches = []
        match_number = 0
        
        for i, team1 in enumerate(teams):
            if team1.id in paired:
                continue
            
            # Find best opponent (similar points, haven't played yet)
            for team2 in teams[i + 1:]:
                if team2.id not in paired and team2.id not in played_against[team1.id]:
                    match = Match(
                        tournament_id=tournament.id,
                        team1_id=team1.id,
                        team2_id=team2.id,
                        round_number=current_round + 1,
                        match_number=match_number,
                        bracket_position='swiss',
                        status=MatchStatus.SCHEDULED
                    )
                    db.session.add(match)
                    paired.add(team1.id)
                    paired.add(team2.id)
                    matches.append(match)
                    match_number += 1
                    break
        
        # Handle bye if someone unpaired
        unpaired = [t for t in teams if t.id not in paired]
        if unpaired:
            bye_team = unpaired[0]
            bye_match = Match(
                tournament_id=tournament.id,
                team1_id=bye_team.id,
                winner_id=bye_team.id,
                round_number=current_round + 1,
                match_number=match_number,
                bracket_position='swiss',
                status=MatchStatus.COMPLETED,
                is_bye=True
            )
            db.session.add(bye_match)
            bye_team.points += 3
        
        tournament.current_round += 1
        db.session.commit()
        
        return matches
    
    @staticmethod
    def _seed_teams(teams):
        """Assign seeding to teams based on their stats"""
        # Sort teams by wins, then win rate
        sorted_teams = sorted(teams, 
                            key=lambda t: (t.wins, t.win_rate), 
                            reverse=True)
        
        for i, team in enumerate(sorted_teams, start=1):
            team.seed = i
        
        db.session.commit()
    
    @staticmethod
    def advance_winners(tournament, round_number):
        """Advance winners from completed round to next round"""
        if tournament.format_type == TournamentFormat.SINGLE_ELIMINATION:
            return BracketGenerator._advance_single_elimination(tournament, round_number)
        elif tournament.format_type == TournamentFormat.DOUBLE_ELIMINATION:
            return BracketGenerator._advance_double_elimination(tournament, round_number)
        else:
            raise ValueError("Advancement only applies to elimination brackets")
    
    @staticmethod
    def _advance_single_elimination(tournament, round_number):
        """Advance winners in single elimination"""
        completed_matches = Match.query.filter_by(
            tournament_id=tournament.id,
            round_number=round_number,
            status=MatchStatus.COMPLETED
        ).order_by(Match.match_number).all()
        
        if not completed_matches:
            raise ValueError(f"No completed matches in round {round_number}")
        
        next_round_matches = Match.query.filter_by(
            tournament_id=tournament.id,
            round_number=round_number + 1
        ).order_by(Match.match_number).all()
        
        for i in range(0, len(completed_matches), 2):
            if i + 1 < len(completed_matches):
                winner1 = completed_matches[i].winner_id
                winner2 = completed_matches[i + 1].winner_id
                
                next_match_index = i // 2
                if next_match_index < len(next_round_matches):
                    next_match = next_round_matches[next_match_index]
                    next_match.team1_id = winner1
                    next_match.team2_id = winner2
        
        tournament.current_round += 1
        db.session.commit()
    
    @staticmethod
    def _advance_double_elimination(tournament, round_number):
        """Advance winners and losers in double elimination"""
        # Get completed matches from current round
        upper_matches = Match.query.filter_by(
            tournament_id=tournament.id,
            round_number=round_number,
            bracket_position='upper_bracket',
            status=MatchStatus.COMPLETED
        ).order_by(Match.match_number).all()
        
        lower_matches = Match.query.filter_by(
            tournament_id=tournament.id,
            round_number=round_number,
            bracket_position='lower_bracket',
            status=MatchStatus.COMPLETED
        ).order_by(Match.match_number).all()
        
        # Calculate next round numbers
        next_upper_round = round_number + 1
        next_lower_round = round_number + 1
        
        # Process upper bracket matches
        if upper_matches:
            # Get next round upper bracket matches
            next_upper_matches = Match.query.filter_by(
                tournament_id=tournament.id,
                round_number=next_upper_round,
                bracket_position='upper_bracket'
            ).order_by(Match.match_number).all()
            
            # Get next round lower bracket matches (for losers to drop into)
            next_lower_matches_for_losers = Match.query.filter_by(
                tournament_id=tournament.id,
                round_number=next_lower_round,
                bracket_position='lower_bracket'
            ).order_by(Match.match_number).all()
            
            # Process each upper bracket match
            for i, match in enumerate(upper_matches):
                winner_id = match.winner_id
                loser_id = match.team2_id if winner_id == match.team1_id else match.team1_id
                
                # Winner advances in upper bracket
                upper_match_index = i // 2
                if upper_match_index < len(next_upper_matches):
                    next_upper_match = next_upper_matches[upper_match_index]
                    
                    # Set winner to appropriate slot in next upper bracket match
                    if i % 2 == 0:
                        next_upper_match.team1_id = winner_id
                    else:
                        next_upper_match.team2_id = winner_id
                
                # Loser drops to lower bracket
                if loser_id and i < len(next_lower_matches_for_losers):
                    lower_match = next_lower_matches_for_losers[i]
                    
                    # Place loser in lower bracket
                    if not lower_match.team1_id:
                        lower_match.team1_id = loser_id
                    elif not lower_match.team2_id:
                        lower_match.team2_id = loser_id
        
        # Process lower bracket matches
        if lower_matches:
            # Get next round lower bracket matches
            next_lower_matches = Match.query.filter_by(
                tournament_id=tournament.id,
                round_number=next_lower_round,
                bracket_position='lower_bracket'
            ).order_by(Match.match_number).all()
            
            # Winners in lower bracket continue, losers are eliminated
            for i, match in enumerate(lower_matches):
                winner_id = match.winner_id
                # Loser is eliminated (no further action needed)
                
                # Winner advances in lower bracket
                lower_match_index = i // 2
                if lower_match_index < len(next_lower_matches):
                    next_lower_match = next_lower_matches[lower_match_index]
                    
                    if i % 2 == 0:
                        next_lower_match.team1_id = winner_id
                    else:
                        next_lower_match.team2_id = winner_id
        
        # Check if we need to set up grand finals
        upper_finals = Match.query.filter_by(
            tournament_id=tournament.id,
            bracket_position='upper_bracket',
            status=MatchStatus.COMPLETED
        ).order_by(Match.round_number.desc()).first()
        
        lower_finals = Match.query.filter_by(
            tournament_id=tournament.id,
            bracket_position='lower_bracket',
            status=MatchStatus.COMPLETED
        ).order_by(Match.round_number.desc()).first()
        
        if upper_finals and lower_finals and upper_finals.winner_id and lower_finals.winner_id:
            grand_finals = Match.query.filter_by(
                tournament_id=tournament.id,
                bracket_position='grand_finals'
            ).first()
            
            if grand_finals and not grand_finals.team1_id and not grand_finals.team2_id:
                grand_finals.team1_id = upper_finals.winner_id
                grand_finals.team2_id = lower_finals.winner_id
                grand_finals.status = MatchStatus.SCHEDULED
        
        tournament.current_round += 1
        db.session.commit()
    
    @staticmethod
    def determine_final_placements(tournament):
        """Determine final placements for all teams after tournament completion"""
        if tournament.format_type == TournamentFormat.SINGLE_ELIMINATION:
            BracketGenerator._single_elim_placements(tournament)
        elif tournament.format_type == TournamentFormat.DOUBLE_ELIMINATION:
            BracketGenerator._double_elim_placements(tournament)
        elif tournament.format_type in [TournamentFormat.ROUND_ROBIN, TournamentFormat.SWISS]:
            BracketGenerator._points_based_placements(tournament)
    
    @staticmethod
    def _single_elim_placements(tournament):
        """Calculate placements for single elimination"""
        finals = Match.query.filter_by(
            tournament_id=tournament.id,
            bracket_position='finals',
            status=MatchStatus.COMPLETED
        ).first()
        
        if finals and finals.winner_id:
            winner = Team.query.get(finals.winner_id)
            loser_id = finals.team2_id if finals.winner_id == finals.team1_id else finals.team1_id
            loser = Team.query.get(loser_id)
            
            if winner:
                winner.final_placement = 1
            if loser:
                loser.final_placement = 2
        
        semifinals = Match.query.filter_by(
            tournament_id=tournament.id,
            round_number=tournament.total_rounds - 1,
            status=MatchStatus.COMPLETED
        ).all()
        
        placement = 3
        for match in semifinals:
            loser_id = match.team2_id if match.winner_id == match.team1_id else match.team1_id
            if loser_id:
                loser = Team.query.get(loser_id)
                if loser and not loser.final_placement:
                    loser.final_placement = placement
                    placement += 1
        
        db.session.commit()
    
    @staticmethod
    def _double_elim_placements(tournament):
        """Calculate placements for double elimination"""
        grand_finals = Match.query.filter_by(
            tournament_id=tournament.id,
            bracket_position='grand_finals',
            status=MatchStatus.COMPLETED
        ).first()
        
        if grand_finals and grand_finals.winner_id:
            winner = Team.query.get(grand_finals.winner_id)
            loser_id = grand_finals.team2_id if grand_finals.winner_id == grand_finals.team1_id else grand_finals.team1_id
            loser = Team.query.get(loser_id)
            
            if winner:
                winner.final_placement = 1
            if loser:
                loser.final_placement = 2
        
        lower_finals = Match.query.filter_by(
            tournament_id=tournament.id,
            bracket_position='lower_bracket'
        ).order_by(Match.round_number.desc()).first()
        
        if lower_finals and lower_finals.status == MatchStatus.COMPLETED:
            loser_id = lower_finals.team2_id if lower_finals.winner_id == lower_finals.team1_id else lower_finals.team1_id
            if loser_id:
                loser = Team.query.get(loser_id)
                if loser:
                    loser.final_placement = 3
        
        placement = 4
        for round_num in range(tournament.total_rounds, 0, -1):
            round_matches = Match.query.filter_by(
                tournament_id=tournament.id,
                round_number=round_num,
                status=MatchStatus.COMPLETED
            ).all()
            
            eliminated_in_round = []
            for match in round_matches:
                if match.bracket_position == 'lower_bracket':
                    loser_id = match.team2_id if match.winner_id == match.team1_id else match.team1_id
                    if loser_id:
                        loser = Team.query.get(loser_id)
                        if loser and not loser.final_placement:
                            eliminated_in_round.append(loser)
            
            for team in eliminated_in_round:
                team.final_placement = placement
            
            if eliminated_in_round:
                placement += len(eliminated_in_round)
        
        db.session.commit()
    
    @staticmethod
    def _points_based_placements(tournament):
        """Calculate placements for round robin and swiss"""
        teams = Team.query.filter_by(
            tournament_id=tournament.id,
            is_disqualified=False
        ).order_by(
            db.desc(Team.points),
            db.desc(Team.buchholz_score),
            db.desc(Team.wins),
            Team.losses.asc()
        ).all()
        
        for placement, team in enumerate(teams, start=1):
            team.final_placement = placement
        
        db.session.commit()