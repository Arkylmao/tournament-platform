from app import db
from datetime import datetime
from .associations import team_members  # Import only the association table


class Team(db.Model):
    __tablename__ = 'teams'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    tag = db.Column(db.String(20))  # Team tag/abbreviation
    
    # Tournament Association
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=False, index=True)
    
    # Captain
    captain_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Team Stats
    seed = db.Column(db.Integer)  # Seeding position
    wins = db.Column(db.Integer, default=0)
    losses = db.Column(db.Integer, default=0)
    points = db.Column(db.Integer, default=0)  # For swiss/round robin
    buchholz_score = db.Column(db.Float, default=0.0)  # Tiebreaker for swiss
    
    # Status
    is_checked_in = db.Column(db.Boolean, default=False)
    is_disqualified = db.Column(db.Boolean, default=False)
    disqualification_reason = db.Column(db.Text)
    
    # Placement
    final_placement = db.Column(db.Integer)
    
    # Stats
    tournaments_won = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    members = db.relationship(
        'User',
        secondary=team_members,
        backref=db.backref('teams', lazy='dynamic'),
        lazy='dynamic'
    )
    matches_as_team1 = db.relationship('Match', foreign_keys='Match.team1_id', backref='team1', lazy='dynamic')
    matches_as_team2 = db.relationship('Match', foreign_keys='Match.team2_id', backref='team2', lazy='dynamic')
    won_matches = db.relationship('Match', foreign_keys='Match.winner_id', backref='winner', lazy='dynamic')
    invitations = db.relationship('TeamInvitation', backref='team', lazy='dynamic', cascade='all, delete-orphan')
    
    @property
    def match_count(self):
        """Total matches played"""
        return self.wins + self.losses
    
    @property
    def win_rate(self):
        """Calculate win rate percentage"""
        if self.match_count == 0:
            return 0.0
        return round((self.wins / self.match_count) * 100, 2)
    
    @property
    def all_members(self):
        """Get all team members including captain"""
        return [self.captain] + self.members.all()

    def is_member(self, user_id):
        """Check if user is a team member"""
        return user_id == self.captain_id or any(m.id == user_id for m in self.members)
    
    def add_member(self, user):
        """Add a member to the team"""
        if not self.is_member(user.id):
            self.members.append(user)
            db.session.commit()
    
    def remove_member(self, user):
        """Remove a member from the team"""
        if user in self.members:
            self.members.remove(user)
            db.session.commit()
    
    def update_stats_after_match(self, won):
        """Update team stats after a match"""
        if won:
            self.wins += 1
            self.points += 3  # Standard points for a win
        else:
            self.losses += 1
        db.session.commit()
    
    def check_in(self):
        """Check in the team for the tournament"""
        self.is_checked_in = True
        db.session.commit()
    
    def disqualify(self, reason):
        """Disqualify the team"""
        self.is_disqualified = True
        self.disqualification_reason = reason
        db.session.commit()
    
    def to_dict(self, include_members=True):
        """Convert team to dictionary"""
        data = {
            'id': self.id,
            'name': self.name,
            'tag': self.tag,
            'tournament_id': self.tournament_id,
            'captain': self.captain.to_dict() if self.captain else None,
            'seed': self.seed,
            'wins': self.wins,
            'losses': self.losses,
            'points': self.points,
            'win_rate': self.win_rate,
            'is_checked_in': self.is_checked_in,
            'is_disqualified': self.is_disqualified,
            'final_placement': self.final_placement,
            'created_at': self.created_at.isoformat()
        }
        
        if include_members:
            data['members'] = [m.to_dict() for m in self.members.all()]
            data['member_count'] = len(data['members']) + 1  # +1 for captain
        
        return data
    
    def __repr__(self):
        return f'<Team {self.name}>'

class TeamInvitation(db.Model):
    __tablename__ = 'team_invitations'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False, index=True)
    invited_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    invited_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    status = db.Column(db.String(20), default='pending')  # pending, accepted, declined, expired
    message = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    responded_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    
    def accept(self):
        """Accept the invitation."""
        from app.models.user import User
        if self.status != 'pending':
            raise ValueError("Only pending invitations can be accepted.")
        
        user = User.query.get(self.invited_user_id)
        team = Team.query.get(self.team_id)
        
        if user and team:
            team.add_member(user)
            self.status = 'accepted'
            self.responded_at = datetime.utcnow()
            db.session.commit()
    
    def decline(self):
        """Decline the invitation."""
        if self.status != 'pending':
            raise ValueError("Only pending invitations can be declined.")
        self.status = 'declined'
        self.responded_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Return a JSON-like dict representation."""
        from app.models.user import User
        inviter = User.query.get(self.invited_by_id)
        return {
            'id': self.id,
            'team': self.team.to_dict(include_members=False),
            'invited_user_id': self.invited_user_id,
            'invited_by': inviter.to_dict() if inviter else None,
            'status': self.status,
            'message': self.message,
            'created_at': self.created_at.isoformat(),
            'responded_at': self.responded_at.isoformat() if self.responded_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
        }