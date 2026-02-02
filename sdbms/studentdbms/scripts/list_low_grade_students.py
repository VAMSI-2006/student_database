from app_fixed import create_app
from models import Student, Grade
from extensions import db

app = create_app()

def list_low_grade_students():
    with app.app_context():
        threshold = 50.0
        low_grades = db.session.query(Grade, Student).join(Student).filter(Grade.score < threshold).all()
        for grade, student in low_grades:
            print(f"Student: {student.name}, Score: {grade.score}, Parent Email: {student.parent_email}")

if __name__ == "__main__":
    list_low_grade_students()
