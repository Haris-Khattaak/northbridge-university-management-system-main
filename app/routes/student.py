import uuid
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
from app.decorators import role_required
from app.extensions import db
from app.models import Course, Department, Enrollment, Attendance, FeeInvoice, FeePayment, Notice

student_bp = Blueprint("student", __name__)


@student_bp.route("/dashboard")
@login_required
@role_required("student")
def dashboard():
    sp = current_user.student_profile
    enrollments = (
        sp.enrollments.filter_by(status="Enrolled")
        .join(Course)
        .order_by(Course.code)
        .all()
    )
    notices = (
        Notice.query.filter(Notice.audience.in_(["all", "students"]))
        .order_by(Notice.created_at.desc())
        .limit(4)
        .all()
    )
    invoices = sp.invoices.order_by(FeeInvoice.due_date.asc()).all()
    return render_template(
        "student/dashboard.html",
        student=sp,
        enrollments=enrollments,
        notices=notices,
        invoices=invoices,
    )


@student_bp.route("/courses")
@login_required
@role_required("student")
def courses():
    sp = current_user.student_profile
    dept_id = request.args.get("department", type=int)
    q = request.args.get("q", "").strip()

    query = Course.query
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Course.code.ilike(like), Course.title.ilike(like)))

    all_courses = query.order_by(Course.code).all()
    departments = Department.query.order_by(Department.code).all()
    my_enrollments = {e.course_id: e for e in sp.enrollments.all()}

    return render_template(
        "student/courses.html",
        student=sp,
        courses=all_courses,
        departments=departments,
        my_enrollments=my_enrollments,
        selected_dept=dept_id,
        search_query=q,
    )


@student_bp.route("/courses/enroll/<int:course_id>", methods=["POST"])
@login_required
@role_required("student")
def enroll_course(course_id):
    sp = current_user.student_profile
    course = Course.query.get_or_404(course_id)

    if not course.is_open:
        flash(f"{course.code} is currently closed for enrollment.", "warning")
        return redirect(url_for("student.courses"))

    existing = Enrollment.query.filter_by(student_id=sp.id, course_id=course.id).first()
    if existing and existing.status == "Enrolled":
        flash(f"You are already enrolled in {course.code}.", "info")
        return redirect(url_for("student.courses"))

    if course.seats_remaining <= 0:
        flash(f"{course.code} has reached maximum capacity ({course.capacity} seats).", "danger")
        return redirect(url_for("student.courses"))

    max_credits = current_app.config.get("MAX_CREDITS_PER_SEMESTER", 21)
    if sp.active_credits() + course.credits > max_credits:
        flash(f"Adding {course.code} ({course.credits} cr) exceeds the {max_credits}-credit semester limit.", "danger")
        return redirect(url_for("student.courses"))

    if existing:
        existing.status = "Enrolled"
    else:
        db.session.add(Enrollment(student_id=sp.id, course_id=course.id, status="Enrolled"))

    db.session.commit()
    flash(f"Successfully enrolled in {course.code} — {course.title}.", "success")
    return redirect(url_for("student.courses"))


@student_bp.route("/courses/drop/<int:enrollment_id>", methods=["POST"])
@login_required
@role_required("student")
def drop_course(enrollment_id):
    sp = current_user.student_profile
    enrollment = Enrollment.query.filter_by(id=enrollment_id, student_id=sp.id).first_or_404()

    if enrollment.final_score is not None:
        flash("Cannot drop a course after final grades have been posted.", "danger")
        return redirect(url_for("student.courses"))

    enrollment.status = "Dropped"
    db.session.commit()
    flash(f"Dropped {enrollment.course.code} from your Fall 2026 schedule.", "info")
    return redirect(url_for("student.courses"))


@student_bp.route("/grades")
@login_required
@role_required("student")
def grades():
    sp = current_user.student_profile
    enrollments = (
        sp.enrollments.filter(Enrollment.status != "Dropped")
        .join(Course)
        .order_by(Course.code)
        .all()
    )
    return render_template("student/grades.html", student=sp, enrollments=enrollments)


@student_bp.route("/transcript")
@login_required
@role_required("student")
def transcript():
    sp = current_user.student_profile
    enrollments = (
        sp.enrollments.filter(Enrollment.status != "Dropped")
        .join(Course)
        .order_by(Course.code)
        .all()
    )
    return render_template(
        "student/transcript.html",
        student=sp,
        enrollments=enrollments,
        generated_on=datetime.now().strftime("%B %d, %Y"),
    )


@student_bp.route("/attendance")
@login_required
@role_required("student")
def attendance():
    sp = current_user.student_profile
    enrollments = sp.enrollments.filter_by(status="Enrolled").join(Course).order_by(Course.code).all()

    course_summaries = []
    for enr in enrollments:
        records = (
            Attendance.query.filter_by(student_id=sp.id, course_id=enr.course_id)
            .order_by(Attendance.session_date.desc())
            .all()
        )
        total = len(records)
        present = sum(1 for r in records if r.status == "Present")
        late = sum(1 for r in records if r.status == "Late")
        absent = sum(1 for r in records if r.status == "Absent")
        pct = round(((present + late) / total) * 100, 1) if total else 100.0
        course_summaries.append({
            "course": enr.course,
            "total": total,
            "present": present,
            "late": late,
            "absent": absent,
            "percentage": pct,
            "records": records,
        })

    return render_template("student/attendance.html", student=sp, summaries=course_summaries)


@student_bp.route("/fees")
@login_required
@role_required("student")
def fees():
    sp = current_user.student_profile
    invoices = sp.invoices.order_by(FeeInvoice.due_date.asc()).all()
    payments = (
        FeePayment.query.join(FeeInvoice)
        .filter(FeeInvoice.student_id == sp.id)
        .order_by(FeePayment.paid_at.desc())
        .all()
    )
    total_billed = round(sum(i.amount for i in invoices), 2)
    total_paid = round(sum(i.amount_paid for i in invoices), 2)
    total_due = round(sum(i.balance_due for i in invoices), 2)
    return render_template(
        "student/fees.html",
        student=sp,
        invoices=invoices,
        payments=payments,
        total_billed=total_billed,
        total_paid=total_paid,
        total_due=total_due,
    )


@student_bp.route("/fees/pay/<int:invoice_id>", methods=["POST"])
@login_required
@role_required("student")
def pay_fee(invoice_id):
    sp = current_user.student_profile
    invoice = FeeInvoice.query.filter_by(id=invoice_id, student_id=sp.id).first_or_404()

    try:
        amount = round(float(request.form.get("amount", 0)), 2)
    except (ValueError, TypeError):
        flash("Please enter a valid payment amount.", "danger")
        return redirect(url_for("student.fees"))

    method = request.form.get("method", "Debit/Credit Card").strip()
    reference = request.form.get("reference", "").strip() or f"TXN-{uuid.uuid4().hex[:8].upper()}"

    if amount <= 0:
        flash("Payment amount must be greater than $0.00.", "danger")
        return redirect(url_for("student.fees"))

    if amount > invoice.balance_due + 0.01:
        flash(f"Payment exceeds remaining balance of ${invoice.balance_due:,.2f}.", "danger")
        return redirect(url_for("student.fees"))

    receipt_no = f"RCPT-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
    payment = FeePayment(
        receipt_number=receipt_no,
        invoice_id=invoice.id,
        amount=min(amount, invoice.balance_due),
        method=method,
        reference=reference,
    )
    db.session.add(payment)
    db.session.flush()
    invoice.refresh_status()
    db.session.commit()

    flash(f"Payment of ${payment.amount:,.2f} recorded. Receipt #{receipt_no}.", "success")
    return redirect(url_for("student.fees"))


@student_bp.route("/fees/receipt/<int:payment_id>")
@login_required
@role_required("student")
def fee_receipt(payment_id):
    sp = current_user.student_profile
    payment = (
        FeePayment.query.join(FeeInvoice)
        .filter(FeePayment.id == payment_id, FeeInvoice.student_id == sp.id)
        .first_or_404()
    )
    return render_template("student/receipt.html", student=sp, payment=payment)


@student_bp.route("/notices")
@login_required
@role_required("student")
def notices():
    items = (
        Notice.query.filter(Notice.audience.in_(["all", "students"]))
        .order_by(Notice.created_at.desc())
        .all()
    )
    return render_template("student/notices.html", notices=items)
