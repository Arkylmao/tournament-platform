from app import db
from datetime import datetime
from enum import Enum


class NotificationType(Enum):
    TEAM_INVITATION = "team_invitation"
    MATCH_SCHEDULED = "match_scheduled"
    MATCH_RESULT = "match_result"
    TOURNAMENT_UPDATE = "tournament_update"
    SYSTEM_ANNOUNCEMENT = "system_announcement"


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type = db.Column(db.Enum(NotificationType), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    
    # Optional references
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=True)
    match_id = db.Column(db.Integer, db.ForeignKey('matches.id'), nullable=True)
    
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('notifications', lazy='dynamic'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type.value,
            'title': self.title,
            'message': self.message,
            'tournament_id': self.tournament_id,
            'team_id': self.team_id,
            'match_id': self.match_id,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat()
        }
    
    def mark_read(self):
        self.is_read = True
        db.session.commit()


class Announcement(db.Model):
    __tablename__ = 'announcements'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    
    # Who created it
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Scope: site-wide or tournament-specific
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=True)
    is_pinned = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    author = db.relationship('User', backref='announcements')
    tournament = db.relationship('Tournament', backref='announcements')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'author': {
                'id': self.author.id,
                'username': self.author.username,
                'full_name': self.author.full_name
            },
            'tournament_id': self.tournament_id,
            'is_pinned': self.is_pinned,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }