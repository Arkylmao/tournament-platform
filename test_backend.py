#!/usr/bin/env python3
"""
Backend Testing Script
Automates user registration, tournament creation, team registration, and bracket generation
"""

import requests
import json
from datetime import datetime, timedelta
import sys

# Configuration
BASE_URL = "http://localhost:5001/api"

def register_user(username, email, password, first_name, last_name, role="player"):
    """Register a new user"""
    try:
        url = f"{BASE_URL}/auth/register"
        data = {
            "username": username,
            "email": email,
            "password": password,
            "first_name": first_name,
            "last_name": last_name,
            "role": role
        }
        response = requests.post(url, json=data)
        if response.status_code == 201:
            result = response.json()
            print(f"✅ Registered user: {username}")
            return result
        else:
            print(f"⚠️  User {username} might already exist, trying to use existing...")
            return {"user": {"username": username}}
    except Exception as e:
        print(f"❌ Error registering {username}: {str(e)}")
        return None

def login_user(username, password):
    """Login and get access token"""
    try:
        url = f"{BASE_URL}/auth/login"
        data = {"username": username, "password": password}
        response = requests.post(url, json=data)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Logged in as {username}")
            return result
        else:
            print(f"❌ Login failed for {username}: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ Error logging in {username}: {str(e)}")
        return None

def create_tournament(name, game_title, format_type, max_participants, min_participants, token):
    """Create a tournament"""
    try:
        url = f"{BASE_URL}/tournaments/"
        headers = {"Authorization": f"Bearer {token}"}
        
        # Set dates relative to today
        now = datetime.now()
        data = {
            "name": name,
            "game_title": game_title,
            "format_type": format_type,
            "max_participants": max_participants,
            "min_participants": min_participants,
            "registration_start": (now - timedelta(days=1)).isoformat(),
            "registration_end": (now + timedelta(days=7)).isoformat(),
            "tournament_start": (now + timedelta(days=8)).isoformat()
        }
        
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 201:
            result = response.json()
            print(f"✅ Created tournament: {name} (ID: {result['tournament']['id']})")
            return result['tournament']
        else:
            print(f"❌ Failed to create tournament: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ Error creating tournament: {str(e)}")
        return None

def create_team(name, tag, tournament_id, token):
    """Create a team for a tournament"""
    try:
        url = f"{BASE_URL}/teams/"
        headers = {"Authorization": f"Bearer {token}"}
        data = {
            "name": name,
            "tag": tag,
            "tournament_id": tournament_id
        }
        
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 201:
            result = response.json()
            print(f"✅ Created team: {name}")
            return result['team']
        else:
            print(f"⚠️  Failed to create team {name}: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ Error creating team {name}: {str(e)}")
        return None

def generate_bracket(tournament_id, token):
    """Generate tournament bracket"""
    try:
        url = f"{BASE_URL}/tournaments/{tournament_id}/generate-bracket"
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.post(url, headers=headers)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Generated bracket for tournament {tournament_id}")
            return result
        else:
            print(f"❌ Failed to generate bracket: {response.text[:300]}")
            return None
    except Exception as e:
        print(f"❌ Error generating bracket: {str(e)}")
        return None

def get_bracket(tournament_id):
    """Get tournament bracket"""
    try:
        url = f"{BASE_URL}/tournaments/{tournament_id}/bracket"
        response = requests.get(url)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Retrieved bracket (has {len(result.get('matches', []))} matches)")
            return result
        else:
            print(f"❌ Failed to get bracket: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ Error getting bracket: {str(e)}")
        return None

def main():
    print("=" * 60)
    print("🚀 Backend Testing Script")
    print("=" * 60)
    
    # Test connection
    print("\n🔌 Testing connection to backend...")
    try:
        response = requests.get(f"{BASE_URL}/tournaments/")
        print(f"✅ Backend is running (status: {response.status_code})")
    except Exception as e:
        print(f"❌ Cannot connect to backend: {str(e)}")
        print(f"   Make sure Flask is running on {BASE_URL}")
        sys.exit(1)
    
    # 1. Register organizer
    print("\n📝 Step 1: Register Organizer")
    organizer = register_user(
        username="test_organizer",
        email="test_organizer@test.com",
        password="Password123",
        first_name="Test",
        last_name="Organizer",
        role="organizer"
    )
    
    # 2. Login as organizer
    print("\n🔐 Step 2: Login as Organizer")
    login_result = login_user("test_organizer", "Password123")
    
    if not login_result:
        print("❌ Failed at organizer login. Exiting.")
        sys.exit(1)
    
    organizer_token = login_result['access_token']
    print(f"   Token: {organizer_token[:50]}...")
    
    # 3. Create tournament
    print("\n🏆 Step 3: Create Tournament")
    tournament = create_tournament(
        name="Automated Test Tournament",
        game_title="Valorant",
        format_type="single_elimination",
        max_participants=16,
        min_participants=4,
        token=organizer_token
    )
    
    if not tournament:
        print("❌ Failed at tournament creation. Exiting.")
        sys.exit(1)
    
    tournament_id = tournament['id']
    
    # 4. Register multiple players and create teams
    print(f"\n👥 Step 4: Register 8 Players and Create Teams")
    teams_created = 0
    
    for i in range(1, 9):
        # Register player
        player = register_user(
            username=f"test_player{i}",
            email=f"test_player{i}@test.com",
            password="Password123",
            first_name=f"Player",
            last_name=f"{i}",
            role="player"
        )
        
        # Login as player
        player_login = login_user(f"test_player{i}", "Password123")
        if not player_login:
            print(f"   ⚠️  Skipping team creation for player {i}")
            continue
            
        player_token = player_login['access_token']
        
        # Create team
        team = create_team(
            name=f"Test Team {i}",
            tag=f"TT{i}",
            tournament_id=tournament_id,
            token=player_token
        )
        
        if team:
            teams_created += 1
    
    print(f"\n   📊 Total teams created: {teams_created}")
    
    # 5. Generate bracket
    print(f"\n🎲 Step 5: Generate Bracket")
    print(f"   Using organizer token: {organizer_token[:50]}...")
    
    bracket_result = generate_bracket(tournament_id, organizer_token)
    
    # 6. Get and display bracket
    if bracket_result:
        print(f"\n📊 Step 6: Retrieve Bracket")
        bracket = get_bracket(tournament_id)
        
        if bracket and 'matches' in bracket:
            print(f"\n📋 Bracket Summary:")
            print(f"   Total Matches: {len(bracket['matches'])}")
            for idx, match in enumerate(bracket['matches'][:5], 1):
                team1 = match.get('team1_name', 'TBD')
                team2 = match.get('team2_name', 'TBD')
                status = match.get('status', 'pending')
                print(f"   {idx}. Round {match.get('round_number')} - Match {match.get('match_number')}: {team1} vs {team2} ({status})")
    
    print("\n" + "=" * 60)
    print("✅ Testing Complete!")
    print("=" * 60)
    print(f"\n💡 Tournament ID: {tournament_id}")
    print(f"💡 Organizer Token: {organizer_token[:50]}...")
    print(f"\n🔗 View tournament: {BASE_URL}/tournaments/{tournament_id}")
    print(f"🔗 View bracket: {BASE_URL}/tournaments/{tournament_id}/bracket")
    print("\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Script interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
