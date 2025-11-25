from app import db
from datetime import datetime, timedelta
from enum import Enum
import json
import math
from sqlalchemy import or_, and_

class TournamentStatus(str, Enum):
    DRAFT = 'draft'
    UPCOMING = 'upcoming'
    REGISTRATION_OPEN = 'registration_open'
    REGISTRATION_CLOSED = 'registration_closed'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

class TournamentFormat(str, Enum):
    SINGLE_ELIMINATION = 'single_elimination'
    DOUBLE_ELIMINATION = 'double_elimination'
    ROUND_ROBIN = 'round_robin'
    SWISS = 'swiss'
    GROUP_STAGE = 'group_stage'

class TournamentVisibility(str, Enum):
    PUBLIC = 'public'
    PRIVATE = 'private'
    INVITE_ONLY = 'invite_only'

class Tournament(db.Model):
    __tablename__ = 'tournaments'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Basic Information
    name = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    game_title = db.Column(db.String(200), nullable=False, index=True)
    
    # Tournament Configuration
    format_type = db.Column(db.Enum(TournamentFormat), nullable=False)
    status = db.Column(db.Enum(TournamentStatus), default=TournamentStatus.DRAFT, 
                      nullable=False, index=True)
    visibility = db.Column(db.Enum(TournamentVisibility), 
                          default=TournamentVisibility.PUBLIC, nullable=False)
    
    # Participants
    max_participants = db.Column(db.Integer, nullable=False)
    min_participants = db.Column(db.Integer, nullable=False, default=4)
    current_participants = db.Column(db.Integer, default=0)
    team_size = db.Column(db.Integer, default=1)  # 1 for solo, >1 for team
    
    # Prize Information
    prize_pool = db.Column(db.Numeric(10, 2))
    prize_currency = db.Column(db.String(10), default='USD')
    prize_distribution = db.Column(db.JSON)  # {1: 50, 2: 30, 3: 20} - placement: percentage
    
    # Schedule
    registration_start = db.Column(db.DateTime, nullable=False)
    registration_end = db.Column(db.DateTime, nullable=False)
    tournament_start = db.Column(db.DateTime, nullable=False)
    tournament_end = db.Column(db.DateTime)
    
    # Rules and Settings
    rules = db.Column(db.Text)
    match_duration = db.Column(db.Integer)  # in minutes
    check_in_required = db.Column(db.Boolean, default=False)
    check_in_duration = db.Column(db.Integer, default=15)  # minutes before match
    
    # Timezone support
    timezone = db.Column(db.String(50), default='UTC')
    
    # Bracket Information
    bracket_data = db.Column(db.JSON)  # Store bracket structure
    current_round = db.Column(db.Integer, default=0)
    total_rounds = db.Column(db.Integer)
    
    # Swiss System Specific
    swiss_rounds = db.Column(db.Integer)  # Number of swiss rounds
    
    # Organizer
    organizer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    matches = db.relationship('Match', backref='tournament', lazy='dynamic', 
                            cascade='all, delete-orphan')
    participants = db.relationship('TournamentParticipant', backref='tournament', 
                                 lazy='dynamic', cascade='all, delete-orphan')
    announcements = db.relationship('Announcement', backref='tournament', 
                                  lazy='dynamic', cascade='all, delete-orphan')
    
    # Registration properties
    @property
    def is_registration_open(self):
        """Check if registration is currently open"""
        now = datetime.utcnow()
        return (self.status == TournamentStatus.REGISTRATION_OPEN and
                self.registration_start <= now <= self.registration_end)
    
    @property
    def is_full(self):
        """Check if tournament is at capacity"""
        return self.current_participants >= self.max_participants
    
    @property
    def can_generate_bracket(self):
        """Check if bracket can be generated"""
        return (self.status == TournamentStatus.REGISTRATION_CLOSED and
                self.current_participants >= self.min_participants and
                not self.has_bracket)
    
    @property
    def has_bracket(self):
        """Check if bracket has been generated"""
        return self.bracket_data is not None and len(self.bracket_data) > 0
    
    @property
    def is_active(self):
        """Check if tournament is currently active"""
        return self.status in [TournamentStatus.IN_PROGRESS, 
                              TournamentStatus.REGISTRATION_OPEN]
    
    @property
    def can_register(self):
        """Check if new registrations are allowed"""
        return (self.is_registration_open and
                not self.is_full and
                self.status == TournamentStatus.REGISTRATION_OPEN)
    
    @property
    def registered_teams(self):
        """Get all registered teams"""
        from app.models.team import Team
        participants = TournamentParticipant.query.filter_by(tournament_id=self.id).all()
        teams = []
        for p in participants:
            team = Team.query.get(p.team_id)
            if team and not getattr(team, 'is_disqualified', False):
                teams.append(team)
        return teams
    
    # Tournament management methods
    def update_participant_count(self):
        """Update the current participant count"""
        self.current_participants = TournamentParticipant.query.filter_by(
            tournament_id=self.id
        ).count()
        db.session.commit()
    
    def start_registration(self):
        """Open tournament registration"""
        if self.status != TournamentStatus.UPCOMING:
            raise ValueError("Can only open registration for upcoming tournaments")
        self.status = TournamentStatus.REGISTRATION_OPEN
        db.session.commit()
    
    def close_registration(self):
        """Close tournament registration"""
        if self.status != TournamentStatus.REGISTRATION_OPEN:
            raise ValueError("Registration is not currently open")
        if self.current_participants < self.min_participants:
            raise ValueError(f"Minimum {self.min_participants} participants required")
        self.status = TournamentStatus.REGISTRATION_CLOSED
        db.session.commit()
    
    def start_tournament(self):
        """Start the tournament"""
        if self.status != TournamentStatus.REGISTRATION_CLOSED:
            raise ValueError("Cannot start tournament before closing registration")
        if not self.has_bracket:
            raise ValueError("Cannot start tournament without a bracket")
        self.status = TournamentStatus.IN_PROGRESS
        db.session.commit()
    
    def complete_tournament(self, winner_id=None):
        """Mark tournament as completed"""
        if self.status != TournamentStatus.IN_PROGRESS:
            raise ValueError("Can only complete tournaments that are in progress")
        self.status = TournamentStatus.COMPLETED
        self.tournament_end = datetime.utcnow()
        
        # Update winner stats
        if winner_id:
            from app.models.team import Team
            winner_team = Team.query.get(winner_id)
            if winner_team:
                winner_team.tournaments_won += 1
        
        db.session.commit()
    
    def cancel_tournament(self, reason=None):
        """Cancel the tournament"""
        if self.status in [TournamentStatus.COMPLETED, TournamentStatus.CANCELLED]:
            raise ValueError("Cannot cancel completed or already cancelled tournaments")
        
        self.status = TournamentStatus.CANCELLED
        
        # Create cancellation announcement if reason provided
        if reason:
            from app.models.notification import Announcement
            announcement = Announcement(
                title=f"Tournament Cancelled: {self.name}",
                content=f"This tournament has been cancelled. Reason: {reason}",
                author_id=self.organizer_id,
                tournament_id=self.id
            )
            db.session.add(announcement)
        
        db.session.commit()
    
    # Registration methods
    def register_team(self, team_id, seed=None):
        """Register a team for this tournament"""
        from app.models.team import Team
        
        # Check if registration is open
        if not self.can_register:
            raise ValueError("Registration is not open")
        
        # Check if already registered
        existing = TournamentParticipant.query.filter_by(
            tournament_id=self.id,
            team_id=team_id
        ).first()
        if existing:
            raise ValueError("Team is already registered")
        
        # Check team exists
        team = Team.query.get(team_id)
        if not team:
            raise ValueError("Team not found")
        
        # Validate team size if applicable
        if self.team_size > 1:
            member_count = len(team.members.all()) + 1  # +1 for captain
            if member_count < self.team_size:
                raise ValueError(f"Team must have at least {self.team_size} members")
        
        # Create participant record
        participant = TournamentParticipant(
            tournament_id=self.id,
            team_id=team_id,
            seed=seed,
            is_checked_in=False
        )
        
        db.session.add(participant)
        self.update_participant_count()
        
        return participant
    
    def unregister_team(self, team_id):
        """Unregister a team from this tournament"""
        if self.status not in [TournamentStatus.REGISTRATION_OPEN, 
                              TournamentStatus.REGISTRATION_CLOSED]:
            raise ValueError("Cannot unregister after tournament has started")
        
        participant = TournamentParticipant.query.filter_by(
            tournament_id=self.id,
            team_id=team_id
        ).first()
        
        if not participant:
            raise ValueError("Team is not registered")
        
        db.session.delete(participant)
        self.update_participant_count()
        db.session.commit()
    
    # Bracket generation methods
    def generate_bracket(self):
        """Generate tournament bracket based on format"""
        if not self.can_generate_bracket:
            raise ValueError("Cannot generate bracket at this time")
        
        teams = self.registered_teams
        if len(teams) < self.min_participants:
            raise ValueError(f"Need at least {self.min_participants} teams to generate bracket")
        
        if self.format_type == TournamentFormat.SINGLE_ELIMINATION:
            self.bracket_data = self._generate_single_elimination_bracket(teams)
        elif self.format_type == TournamentFormat.DOUBLE_ELIMINATION:
            self.bracket_data = self._generate_double_elimination_bracket(teams)
        elif self.format_type == TournamentFormat.ROUND_ROBIN:
            self.bracket_data = self._generate_round_robin_bracket(teams)
        elif self.format_type == TournamentFormat.SWISS:
            self.bracket_data = self._generate_swiss_bracket(teams)
        else:
            raise ValueError(f"Unsupported tournament format: {self.format_type}")
        
        # Calculate total rounds
        if self.format_type in [TournamentFormat.SINGLE_ELIMINATION, 
                               TournamentFormat.DOUBLE_ELIMINATION]:
            self.total_rounds = int(math.log2(len(teams)))
        elif self.format_type == TournamentFormat.SWISS:
            self.total_rounds = self.swiss_rounds or min(5, len(teams) - 1)
        
        db.session.commit()
        return self.bracket_data
    
    def _generate_single_elimination_bracket(self, teams):
        """Generate single elimination bracket"""
        # Sort teams by seed if available
        teams_sorted = sorted(teams, key=lambda t: getattr(t, 'seed', 999))
        
        bracket = {
            'format': 'single_elimination',
            'rounds': [],
            'total_teams': len(teams_sorted)
        }
        
        current_round = []
        for i in range(0, len(teams_sorted), 2):
            match = {
                'id': f'r1m{i//2 + 1}',
                'round': 1,
                'match': i//2 + 1,
                'team1': teams_sorted[i].id if i < len(teams_sorted) else None,
                'team2': teams_sorted[i+1].id if i+1 < len(teams_sorted) else None,
                'winner': None,
                'status': 'pending'
            }
            current_round.append(match)
        
        bracket['rounds'].append(current_round)
        return bracket
    
    def _generate_double_elimination_bracket(self, teams):
        """Generate double elimination bracket"""
        teams_sorted = sorted(teams, key=lambda t: getattr(t, 'seed', 999))
        
        bracket = {
            'format': 'double_elimination',
            'upper_bracket': [],
            'lower_bracket': [],
            'grand_final': None,
            'total_teams': len(teams_sorted)
        }
        
        # Generate upper bracket (similar to single elimination)
        upper_round = []
        for i in range(0, len(teams_sorted), 2):
            match = {
                'id': f'ub_r1m{i//2 + 1}',
                'round': 1,
                'match': i//2 + 1,
                'bracket': 'upper',
                'team1': teams_sorted[i].id if i < len(teams_sorted) else None,
                'team2': teams_sorted[i+1].id if i+1 < len(teams_sorted) else None,
                'winner': None,
                'status': 'pending'
            }
            upper_round.append(match)
        
        bracket['upper_bracket'].append(upper_round)
        return bracket
    
    def _generate_round_robin_bracket(self, teams):
        """Generate round robin bracket"""
        bracket = {
            'format': 'round_robin',
            'rounds': [],
            'total_teams': len(teams),
            'matches_per_team': len(teams) - 1
        }
        
        # Generate all matches
        match_id = 1
        for round_num in range(len(teams) - 1):
            round_matches = []
            for i in range(len(teams) // 2):
                team1_idx = i
                team2_idx = len(teams) - 1 - i
                
                if team1_idx < len(teams) and team2_idx < len(teams):
                    match = {
                        'id': f'rr_r{round_num + 1}m{match_id}',
                        'round': round_num + 1,
                        'match': match_id,
                        'team1': teams[team1_idx].id,
                        'team2': teams[team2_idx].id,
                        'winner': None,
                        'status': 'pending'
                    }
                    round_matches.append(match)
                    match_id += 1
            
            bracket['rounds'].append(round_matches)
        
        return bracket
    
    def _generate_swiss_bracket(self, teams):
        """Generate Swiss system bracket"""
        bracket = {
            'format': 'swiss',
            'rounds': [],
            'total_teams': len(teams),
            'total_rounds': self.swiss_rounds or min(5, len(teams) - 1)
        }
        
        # Initialize first round pairings (random or seeded)
        round_matches = []
        teams_sorted = sorted(teams, key=lambda t: getattr(t, 'seed', 999))
        
        for i in range(0, len(teams_sorted), 2):
            if i + 1 < len(teams_sorted):
                match = {
                    'id': f'swiss_r1m{i//2 + 1}',
                    'round': 1,
                    'match': i//2 + 1,
                    'team1': teams_sorted[i].id,
                    'team2': teams_sorted[i+1].id,
                    'winner': None,
                    'status': 'pending'
                }
                round_matches.append(match)
        
        bracket['rounds'].append(round_matches)
        return bracket
    
    def to_dict(self, include_bracket=False, include_sensitive=False):
        """Convert tournament to dictionary"""
        try:
            # Build organizer dict safely
            organizer_dict = None
            if self.organizer:
                try:
                    organizer_dict = self.organizer.to_dict()
                except:
                    organizer_dict = {
                        'id': self.organizer.id,
                        'username': self.organizer.username,
                        'full_name': getattr(self.organizer, 'full_name', 'Unknown'),
                        'role': str(self.organizer.role) if hasattr(self.organizer, 'role') else None
                    }
            
            data = {
                'id': self.id,
                'name': self.name,
                'description': self.description,
                'game_title': self.game_title,
                'format_type': self.format_type.value if self.format_type else None,
                'status': self.status.value if self.status else None,
                'visibility': self.visibility.value if self.visibility else None,
                'max_participants': self.max_participants,
                'min_participants': self.min_participants,
                'current_participants': self.current_participants,
                'team_size': self.team_size,
                'prize_pool': float(self.prize_pool) if self.prize_pool else None,
                'prize_currency': self.prize_currency,
                'prize_distribution': self.prize_distribution,
                'registration_start': self.registration_start.isoformat() if self.registration_start else None,
                'registration_end': self.registration_end.isoformat() if self.registration_end else None,
                'tournament_start': self.tournament_start.isoformat() if self.tournament_start else None,
                'tournament_end': self.tournament_end.isoformat() if self.tournament_end else None,
                'timezone': self.timezone,
                'rules': self.rules,
                'match_duration': self.match_duration,
                'check_in_required': self.check_in_required,
                'current_round': self.current_round,
                'total_rounds': self.total_rounds,
                'swiss_rounds': self.swiss_rounds,
                'organizer': organizer_dict,
                'is_registration_open': self.is_registration_open,
                'is_full': self.is_full,
                'can_generate_bracket': self.can_generate_bracket,
                'has_bracket': self.has_bracket,
                'is_active': self.is_active,
                'created_at': self.created_at.isoformat() if self.created_at else None,
                'updated_at': self.updated_at.isoformat() if self.updated_at else None
            }
            
            if include_bracket and self.bracket_data:
                data['bracket_data'] = self.bracket_data
            
            if include_sensitive:
                data.update({
                    'check_in_duration': self.check_in_duration
                })
            
            return data
            
        except Exception as e:
            print(f"Error in Tournament.to_dict(): {str(e)}")
            raise
    
    def __repr__(self):
        return f'<Tournament {self.name}>'

class TournamentParticipant(db.Model):
    """Association table for tournament participants"""
    __tablename__ = 'tournament_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    seed = db.Column(db.Integer)  # Team seeding
    is_checked_in = db.Column(db.Boolean, default=False)
    checked_in_at = db.Column(db.DateTime)
    
    # Relationships
    team = db.relationship('Team', backref='tournament_participations')
    
    def to_dict(self, include_team=False):
        data = {
            'id': self.id,
            'tournament_id': self.tournament_id,
            'team_id': self.team_id,
            'registered_at': self.registered_at.isoformat(),
            'seed': self.seed,
            'is_checked_in': self.is_checked_in,
            'checked_in_at': self.checked_in_at.isoformat() if self.checked_in_at else None
        }
        
        if include_team and self.team:
            data['team'] = self.team.to_dict(include_members=False)
        
        return data
    
    def __repr__(self):
        return f'<TournamentParticipant tournament={self.tournament_id} team={self.team_id}>'