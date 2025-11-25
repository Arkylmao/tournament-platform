from app import db
from app.models.notification import Notification, NotificationType
from app.models.user import User


class NotificationService:
    
    @staticmethod
    def create_notification(user_id, notification_type, title, message, 
                          tournament_id=None, team_id=None, match_id=None):
        """Create a new notification for a user"""
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            tournament_id=tournament_id,
            team_id=team_id,
            match_id=match_id
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    @staticmethod
    def notify_team_invitation(invited_user_id, team_name, invited_by_name, team_id):
        """Notify user of team invitation"""
        return NotificationService.create_notification(
            user_id=invited_user_id,
            notification_type=NotificationType.TEAM_INVITATION,
            title=f"Team Invitation from {team_name}",
            message=f"{invited_by_name} invited you to join {team_name}",
            team_id=team_id
        )
    
    @staticmethod
    def notify_match_scheduled(team_id, match_details, tournament_name, match_id):
        """Notify all team members of scheduled match"""
        from app.models.team import Team
        team = Team.query.get(team_id)
        if not team:
            return
        
        for member in team.members:
            NotificationService.create_notification(
                user_id=member.id,
                notification_type=NotificationType.MATCH_SCHEDULED,
                title=f"Match Scheduled - {tournament_name}",
                message=match_details,
                match_id=match_id
            )
    
    @staticmethod
    def notify_match_result(team_id, result_message, tournament_name, match_id):
        """Notify team members of match result"""
        from app.models.team import Team
        team = Team.query.get(team_id)
        if not team:
            return
        
        for member in team.members:
            NotificationService.create_notification(
                user_id=member.id,
                notification_type=NotificationType.MATCH_RESULT,
                title=f"Match Result - {tournament_name}",
                message=result_message,
                match_id=match_id
            )
    
    @staticmethod
    def notify_tournament_update(tournament_id, title, message):
        """Notify all tournament participants of an update"""
        from app.models.tournament import Tournament
        tournament = Tournament.query.get(tournament_id)
        if not tournament:
            return
        
        # Get all teams in tournament
        for team in tournament.teams:
            for member in team.members:
                NotificationService.create_notification(
                    user_id=member.id,
                    notification_type=NotificationType.TOURNAMENT_UPDATE,
                    title=title,
                    message=message,
                    tournament_id=tournament_id
                )
    
    @staticmethod
    def broadcast_announcement(title, message):
        """Send notification to all active users"""
        users = User.query.filter_by(is_active=True).all()
        for user in users:
            NotificationService.create_notification(
                user_id=user.id,
                notification_type=NotificationType.SYSTEM_ANNOUNCEMENT,
                title=title,
                message=message
            )