from app import db
from datetime import datetime
from enum import Enum
from app.models.team import Team

class MatchStatus(str, Enum):
    SCHEDULED = 'scheduled'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    DISPUTED = 'disputed'
    CANCELLED = 'cancelled'

class Match(db.Model):
    __tablename__ = 'matches'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Tournament Association
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=False, index=True)
    
    # Teams
    team1_id = db.Column(db.Integer, db.ForeignKey('teams.id'), index=True)
    team2_id = db.Column(db.Integer, db.ForeignKey('teams.id'), index=True)
    winner_id = db.Column(db.Integer, db.ForeignKey('teams.id'))
    
    # Match Details
    round_number = db.Column(db.Integer, nullable=False, index=True)
    match_number = db.Column(db.Integer, nullable=False)  # Position in the round
    bracket_position = db.Column(db.String(50))  # e.g., "upper_bracket", "lower_bracket", "finals"
    
    # Scores
    team1_score = db.Column(db.Integer, default=0)
    team2_score = db.Column(db.Integer, default=0)
    
    # Status and Schedule
    status = db.Column(db.Enum(MatchStatus), default=MatchStatus.SCHEDULED, nullable=False, index=True)
    scheduled_time = db.Column(db.DateTime)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    # Check-in
    team1_checked_in = db.Column(db.Boolean, default=False)
    team2_checked_in = db.Column(db.Boolean, default=False)
    
    # Match Settings
    best_of = db.Column(db.Integer, default=1)  # Best of 1, 3, 5, etc.
    
    # Additional Information
    notes = db.Column(db.Text)
    stream_url = db.Column(db.String(500))
    
    # For swiss system
    is_bye = db.Column(db.Boolean, default=False)  # If one team gets a bye
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def is_ready_to_start(self):
        """Check if match is ready to start"""
        # Get tournament
        from app.models.tournament import Tournament
        tournament = Tournament.query.get(self.tournament_id) if self.tournament_id else None
        
        if not tournament:
            return False
        
        # If check-in not required, just need both teams
        if not tournament.check_in_required:
            return self.team1_id is not None and self.team2_id is not None
        
        # If check-in required, both teams must be checked in
        if self.team1 and self.team2:
            return self.team1.is_checked_in and self.team2.is_checked_in
        
        return False

    @property
    def is_completed(self):
        """Check if match is completed"""
        return self.status == MatchStatus.COMPLETED
    
    def start_match(self):
        """Start the match"""
        if self.status != MatchStatus.SCHEDULED:
            raise ValueError("Can only start scheduled matches")
        if not self.is_ready_to_start:
            raise ValueError("Both teams must check in before starting")
        
        self.status = MatchStatus.IN_PROGRESS
        self.started_at = datetime.utcnow()
        db.session.commit()
    
    def report_score(self, team1_score, team2_score):
        """Report match score"""
        if self.status == MatchStatus.COMPLETED:
            raise ValueError("Match is already completed")
        
        self.team1_score = team1_score
        self.team2_score = team2_score
        
        # Determine winner
        if team1_score > team2_score:
            self.winner_id = self.team1_id
        elif team2_score > team1_score:
            self.winner_id = self.team2_id
        
        db.session.commit()
    
    def complete_match(self):
        """Mark match as completed"""
        if self.status == MatchStatus.COMPLETED:
            raise ValueError("Match is already completed")
        if not self.winner_id and not self.is_bye:
            raise ValueError("Winner must be determined before completing match")
        
        self.status = MatchStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        
        # Update team stats
        if self.winner_id:
            winner = Team.query.get(self.winner_id)
            loser_id = self.team2_id if self.winner_id == self.team1_id else self.team1_id
            loser = Team.query.get(loser_id)
            
            if winner:
                winner.update_stats_after_match(won=True)
            if loser:
                loser.update_stats_after_match(won=False)
        
        db.session.commit()
    
    def dispute(self, notes):
        """Mark match as disputed"""
        self.status = MatchStatus.DISPUTED
        self.notes = notes
        db.session.commit()
    
    def to_dict(self):
        """Convert match to dictionary"""
        return {
            'id': self.id,
            'tournament_id': self.tournament_id,
            'team1': self.team1.to_dict(include_members=False) if self.team1 else None,
            'team2': self.team2.to_dict(include_members=False) if self.team2 else None,
            'winner': self.winner.to_dict(include_members=False) if self.winner else None,
            'round_number': self.round_number,
            'match_number': self.match_number,
            'bracket_position': self.bracket_position,
            'team1_score': self.team1_score,
            'team2_score': self.team2_score,
            'status': self.status.value,
            'scheduled_time': self.scheduled_time.isoformat() if self.scheduled_time else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'team1_checked_in': self.team1_checked_in,
            'team2_checked_in': self.team2_checked_in,
            'is_ready_to_start': self.is_ready_to_start,
            'is_bye': self.is_bye,
            'stream_url': self.stream_url,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<Match {self.id}: Round {self.round_number}>'