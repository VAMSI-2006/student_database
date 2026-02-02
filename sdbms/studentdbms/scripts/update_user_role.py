from app_fixed import create_app
from models import User
from extensions import db

app = create_app()

def update_user_role(username, new_role):
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        if user:
            user.role = new_role
            db.session.commit()
            print(f"Updated role of {username} to {new_role}")
        else:
            print(f"User {username} not found")

if __name__ == "__main__":
    update_user_role('UKVM', 'attendant')
