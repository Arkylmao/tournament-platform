from app import create_app, db, socketio
from flask_migrate import Migrate
from app.models import User, Tournament, Team, Match, TeamInvitation
import logging
import os

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Use 'development' by default, switch to 'production' if needed
config_name = os.environ.get('FLASK_ENV', 'development')
logger.info(f"Starting Flask app with config: {config_name}")

app = create_app(config_name)
migrate = Migrate(app, db)

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Tournament': Tournament,
        'Team': Team,
        'Match': Match,
        'TeamInvitation': TeamInvitation
    }

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {str(e)}")
    
    # Run with socketio
    socketio.run(app, debug=True, host='0.0.0.0', port=5001, allow_unsafe_werkzeug=True)