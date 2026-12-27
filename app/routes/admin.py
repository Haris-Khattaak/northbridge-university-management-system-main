import uuid
from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.decorators import role_required
from app.extensions import db
from app.models import (
    User,
    Department,
    StudentProfile,
    FacultyProfile,
    Course,
    FeeInvoice,
    FeePayment,
    Notice,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@login_required
@role_required("admin")
def dashboard():
    student_count = StudentProfile.query.count()
    faculty_count = FacultyProfile.query.count()
    course_count = Course.query.count()
    departments = Department.query.order_by(Department.code).all()

    invoices = FeeInvoice.query.all()
    total_billed = round(sum(i.amount for i in invoices), 2)
    total_collected = round(sum(i.amount_paid for i in invoices), 2)
    total_outstanding = round(sum(i.balance_due for i in invoices), 2)

    recent_payments = FeePayment.query.order_by(FeePayment.paid_at.desc()).limit(6).all()
    recent_notices = Notice.query.order_by(Notice.created_at.desc()).limit(4).all()

    return render_template(
        "admin/dashboard.html",
        student_count=student_count,
        faculty_count=faculty_count,
        course_count=course_count,
        departments=departments,
        total_billed=total_billed,
        total_collected=total_collected,
        total_outstanding=total_outstanding,
        recent_payments=recent_payments,
        recent_notices=recent_notices,
    )


@admin_bp.route("/students", methods=["GET", "POST"])
@login_required
@role_required("admin")
def students():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "").strip() or "student123"
            dept_id = request.form.get("department_id", type=int)
            program = request.form.get("program", "").strip() or "B.S. Computer Science"
            academic_year = request.form.get("academic_year", type=int) or 1
            initial_tuition = request.form.get("initial_tuition", type=float) or 0.0

            if not full_name or not email or not dept_id:
                flash("Full name, email, and department are required.", "danger")
                return redirect(url_for("admin.students"))

            if User.query.filter_by(email=email).first():
                flash(f"An account with email {email} already exists.", "danger")
                return redirect(url_for("admin.students"))

            u = User(email=email, full_name=full_name, role="student")
            u.set_password(password)
            db.session.add(u)
            db.session.flush()

            stu_no = f"NU-{datetime.now().year}-{100 + u.id:04d}"
            sp = StudentProfile(
                user_id=u.id,
                student_number=stu_no,
                department_id=dept_id,
                program=program,
                academic_year=academic_year,
                status="Active",
            )
            db.session.add(sp)
            db.session.flush()

            if initial_tuition > 0:
                inv = FeeInvoice(
                    invoice_number=f"INV-{datetime.now().year}-{uuid.uuid4().hex[:5].upper()}",
                    student_id=sp.id,
                    semester="Fall 2026",
                    category="Tuition Fee",
                    description="Fall 2026 Initial Semester Tuition Assessment",
                    amount=round(initial_tuition, 2),
                    due_date=date.today() + timedelta(days=30),
                    status="Pending",
                )
                db.session.add(inv)

            db.session.commit()
            flash(f"Enrolled student {full_name} ({stu_no}).", "success")
            return redirect(url_for("admin.students"))

        elif action == "status":
            sp_id = request.form.get("student_id", type=int)
            new_status = request.form.get("status", "Active")
            sp = StudentProfile.query.get_or_404(sp_id)
            if new_status in ("Active", "On Leave", "Graduated"):
                sp.status = new_status
                db.session.commit()
                flash(f"Updated {sp.user.full_name} status to {new_status}.", "success")
            return redirect(url_for("admin.students"))

    q = request.args.get("q", "").strip()
    query = StudentProfile.query.join(User)
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(User.full_name.ilike(like), StudentProfile.student_number.ilike(like), User.email.ilike(like))
        )
    all_students = query.order_by(StudentProfile.student_number.desc()).all()
    departments = Department.query.order_by(Department.code).all()
    return render_template("admin/students.html", students=all_students, departments=departments, search_query=q)


@admin_bp.route("/faculty", methods=["GET", "POST"])
@login_required
@role_required("admin")
def faculty():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip() or "faculty123"
        dept_id = request.form.get("department_id", type=int)
        title = request.form.get("title", "").strip() or "Assistant Professor"
        office = request.form.get("office", "").strip() or "Academic Wing 101"

        if not full_name or not email or not dept_id:
            flash("Name, email, and department are required.", "danger")
            return redirect(url_for("admin.faculty"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("admin.faculty"))

        u = User(email=email, full_name=full_name, role="faculty")
        u.set_password(password)
        db.session.add(u)
        db.session.flush()

        emp_no = f"FAC-{1000 + u.id}"
        db.session.add(FacultyProfile(
            user_id=u.id,
            employee_number=emp_no,
            department_id=dept_id,
            title=title,
            office=office,
        ))
        db.session.commit()
        flash(f"Added faculty member {full_name} ({emp_no}).", "success")
        return redirect(url_for("admin.faculty"))

    members = FacultyProfile.query.join(User).order_by(User.full_name).all()
    departments = Department.query.order_by(Department.code).all()
    return render_template("admin/faculty.html", members=members, departments=departments)


@admin_bp.route("/courses", methods=["GET", "POST"])
@login_required
@role_required("admin")
def courses():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            code = request.form.get("code", "").strip().upper()
            title = request.form.get("title", "").strip()
            dept_id = request.form.get("department_id", type=int)
            instructor_id = request.form.get("instructor_id", type=int)
            credits = request.form.get("credits", type=int) or 3
            capacity = request.form.get("capacity", type=int) or 40
            schedule = request.form.get("schedule", "").strip() or "Mon/Wed 10:00 - 11:30"
            room = request.form.get("room", "").strip() or "Main Hall 101"
            description = request.form.get("description", "").strip()

            if not code or not title or not dept_id:
                flash("Course code, title, and department are required.", "danger")
                return redirect(url_for("admin.courses"))

            if Course.query.filter_by(code=code).first():
                flash(f"Course {code} already exists.", "danger")
                return redirect(url_for("admin.courses"))

            db.session.add(Course(
                code=code,
                title=title,
                description=description,
                department_id=dept_id,
                instructor_id=instructor_id or None,
                credits=credits,
                capacity=capacity,
                schedule=schedule,
                room=room,
                semester="Fall 2026",
                is_open=True,
            ))
            db.session.commit()
            flash(f"Created course {code} — {title}.", "success")
            return redirect(url_for("admin.courses"))

        elif action == "toggle":
            course_id = request.form.get("course_id", type=int)
            course = Course.query.get_or_404(course_id)
            course.is_open = not course.is_open
            db.session.commit()
            state = "opened" if course.is_open else "closed"
            flash(f"Enrollment {state} for {course.code}.", "info")
            return redirect(url_for("admin.courses"))

    all_courses = Course.query.order_by(Course.code).all()
    departments = Department.query.order_by(Department.code).all()
    instructors = FacultyProfile.query.join(User).order_by(User.full_name).all()
    return render_template(
        "admin/courses.html",
        courses=all_courses,
        departments=departments,
        instructors=instructors,
    )


@admin_bp.route("/fees", methods=["GET", "POST"])
@login_required
@role_required("admin")
def fees():
    if request.method == "POST":
        action = request.form.get("action", "create_invoice")
        if action == "create_invoice":
            student_id = request.form.get("student_id", type=int)
            category = request.form.get("category", "Tuition Fee").strip()
            description = request.form.get("description", "").strip()
            amount = request.form.get("amount", type=float) or 0.0
            due_str = request.form.get("due_date", "")

            if not student_id or not description or amount <= 0:
                flash("Student, description, and positive amount are required.", "danger")
                return redirect(url_for("admin.fees"))

            try:
                due_date = datetime.strptime(due_str, "%Y-%m-%d").date() if due_str else date.today() + timedelta(days=21)
            except ValueError:
                due_date = date.today() + timedelta(days=21)

            inv = FeeInvoice(
                invoice_number=f"INV-{datetime.now().year}-{uuid.uuid4().hex[:5].upper()}",
                student_id=student_id,
                semester="Fall 2026",
                category=category,
                description=description,
                amount=round(amount, 2),
                due_date=due_date,
                status="Pending",
            )
            db.session.add(inv)
            db.session.commit()
            flash(f"Issued invoice {inv.invoice_number} for ${inv.amount:,.2f}.", "success")
            return redirect(url_for("admin.fees"))

        elif action == "record_payment":
            invoice_id = request.form.get("invoice_id", type=int)
            amount = request.form.get("amount", type=float) or 0.0
            method = request.form.get("method", "Cashier Desk").strip()
            inv = FeeInvoice.query.get_or_404(invoice_id)

            if amount <= 0 or amount > inv.balance_due + 0.01:
                flash("Invalid payment amount for selected invoice.", "danger")
                return redirect(url_for("admin.fees"))

            receipt_no = f"RCPT-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
            db.session.add(FeePayment(
                receipt_number=receipt_no,
                invoice_id=inv.id,
                amount=round(min(amount, inv.balance_due), 2),
                method=method,
                reference="REGISTRAR-DESK",
            ))
            db.session.flush()
            inv.refresh_status()
            db.session.commit()
            flash(f"Recorded payment on {inv.invoice_number} (Receipt {receipt_no}).", "success")
            return redirect(url_for("admin.fees"))

    invoices = FeeInvoice.query.order_by(FeeInvoice.created_at.desc()).all()
    students = StudentProfile.query.join(User).order_by(User.full_name).all()
    return render_template("admin/fees.html", invoices=invoices, students=students)


@admin_bp.route("/notices", methods=["GET", "POST"])
@login_required
@role_required("admin")
def notices():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()
            audience = request.form.get("audience", "all")
            category = request.form.get("category", "Academic")
            if title and body:
                db.session.add(Notice(
                    title=title,
                    body=body,
                    audience=audience,
                    category=category,
                    author_id=current_user.id,
                ))
                db.session.commit()
                flash("Announcement published.", "success")
        elif action == "delete":
            nid = request.form.get("notice_id", type=int)
            notice = Notice.query.get_or_404(nid)
            db.session.delete(notice)
            db.session.commit()
            flash("Announcement removed.", "info")
        return redirect(url_for("admin.notices"))

    all_notices = Notice.query.order_by(Notice.created_at.desc()).all()
    return render_template("admin/notices.html", notices=all_notices)
