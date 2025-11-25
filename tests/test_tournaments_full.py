import pytest
import json
from app.models.user import UserRole
from app.models.tournament import TournamentStatus, TournamentFormat

@pytest.fixture(scope='module')
def auth_token(client, init_test_users):
    return client.post('/api/auth/login', json={
        'username': 'organizer1',
        'password': 'Organizer@1234'
    }).get_json()['access_token']

def test_create_tournament_success(client, auth_token):
    payload = {
        "name": "Full Test Tournament",
        "description": "A test tournament",
        "game_title": "Test Game",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 8,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z",
        "rules": "Sample rules",
        "prize_pool": 1000,
        "prize_currency": "USD",
        "visibility": "public"
    }

    response = client.post('/api/tournaments/', json=payload,
                           headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 201
    data = response.get_json()
    assert 'tournament' in data
    assert data['tournament']['name'] == "Full Test Tournament"

def test_create_tournament_missing_field(client, auth_token):
    payload = {
        "description": "Missing name field",
        "game_title": "Test Game",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 8,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z",
    }
    response = client.post('/api/tournaments/', json=payload,
                           headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'name is required' in data['error']

def test_get_tournament_list(client):
    response = client.get('/api/tournaments/')
    assert response.status_code == 200
    data = response.get_json()
    assert 'tournaments' in data
    assert isinstance(data['tournaments'], list)

def test_get_single_tournament(client, auth_token):
    # Create first to get ID
    payload = {
        "name": "Single Tournament",
        "game_title": "Test",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 4,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z"
    }
    post_resp = client.post('/api/tournaments/', json=payload,
                            headers={'Authorization': f'Bearer {auth_token}'})
    tid = post_resp.get_json()['tournament']['id']

    response = client.get(f'/api/tournaments/{tid}')
    assert response.status_code == 200
    data = response.get_json()
    assert data['tournament']['id'] == tid

def test_update_tournament(client, auth_token):
    # Create
    payload = {
        "name": "Update Test",
        "game_title": "Test",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 5,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z"
    }
    post_resp = client.post('/api/tournaments/', json=payload,
                            headers={'Authorization': f'Bearer {auth_token}'})
    tid = post_resp.get_json()['tournament']['id']

    update_payload = {
        "name": "Updated Name",
    }
    response = client.put(f'/api/tournaments/{tid}', json=update_payload,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['tournament']['name'] == "Updated Name"

def test_delete_tournament_permission(client, init_test_users, get_auth_token):
    organizer_token = get_auth_token('organizer1', 'Organizer@1234')
    # Create tournament as organizer
    payload = {
        "name": "Delete Test",
        "game_title": "Test",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 5,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z"
    }
    create_resp = client.post('/api/tournaments/', json=payload, headers={'Authorization': f'Bearer {organizer_token}'})
    tid = create_resp.get_json()['tournament']['id']

    # Organizer should succeed
    delete_resp = client.delete(f'/api/tournaments/{tid}', headers={'Authorization': f'Bearer {organizer_token}'})
    assert delete_resp.status_code == 200


import pytest
import json
from app.models.tournament import TournamentFormat

def test_create_tournament_success(client, get_auth_token):
    token = get_auth_token('organizer1', 'Organizer@1234')
    payload = {
        "name": "Full Test Tournament",
        "description": "A test tournament",
        "game_title": "Test Game",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 8,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z",
        "visibility": "public"
    }
    response = client.post('/api/tournaments/', json=payload,
                           headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 201
    data = response.get_json()
    assert 'tournament' in data
    assert data['tournament']['name'] == "Full Test Tournament"

def test_delete_tournament_permission(client, init_test_users, get_auth_token):
    token = get_auth_token('organizer1', 'Organizer@1234')
    payload = {
        "name": "Delete Test",
        "game_title": "Test",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 5,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z"
    }
    create_resp = client.post('/api/tournaments/', json=payload, headers={'Authorization': f'Bearer {token}'})
    tid = create_resp.get_json()['tournament']['id']

    delete_resp = client.delete(f'/api/tournaments/{tid}', headers={'Authorization': f'Bearer {token}'})
    assert delete_resp.status_code == 200

def test_register_and_unregister_team(client, get_auth_token, init_test_teams):
    token = get_auth_token('organizer1', 'Organizer@1234')
    tournament_resp = client.post('/api/tournaments/', json={
        "name": "RegTest",
        "game_title": "Test",
        "format_type": TournamentFormat.SINGLE_ELIMINATION.value,
        "max_participants": 10,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z"
    }, headers={'Authorization': f'Bearer {token}'})
    tid = tournament_resp.get_json()['tournament']['id']

    team_id = init_test_teams[0].id

    reg_resp = client.post(f'/api/tournaments/{tid}/register', json={'team_id': team_id},
                           headers={'Authorization': f'Bearer {token}'})
    assert reg_resp.status_code == 201

    unreg_resp = client.delete(f'/api/tournaments/{tid}/unregister',
                               headers={'Authorization': f'Bearer {token}'})
    assert unreg_resp.status_code == 200