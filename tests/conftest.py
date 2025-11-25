import pytest
import sys
import os
from app import create_app, db

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture(scope='module')
def app():
    app = create_app()
    app.config['TESTING'] = True
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture(scope='module')
def client(app):
    return app.test_client()

@pytest.fixture(scope='module')
def init_test_users(app):
    from app.models.user import User, UserRole

    organizer = User(
        username='organizer1',
        email='org1@example.com',
        first_name='Organizer',
        last_name='One',
        role=UserRole.ORGANIZER
    )
    organizer.set_password('Organizer@1234')

    db.session.add(organizer)
    db.session.commit()

    return {'organizer': organizer}

@pytest.fixture(scope='module')
def init_test_teams(app, init_test_users):
    from app.models.team import Team
    organizer = init_test_users['organizer']

    team = Team(name="Test Team", captain_id=organizer.id)
    db.session.add(team)
    db.session.commit()
    return [team]

@pytest.fixture
def get_auth_token(client):
    def _get_token(username, password):
        response = client.post('/api/auth/login', json={
            'username': username,
            'password': password
        })
        assert response.status_code == 200
        return response.get_json()['access_token']
    return _get_token