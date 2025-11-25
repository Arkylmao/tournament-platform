import requests
import json

# Configuration
BASE_URL = "http://localhost:5001/api"  # Fixed port to 5001
EMAIL_1 = "user1@example.com"
PASSWORD_1 = "password123"
USERNAME_1 = "user1"
EMAIL_2 = "user2@example.com"
PASSWORD_2 = "password123"
USERNAME_2 = "user2"

# Color codes
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def print_result(name, status, details=""):
    symbol = f"{GREEN}✓{RESET}" if status else f"{RED}✗{RESET}"
    print(f"{symbol} {name}")
    if details:
        print(f"  {YELLOW}{details}{RESET}")

def register_user(email, password, username):
    """Register a user with username"""
    try:
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json={
                "email": email,
                "password": password,
                "username": username,
                "first_name": "Test",
                "last_name": "User"
            }
        )
        return response.status_code == 201, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def login_user(username, password):
    """Login and get token"""
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={"username": username, "password": password}
        )
        if response.status_code == 200:
            data = response.json()
            return True, data.get('access_token'), data.get('user')
        return False, None, None
    except Exception as e:
        return False, None, None

def get_headers(token):
    """Get authorization headers"""
    return {"Authorization": f"Bearer {token}"}

def create_team(token, tournament_id=1):
    """Create a team"""
    try:
        response = requests.post(
            f"{BASE_URL}/teams",
            headers=get_headers(token),
            json={
                "name": "Test Team",
                "tag": "TEST",
                "tournament_id": tournament_id
            }
        )
        return response.status_code == 201, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def get_teams(token):
    """Get all teams"""
    try:
        response = requests.get(
            f"{BASE_URL}/teams",
            headers=get_headers(token)
        )
        return response.status_code == 200, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def send_invitation(token, team_id, username):
    """Send team invitation"""
    try:
        response = requests.post(
            f"{BASE_URL}/teams/{team_id}/invite",
            headers=get_headers(token),
            json={
                "username": username,
                "message": "Join our team!"
            }
        )
        return response.status_code == 201, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def get_invitations(token):
    """Get pending invitations"""
    try:
        response = requests.get(
            f"{BASE_URL}/teams/invitations",
            headers=get_headers(token)
        )
        return response.status_code == 200, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def accept_invitation(token, invitation_id):
    """Accept invitation"""
    try:
        response = requests.post(
            f"{BASE_URL}/teams/invitations/{invitation_id}/accept",
            headers=get_headers(token)
        )
        return response.status_code == 200, response.json()
    except Exception as e:
        return False, {"error": str(e)}

def run_tests():
    """Run all tests"""
    print(f"\n{YELLOW}E-Sports Team API Tests{RESET}")
    print(f"{YELLOW}Port: 5001{RESET}\n")
    
    # Register users
    print(f"{YELLOW}=== REGISTRATION ==={RESET}")
    success, resp = register_user(EMAIL_1, PASSWORD_1, USERNAME_1)
    print_result("Register User 1", success, f"Username: {USERNAME_1}")
    
    success, resp = register_user(EMAIL_2, PASSWORD_2, USERNAME_2)
    print_result("Register User 2", success, f"Username: {USERNAME_2}")
    
    # Login users
    print(f"\n{YELLOW}=== LOGIN ==={RESET}")
    success, token1, user1 = login_user(USERNAME_1, PASSWORD_1)
    print_result("Login User 1", success, f"ID: {user1['id'] if user1 else 'N/A'}")
    
    success, token2, user2 = login_user(USERNAME_2, PASSWORD_2)
    print_result("Login User 2", success, f"ID: {user2['id'] if user2 else 'N/A'}")
    
    if not (token1 and token2):
        print(f"\n{RED}Login failed. Cannot continue.{RESET}")
        return
    
    # Team operations
    print(f"\n{YELLOW}=== TEAM CREATION ==={RESET}")
    success, resp = create_team(token1, tournament_id='12')
    print_result("Create Team", success)
    
    if not success:
        print(f"{RED}Failed: {resp}{RESET}")
        return
    
    team_id = resp['team']['id']
    team_members = resp['team'].get('member_count', 0)
    print_result("Team Members After Creation", True, f"Members: {team_members}")
    
    # Get teams
    success, resp = get_teams(token1)
    print_result("Get All Teams", success, f"Total teams: {len(resp.get('teams', []))}")
    
    # Send invitation
    print(f"\n{YELLOW}=== INVITATION ==={RESET}")
    success, resp = send_invitation(token1, team_id, USERNAME_2)
    print_result("Send Invitation", success)
    
    if not success:
        print(f"{RED}Failed: {resp}{RESET}")
        return
    
    invitation_id = resp['invitation']['id']
    
    # User 2 checks invitations
    success, resp = get_invitations(token2)
    print_result("Get Invitations", success, f"Pending: {len(resp.get('invitations', []))}")
    
    # Accept invitation
    success, resp = accept_invitation(token2, invitation_id)
    print_result("Accept Invitation", success)
    
    # Verify team member count increased
    print(f"\n{YELLOW}=== VERIFICATION ==={RESET}")
    success, resp = get_teams(token1)
    if success:
        team = next((t for t in resp['teams'] if t['id'] == team_id), None)
        if team:
            final_members = team.get('member_count', 0)
            expected = 2
            status = final_members == expected
            print_result("Final Member Count", status, f"Expected: {expected}, Got: {final_members}")
    
    print(f"\n{GREEN}All tests completed!{RESET}\n")

if __name__ == "__main__":
    run_tests()