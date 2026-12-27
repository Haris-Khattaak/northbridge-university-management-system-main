from datetime import datetime, date, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


def score_to_grade(score):
    """Convert numeric score (0-100) to (letter_grade, grade_points)."""
    if score is None:
        return None, None
    s = float(score)
    if s >= 93:
        return "A", 4.0
    if s >= 90:
        return "A-", 3.7
    if s >= 87:
        return "B+", 3.3
    if s >= 83:
        return "B", 3.0
    if s >= 80:
        return "B-", 2.7
    if s >= 77:
        return "C+", 2.3
    if s >= 73:
        return "C", 2.0
    if s >= 70:
        return "C-", 1.7
    if s >= 67:
        return "D+", 1.3
    if s >= 60:
        return "D", 1.0
    return "F", 0.0


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # student, faculty, admin
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    student_profile = db.relationship("StudentProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    faculty_profile = db.relationship("FacultyProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    notices = db.relationship("Notice", backref="author", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def initials(self):
        parts = self.full_name.strip().split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.full_name[:2].upper()


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    building = db.Column(db.String(80), default="Main Academic Hall")

    courses = db.relationship("Course", backref="department", lazy="dynamic")
    students = db.relationship("StudentProfile", backref="department", lazy="dynamic")
    faculty_members = db.relationship("FacultyProfile", backref="department", lazy="dynamic")


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    student_number = db.Column(db.String(24), unique=True, nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    program = db.Column(db.String(100), nullable=False, default="B.S. Computer Science")
    academic_year = db.Column(db.Integer, nullable=False, default=1)
    admission_date = db.Column(db.Date, default=date.today, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Active")  # Active, On Leave, Graduated
    phone = db.Column(db.String(30), default="")
    address = db.Column(db.String(200), default="")

    enrollments = db.relationship("Enrollment", backref="student", lazy="dynamic", cascade="all, delete-orphan")
    invoices = db.relationship("FeeInvoice", backref="student", lazy="dynamic", cascade="all, delete-orphan")
    attendances = db.relationship("Attendance", backref="student", lazy="dynamic", cascade="all, delete-orphan")

    def calculate_gpa(self):
        graded = [e for e in self.enrollments if e.grade_points is not None]
        if not graded:
            return 0.0
        total_points = sum(e.grade_points * e.course.credits for e in graded)
        total_credits = sum(e.course.credits for e in graded)
        return round(total_points / total_credits, 2) if total_credits else 0.0

    def active_credits(self, semester="Fall 2026"):
        return sum(
            e.course.credits
            for e in self.enrollments
            if e.status == "Enrolled" and e.course.semester == semester
        )

    def total_balance_due(self):
        return round(sum(inv.balance_due for inv in self.invoices if inv.balance_due > 0), 2)

    def attendance_rate(self):
        records = self.attendances.all()
        if not records:
            return 100.0
        present_like = sum(1 for r in records if r.status in ("Present", "Late"))
        return round((present_like / len(records)) * 100, 1)


class FacultyProfile(db.Model):
    __tablename__ = "faculty_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    employee_number = db.Column(db.String(24), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    title = db.Column(db.String(60), nullable=False, default="Assistant Professor")
    office = db.Column(db.String(60), default="Faculty Wing 204")

    courses = db.relationship("Course", backref="instructor", lazy="dynamic")


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(16), unique=True, nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey("faculty_profiles.id"), nullable=True)
    credits = db.Column(db.Integer, nullable=False, default=3)
    semester = db.Column(db.String(30), nullable=False, default="Fall 2026")
    schedule = db.Column(db.String(80), nullable=False, default="Mon/Wed 10:00 - 11:30")
    room = db.Column(db.String(40), nullable=False, default="Hall B-201")
    capacity = db.Column(db.Integer, nullable=False, default=40)
    is_open = db.Column(db.Boolean, default=True, nullable=False)

    enrollments = db.relationship("Enrollment", backref="course", lazy="dynamic", cascade="all, delete-orphan")
    attendances = db.relationship("Attendance", backref="course", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def enrolled_count(self):
        return self.enrollments.filter_by(status="Enrolled").count()

    @property
    def seats_remaining(self):
        return max(0, self.capacity - self.enrolled_count)


class Enrollment(db.Model):
    __tablename__ = "enrollments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Enrolled")  # Enrolled, Completed, Dropped
    midterm_score = db.Column(db.Float, nullable=True)
    final_score = db.Column(db.Float, nullable=True)
    total_score = db.Column(db.Float, nullable=True)
    letter_grade = db.Column(db.String(4), nullable=True)
    grade_points = db.Column(db.Float, nullable=True)
    enrolled_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("student_id", "course_id", name="uq_student_course"),
    )

    def update_scores(self, midterm=None, final=None, total=None):
        if midterm is not None:
            self.midterm_score = midterm
        if final is not None:
            self.final_score = final
        if total is not None:
            self.total_score = round(float(total), 1)
        elif self.midterm_score is not None and self.final_score is not None:
            self.total_score = round(0.4 * self.midterm_score + 0.6 * self.final_score, 1)

        if self.total_score is not None:
            letter, pts = score_to_grade(self.total_score)
            self.letter_grade = letter
            self.grade_points = pts


class Attendance(db.Model):
    __tablename__ = "attendances"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    session_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(16), nullable=False, default="Present")  # Present, Absent, Late
    remarks = db.Column(db.String(120), default="")

    __table_args__ = (
        db.UniqueConstraint("student_id", "course_id", "session_date", name="uq_attendance_session"),
    )


class FeeInvoice(db.Model):
    __tablename__ = "fee_invoices"

    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)
    semester = db.Column(db.String(30), nullable=False, default="Fall 2026")
    category = db.Column(db.String(40), nullable=False, default="Tuition Fee")  # Tuition Fee, Lab Fee, Hostel, Library
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending")  # Pending, Partial, Paid
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    payments = db.relationship("FeePayment", backref="invoice", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def amount_paid(self):
        return round(sum(p.amount for p in self.payments), 2)

    @property
    def balance_due(self):
        return round(max(0.0, self.amount - self.amount_paid), 2)

    def refresh_status(self):
        paid = self.amount_paid
        if paid >= self.amount:
            self.status = "Paid"
        elif paid > 0:
            self.status = "Partial"
        else:
            self.status = "Pending"


class FeePayment(db.Model):
    __tablename__ = "fee_payments"

    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("fee_invoices.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(40), nullable=False, default="Debit/Credit Card")
    reference = db.Column(db.String(64), default="")
    paid_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Notice(db.Model):
    __tablename__ = "notices"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    body = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(20), nullable=False, default="all")  # all, students, faculty
    category = db.Column(db.String(30), nullable=False, default="Academic")  # Academic, Finance, Campus, Exam
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
