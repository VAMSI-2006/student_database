from extensions import db
from models import User
from werkzeug.security import generate_password_hash
from app_fixed import create_app

app = create_app()

def create_users():
    with app.app_context():
        # Check if users already exist
        user1 = User.query.filter_by(username='Ujwal').first()
        if not user1:
            user1 = User(
                username='Ujwal',
                password_hash=generate_password_hash('2946'),
                role='admin'
            )
            db.session.add(user1)
        
        user2 = User.query.filter_by(username='UKVM').first()
        if not user2:
            user2 = User(
                username='UKVM',
                password_hash=generate_password_hash('501'),
                role='attendant'
            )
            db.session.add(user2)
        
        db.session.commit()
        print("Two users created or already exist.")

if __name__ == "__main__":
    create_users()
