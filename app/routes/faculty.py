from datetime import date, datetime
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app.decorators import role_required
from app.extensions import db
from app.models import Course, Enrollment, Attendance, Notice

faculty_bp = Blueprint("faculty", __name__)


@faculty_bp.route("/dashboard")
@login_required
@role_required("faculty")
def dashboard():
    fp = current_user.faculty_profile
    courses = fp.courses.order_by(Course.code).all()
    total_students = sum(c.enrolled_count for c in courses)
    pending_grades = sum(
        c.enrollments.filter(Enrollment.status == "Enrolled", Enrollment.final_score.is_(None)).count()
        for c in courses
    )
    notices = (
        Notice.query.filter(Notice.audience.in_(["all", "faculty"]))
        .order_by(Notice.created_at.desc())
        .limit(4)
        .all()
    )
    return render_template(
        "faculty/dashboard.html",
        faculty=fp,
        courses=courses,
        total_students=total_students,
        pending_grades=pending_grades,
        notices=notices,
    )


@faculty_bp.route("/courses")
@login_required
@role_required("faculty")
def courses():
    fp = current_user.faculty_profile
    my_courses = fp.courses.order_by(Course.code).all()
    return render_template("faculty/courses.html", faculty=fp, courses=my_courses)


@faculty_bp.route("/courses/<int:course_id>/gradebook", methods=["GET", "POST"])
@login_required
@role_required("faculty")
def gradebook(course_id):
    fp = current_user.faculty_profile
    course = Course.query.filter_by(id=course_id, instructor_id=fp.id).first_or_404()
    enrollments = (
        course.enrollments.filter_by(status="Enrolled")
        .all()
    )
    enrollments.sort(key=lambda e: e.student.user.full_name)

    if request.method == "POST":
        updated = 0
        for enr in enrollments:
            mid_raw = request.form.get(f"midterm_{enr.id}", "").strip()
            fin_raw = request.form.get(f"final_{enr.id}", "").strip()
            try:
                mid = float(mid_raw) if mid_raw != "" else None
                fin = float(fin_raw) if fin_raw != "" else None
            except ValueError:
                flash(f"Invalid numeric score for {enr.student.user.full_name}.", "danger")
                return redirect(url_for("faculty.gradebook", course_id=course.id))

            for val in (mid, fin):
                if val is not None and (val < 0 or val > 100):
                    flash("Scores must be between 0 and 100.", "danger")
                    return redirect(url_for("faculty.gradebook", course_id=course.id))

            enr.midterm_score = mid
            enr.final_score = fin
            if mid is not None and fin is not None:
                enr.update_scores(midterm=mid, final=fin)
            elif mid is not None or fin is not None:
                partial = mid if mid is not None else fin
                enr.update_scores(total=partial)
            else:
                enr.total_score = None
                enr.letter_grade = None
                enr.grade_points = None
            updated += 1

        db.session.commit()
        flash(f"Saved gradebook for {course.code} ({updated} student records updated).", "success")
        return redirect(url_for("faculty.gradebook", course_id=course.id))

    return render_template("faculty/gradebook.html", course=course, enrollments=enrollments)


@faculty_bp.route("/courses/<int:course_id>/attendance", methods=["GET", "POST"])
@login_required
@role_required("faculty")
def attendance(course_id):
    fp = current_user.faculty_profile
    course = Course.query.filter_by(id=course_id, instructor_id=fp.id).first_or_404()
    enrollments = course.enrollments.filter_by(status="Enrolled").all()
    enrollments.sort(key=lambda e: e.student.user.full_name)

    date_str = request.values.get("session_date") or date.today().isoformat()
    try:
        session_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        session_date = date.today()

    if request.method == "POST":
        for enr in enrollments:
            status = request.form.get(f"status_{enr.student_id}", "Present")
            if status not in ("Present", "Absent", "Late"):
                status = "Present"
            remarks = request.form.get(f"remarks_{enr.student_id}", "").strip()

            record = Attendance.query.filter_by(
                student_id=enr.student_id,
                course_id=course.id,
                session_date=session_date,
            ).first()
            if record:
                record.status = status
                record.remarks = remarks
            else:
                db.session.add(Attendance(
                    student_id=enr.student_id,
                    course_id=course.id,
                    session_date=session_date,
                    status=status,
                    remarks=remarks,
                ))
        db.session.commit()
        flash(f"Attendance recorded for {course.code} on {session_date.isoformat()}.", "success")
        return redirect(url_for("faculty.attendance", course_id=course.id, session_date=session_date.isoformat()))

    existing_records = {
        a.student_id: a
        for a in Attendance.query.filter_by(course_id=course.id, session_date=session_date).all()
    }
    return render_template(
        "faculty/attendance.html",
        course=course,
        enrollments=enrollments,
        session_date=session_date.isoformat(),
        existing_records=existing_records,
    )


@faculty_bp.route("/notices", methods=["GET", "POST"])
@login_required
@role_required("faculty")
def notices():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        category = request.form.get("category", "Academic").strip()
        if title and body:
            db.session.add(Notice(
                title=title,
                body=body,
                audience="students",
                category=category,
                author_id=current_user.id,
            ))
            db.session.commit()
            flash("Notice published to Student Portal.", "success")
        else:
            flash("Title and message body are required.", "danger")
        return redirect(url_for("faculty.notices"))

    items = Notice.query.order_by(Notice.created_at.desc()).all()
    return render_template("faculty/notices.html", notices=items)
