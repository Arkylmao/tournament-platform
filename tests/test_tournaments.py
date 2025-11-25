import json

def test_create_tournament(client, get_auth_token, init_test_users):
    token = get_auth_token('organizer1', 'Organizer@1234')

    payload = {
        "name": "Test Tournament",
        "description": "Testing tournament creation",
        "game_title": "Test Game",
        "format_type": "single_elimination",
        "max_participants": 8,
        "min_participants": 2,
        "registration_start": "2025-11-01T00:00:00Z",
        "registration_end": "2025-11-05T00:00:00Z",
        "tournament_start": "2025-11-06T00:00:00Z",
        "rules": "Test rules here",
        "prize_pool": 500,
        "prize_currency": "USD",
        "visibility": "public"
    }

    response = client.post(
        "/api/tournaments/",
        data=json.dumps(payload),
        content_type="application/json",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201, f"Unexpected status {response.status_code}"

    data = response.get_json()
    assert "tournament" in data
    assert data["tournament"]["name"] == payload["name"]