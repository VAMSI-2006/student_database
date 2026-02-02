from app_fixed import create_app
from models import User

app = create_app()

def print_user_roles():
    with app.app_context():
        users = User.query.all()
        for user in users:
            print(f"Username: {user.username}, Role: {user.role}")

if __name__ == "__main__":
    print_user_roles()
