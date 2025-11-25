
from app import create_app, db
from app.models.user import User
from werkzeug.security import generate_password_hash

app = create_app('development')

with app.app_context():
    # Clear existing users (optional)
    # db.session.query(User).delete()
    
    # Create test users
    users = [
        {
            'username': 'player1',
            'email': 'player1@example.com',
            'password': 'Player@1234',
            'first_name': 'Player',
            'last_name': 'One'
        },
        {
            'username': 'player2',
            'email': 'player2@example.com',
            'password': 'Player@1234',
            'first_name': 'Player',
            'last_name': 'Two'
        },
        {
            'username': 'organizer1',
            'email': 'organizer1@example.com',
            'password': 'Organizer@1234',
            'first_name': 'Organizer',
            'last_name': 'One',
            'role': 'organizer'
        },
        {
            'username': 'admin1',
            'email': 'admin1@example.com',
            'password': 'Admin@1234',
            'first_name': 'Admin',
            'last_name': 'One',
            'role': 'admin'
        }
    ]
    
    for user_data in users:
        # Check if user exists
        existing = User.query.filter_by(username=user_data['username']).first()
        if existing:
            print(f"User {user_data['username']} already exists")
            continue
        
        user = User(
            username=user_data['username'],
            email=user_data['email'],
            password_hash=generate_password_hash(user_data['password']),
            first_name=user_data['first_name'],
            last_name=user_data['last_name'],
            role=user_data.get('role', 'player')
        )
        
        db.session.add(user)
        print(f"Created user: {user_data['username']}")
    
    db.session.commit()
    print("\nAll test users created successfully!")
