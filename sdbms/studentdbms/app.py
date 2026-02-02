from flask import Flask, Blueprint, render_template, request, redirect, url_for, flash, session, abort
import os
from dotenv import load_dotenv
from flask_migrate import Migrate
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, date
from flask_mail import Message
from functools import wraps
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail
from flask_wtf.csrf import CSRFProtect
from flask_login import LoginManager, UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
mail = Mail()
csrf = CSRFProtect()
login_manager = LoginManager()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='attendant')  # New role field: 'admin' or 'attendant'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    @property
    def password(self):
        raise AttributeError('password is not a readable attribute')

    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return str(self.id)

    def is_active(self):
        return True

    def is_authenticated(self):
        return True

    def is_anonymous(self):
        return False
        
class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False, default='Male')  # Added gender field
    parent_email = db.Column(db.String(100), nullable=False)
    class_ = db.Column(db.String(10), nullable=True)  # Stores class like 10-A, 11-B etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    VALID_CLASSES = ['10-A', '10-B', '10-C', '11-A', '11-B', '11-C']
    
    @property
    def display_id(self):
        """Returns sequential position based on creation date"""
        students = Student.query.order_by(Student.created_at).all()
        return students.index(self) + 1
        
class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    student = db.relationship('Student', backref=db.backref('attendance_records', cascade='all, delete-orphan'))
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Boolean, default=False)  # False=Absent, True=Present
    notified = db.Column(db.Boolean, default=False)
    
class Grade(db.Model):
    __tablename__ = 'grades'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    student = db.relationship('Student', backref=db.backref('grades', cascade='all, delete-orphan'))
    subject = db.Column(db.String(50), nullable=False)
    score = db.Column(db.Float, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

def create_app():
    load_dotenv()
    app = Flask(__name__)
    
    # Configuration
    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY') or 'dev-secret-key',
        SQLALCHEMY_DATABASE_URI='sqlite:///' + os.path.join(
            os.path.abspath(os.path.dirname(__file__)), 'studentdb.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        WTF_CSRF_ENABLED=True,
        MAIL_SERVER='smtp.gmail.com',
        MAIL_PORT=587,
        MAIL_USE_TLS=True,
        MAIL_USERNAME='student29system@gmail.com',
        MAIL_PASSWORD='pwhf uvls rupz yybm',
        MAIL_DEFAULT_SENDER='Ujwal'
    )

    # Initialize extensions
    db.init_app(app)
    migrate = Migrate(app, db)
    mail.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'

    return app

app = create_app()

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

main_bp = Blueprint('main', __name__)

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session:
                abort(403)
            if session['user_role'] != role:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@main_bp.route('/select_role', methods=['GET', 'POST'])
def select_role():
    if request.method == 'POST':
        selected_role = request.form.get('role')
        if selected_role not in ['admin', 'attendant']:
            flash('Invalid role selected')
            return render_template('select_role.html')
        session['pre_login_role'] = selected_role
        return redirect(url_for('main.login'))
    return render_template('select_role.html')

@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'attendant')
        
        if not username or not password:
            flash('Username and password are required')
            return render_template('register.html')
        
        if role not in ['admin', 'attendant']:
            flash('Invalid role selected')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return render_template('register.html')
        
        new_user = User(username=username)
        new_user.password = password
        new_user.role = role
        db.session.add(new_user)
        db.session.commit()
        flash('User registered successfully. Please login.')
        return redirect(url_for('main.login'))
    
    return render_template('register.html')

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Username and password are required')
            return render_template('login.html')
            
        user = User.query.filter(db.func.lower(User.username) == username.lower()).first()
        
        if not user:
            flash('Username not found')
            return render_template('login.html')
            
        if user.verify_password(password):
            pre_login_role = session.get('pre_login_role')
            if pre_login_role and pre_login_role != user.role:
                flash('Selected role does not match user role')
                return render_template('login.html')
            login_user(user)
            user.last_login = datetime.utcnow()
            db.session.commit()
            # Store user role in session
            session['user_role'] = user.role
            if user.role == 'admin':
                return redirect(url_for('main.dashboard'))
            elif user.role == 'attendant':
                return redirect(url_for('main.attendance'))
            else:
                flash('User role not recognized')
                return render_template('login.html')
        else:
            flash('Incorrect password')
            
    return render_template('login.html')
            
@main_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully', 'success')
    return redirect(url_for('main.select_role'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    student_count = Student.query.count()
    return render_template('minimal_dashboard.html', student_count=student_count)

@main_bp.route('/students', methods=['GET'])
@login_required
def students():
    search_query = request.args.get('search', '').strip()
    if search_query:
        # Search by ID (exact match) or name/parent_email (partial matches)
        students = Student.query.filter(
            db.or_(
                Student.id == int(search_query) if search_query.isdigit() else None,
                Student.name.ilike(f'%{search_query}%'),
                Student.parent_email.ilike(f'%{search_query}%')
            )
        ).order_by(Student.id.asc()).all()
    else:
        students = Student.query.order_by(Student.id.asc()).all()
    return render_template('students.html', students=students, search_query=search_query)
        
@main_bp.route('/add_student', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        try:
            new_student = Student(
                id=int(request.form['id']),
                name=request.form['name'],
                dob=datetime.strptime(request.form['dob'], '%Y-%m-%d').date(),
                gender=request.form['gender'],
                parent_email=request.form['parent_email'],
                class_=request.form.get('class', '')
            )
            db.session.add(new_student)
            db.session.commit()
            flash('Student added successfully', 'success')
            return redirect(url_for('main.students'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding student: {str(e)}', 'error')
    return render_template('add_student.html')
    
@main_bp.route('/edit_student/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_student(id):
    student = Student.query.get_or_404(id)
    classes = ["10-A", "10-B", "10-C", "11-A", "11-B", "11-C", "12-A", "12-B", "12-C"]  # Add all classes here
    if request.method == 'POST':
        try:
            # Validate form data first
            if not all(field in request.form for field in ['id', 'name', 'dob', 'gender', 'parent_email']):
                flash('All fields are required', 'error')
                return render_template('edit_student.html', student=student, classes=classes)
                
            # Update student data including ID
            new_id = int(request.form['id'])
            if new_id != student.id:
                # Check if new ID already exists
                if Student.query.filter(Student.id == new_id).first():
                    flash('Student ID already exists', 'error')
                    return render_template('edit_student.html', student=student, classes=classes)
                student.id = new_id
            
            student.name = request.form['name'].strip()
            student.dob = datetime.strptime(request.form['dob'], '%Y-%m-%d').date()
            student.gender = request.form['gender']
            student.parent_email = request.form['parent_email'].strip()
            student.class_ = request.form.get('class', '')
            # Verify changes before committing
            if not student.name or not student.parent_email:
                flash('Name and parent email cannot be empty', 'error')
                return render_template('edit_student.html', student=student, classes=classes)
                
            db.session.commit()
            
            # Send notification email on student edit
            try:
                msg = Message(
                    subject=f"Student Record Updated: {student.name}",
                    recipients=[student.parent_email],
                    body=f"""The record for your child {student.name} has been updated.
Please contact the school if you have any questions."""
                )
                mail.send(msg)
            except Exception as e:
                print(f"Failed to send email notification on student edit: {str(e)}")
            
            flash('Student updated successfully', 'success')
            return redirect(url_for('main.students'))
        except ValueError:
            db.session.rollback()
            flash('Invalid date format. Please use YYYY-MM-DD', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating student: {str(e)}', 'error')
    return render_template('edit_student.html', student=student, classes=classes)

@main_bp.route('/attendance')
@login_required
def attendance():
    date_str = request.args.get('date')
    if date_str:
        try:
            filter_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            attendance_records = db.session.query(Attendance, Student).join(Student).filter(Attendance.date == filter_date).order_by(Attendance.date.desc()).all()
        except ValueError:
            flash('Invalid date format. Showing all records.', 'error')
            attendance_records = db.session.query(Attendance, Student).join(Student).order_by(Attendance.date.desc()).all()
    else:
        attendance_records = db.session.query(Attendance, Student).join(Student).order_by(Attendance.date.desc()).all()
    return render_template('attendance.html', attendance=attendance_records, selected_date=date_str)

@main_bp.route('/mark_attendance', methods=['GET', 'POST'])
@login_required
def mark_attendance():
    if request.method == 'POST':
        try:
            attendance_date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
            students = Student.query.order_by(Student.name).all()
            for student in students:
                status_key = f'status_{student.id}'
                if status_key in request.form:
                    status = request.form[status_key]
                    attendance_record = Attendance(
                        student_id=student.id,
                        date=attendance_date,
                        status=(status == 'present')
                    )
                    db.session.add(attendance_record)
                    # Send notification if absent
                    if status == 'absent':
                        try:
                            msg = Message(
                                subject=f"Absence Notification for {student.name}",
                                recipients=[student.parent_email],
                                body=f"""Your child {student.name} was marked absent on:
Date: {attendance_date}
Please contact the school if this is unexpected."""
                            )
                            mail.send(msg)
                        except Exception as e:
                            print(f"Failed to send email: {str(e)}")
            db.session.commit()
            flash('Attendance marked successfully', 'success')
            return redirect(url_for('main.attendance'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error marking attendance: {str(e)}', 'error')
    
    students = Student.query.order_by(Student.name).all()
    return render_template('mark_attendance.html', students=students)

@main_bp.route('/grades')
@login_required
def grades():
    subject_filter = request.args.get('subject', '').strip()
    query = db.session.query(Grade, Student).join(Student)
    if subject_filter:
        query = query.filter(Grade.subject == subject_filter)
    grades = query.order_by(Grade.subject).all()
    # Get distinct subjects for filter dropdown
    subjects = db.session.query(Grade.subject).distinct().all()
    subjects = [s[0] for s in subjects if s[0]]
    return render_template('grades.html', grades=grades, subjects=subjects, selected_subject=subject_filter)

@main_bp.route('/send_low_grade_notifications', methods=['POST'])
@login_required
def send_low_grade_notifications():
    print("send_low_grade_notifications route triggered")
    threshold = 50.0
    low_grades = db.session.query(Grade, Student).join(Student).filter(Grade.score < threshold).all()
    if not low_grades:
        flash('No students with low grades found.', 'info')
        return redirect(url_for('main.grades'))
    errors = []
    for grade, student in low_grades:
        try:
            print(f"Sending email to {student.parent_email} for student {student.name} with score {grade.score}")
            msg = Message(
                subject=f"Low Grade Alert for {student.name}",
                recipients=[student.parent_email],
                body=f"Dear Parent,\n\nYour child {student.name} has scored {grade.score} in {grade.subject}, which is below the acceptable threshold.\nPlease contact the school for further details.\n\nRegards,\nSchool Administration"
            )
            mail.send(msg)
            print(f"Email sent to {student.parent_email}")
        except Exception as e:
            error_msg = f"Failed to send email to {student.parent_email}: {str(e)}"
            print(error_msg)
            errors.append(error_msg)
    if errors:
        flash('Some notifications failed to send: ' + '; '.join(errors), 'error')
    else:
        flash('Notifications sent successfully to parents of students with low grades.', 'success')
    return redirect(url_for('main.grades'))

@main_bp.route('/add_grade', methods=['GET', 'POST'])
@login_required
def add_grade():
    if request.method == 'POST':
        try:
            new_grade = Grade(
                student_id=request.form['student_id'],
                subject=request.form['subject'],
                score=float(request.form['score'])
            )
            db.session.add(new_grade)
            db.session.commit()
            flash('Grade added successfully', 'success')
            return redirect(url_for('main.grades'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding grade: {str(e)}', 'error')
    
    students = Student.query.order_by(Student.name).all()
    return render_template('add_grade.html', students=students)

@main_bp.route('/edit_grade/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_grade(id):
    grade = Grade.query.get_or_404(id)
    if request.method == 'POST':
        try:
            grade.student_id = request.form['student_id']
            grade.subject = request.form['subject']
            grade.score = float(request.form['score'])
            db.session.commit()
            flash('Grade updated successfully', 'success')
            return redirect(url_for('main.grades'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating grade: {str(e)}', 'error')
    
    students = Student.query.order_by(Student.name).all()
    return render_template('edit_grade.html', 
                        grade=grade,
                        students=students)

@main_bp.route('/delete_grade/<int:id>', methods=['POST'])
@login_required
def delete_grade(id):
    grade = Grade.query.get_or_404(id)
    db.session.delete(grade)
    db.session.commit()
    flash('Grade deleted successfully', 'success')
    return redirect(url_for('main.grades'))

@main_bp.route('/delete_student/<int:id>', methods=['POST'])
@login_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted successfully', 'success')
    return redirect(url_for('main.students'))

@main_bp.route('/edit_attendance/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_attendance(id):
    attendance = Attendance.query.get_or_404(id)
    if request.method == 'POST':
        try:
            student = Student.query.get(attendance.student_id)
            status = 'Present' if request.form['status'] == 'present' else 'Absent'
            attendance.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
            attendance.status = status == 'Present'
            db.session.commit()
            
            # Send notification to parent only if changed to absent
            was_present = attendance.status
            is_absent = status == 'Absent'
            if is_absent and not was_present:
                try:
                    msg = Message(
                        subject=f"Absence Notification for {student.name}",
                        recipients=[student.parent_email],
                        body=f"""Your child {student.name} was marked absent on:
Date: {request.form['date']}
Please contact the school if this is unexpected."""
                    )
                    mail.send(msg)
                except Exception as e:
                    print(f"Failed to send email: {str(e)}")
                
            flash('Attendance updated successfully', 'success')
            return redirect(url_for('main.attendance'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating attendance: {str(e)}', 'error')
    
    students = Student.query.order_by(Student.name).all()
    return render_template('edit_attendance.html', 
                        attendance=attendance,
                        students=students)

@main_bp.route('/delete_attendance/<int:id>', methods=['POST'])
@login_required
def delete_attendance(id):
    attendance = Attendance.query.get_or_404(id)
    db.session.delete(attendance)
    db.session.commit()
    flash('Attendance record deleted successfully', 'success')
    return redirect(url_for('main.attendance'))
        
@main_bp.route('/')
def home():
    return redirect(url_for('main.select_role'))
    
app.register_blueprint(main_bp)

if __name__ == '__main__':
    app.run(debug=True, port=5005, host='0.0.0.0')
