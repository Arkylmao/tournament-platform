from app import socketio, db
from flask_socketio import emit, join_room, leave_room
from app.models.match import Match
from app.models.tournament import Tournament

@socketio.on('join_tournament')
def on_join(data):
    """
    Client joins a tournament room for live updates
    data: { "tournament_id": int }
    """
    room = f"tournament_{data['tournament_id']}"
    join_room(room)
    emit('joined', {'message': f'Joined room {room}'})

@socketio.on('leave_tournament')
def on_leave(data):
    room = f"tournament_{data['tournament_id']}"
    leave_room(room)
    emit('left', {'message': f'Left room {room}'})

def broadcast_match_update(match_id):
    """Broadcast updated match to all clients in tournament room"""
    match = Match.query.get(match_id)
    if match:
        room = f"tournament_{match.tournament_id}"
        emit('match_update', match.to_dict(), room=room)

def broadcast_tournament_update(tournament_id):
    """Broadcast updated tournament state (e.g., bracket or status)"""
    tournament = Tournament.query.get(tournament_id)
    if tournament:
        room = f"tournament_{tournament_id}"
        emit('tournament_update', tournament.to_dict(include_bracket=True), room=room)