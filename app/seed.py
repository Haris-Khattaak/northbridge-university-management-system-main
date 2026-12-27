from datetime import date, timedelta
from app.extensions import db
from app.models import (
    User,
    Department,
    StudentProfile,
    FacultyProfile,
    Course,
    Enrollment,
    Attendance,
    FeeInvoice,
    FeePayment,
    Notice,
)


def seed_database():
    """Populate initial realistic institutional data if the database is empty."""
    if User.query.first() is not None:
        return

    # 1. Departments
    depts = [
        Department(code="CS", name="Computer Science & Engineering", building="Turing Hall"),
        Department(code="MATH", name="Mathematics & Statistics", building="Euler Pavilion"),
        Department(code="ECON", name="Economics & Finance", building="Keynes Center"),
        Department(code="ENG", name="Electrical Engineering", building="Maxwell Wing"),
        Department(code="LIT", name="Humanities & Literature", building="Founders Hall"),
    ]
    db.session.add_all(depts)
    db.session.flush()
    dept_map = {d.code: d for d in depts}

    # 2. Registrar / Admin
    admin = User(
        email="registrar@northbridge.edu",
        full_name="Dr. Margaret Vance",
        role="admin",
    )
    admin.set_password("admin123")
    db.session.add(admin)

    # 3. Faculty Members
    faculty_specs = [
        ("alan.mercer@northbridge.edu", "Dr. Alan Mercer", "FAC-1001", "CS", "Professor", "Turing Hall 312"),
        ("priya.nair@northbridge.edu", "Dr. Priya Nair", "FAC-1002", "MATH", "Associate Professor", "Euler Pavilion 208"),
        ("david.thorne@northbridge.edu", "Prof. David Thorne", "FAC-1003", "ECON", "Professor", "Keynes Center 104"),
        ("elena.rostova@northbridge.edu", "Dr. Elena Rostova", "FAC-1004", "ENG", "Assistant Professor", "Maxwell Wing 402"),
    ]
    faculty_profiles = []
    for email, name, emp_no, d_code, title, office in faculty_specs:
        u = User(email=email, full_name=name, role="faculty")
        u.set_password("faculty123")
        db.session.add(u)
        db.session.flush()
        fp = FacultyProfile(
            user_id=u.id,
            employee_number=emp_no,
            department_id=dept_map[d_code].id,
            title=title,
            office=office,
        )
        db.session.add(fp)
        faculty_profiles.append(fp)
    db.session.flush()

    # 4. Courses
    courses_data = [
        ("CS-301", "Data Structures & Algorithms", "CS", faculty_profiles[0].id, 4, "Mon/Wed 09:30 - 11:00", "Turing 101", 45,
         "Asymptotic complexity, balanced trees, graph algorithms, and dynamic programming."),
        ("CS-412", "Database Systems & Internals", "CS", faculty_profiles[0].id, 3, "Tue/Thu 11:00 - 12:30", "Turing 204", 35,
         "Relational algebra, B+ trees, query optimization, transactions, and concurrency control."),
        ("MATH-204", "Linear Algebra & Optimization", "MATH", faculty_profiles[1].id, 4, "Mon/Wed 13:00 - 14:30", "Euler 110", 50,
         "Vector spaces, eigenvalues, singular value decomposition, and convex optimization."),
        ("ECON-210", "Macroeconomic Policy & Markets", "ECON", faculty_profiles[2].id, 3, "Tue/Thu 09:30 - 11:00", "Keynes 202", 40,
         "Monetary policy, fiscal multipliers, inflation dynamics, and international trade."),
        ("ENG-305", "Embedded Systems & Microcontrollers", "ENG", faculty_profiles[3].id, 3, "Fri 10:00 - 13:00", "Maxwell Lab 2", 30,
         "ARM Cortex-M architecture, interrupts, DMA, real-time operating systems, and interfacing."),
        ("LIT-108", "Academic Writing & Rhetoric", "LIT", faculty_profiles[2].id, 2, "Wed 15:00 - 17:00", "Founders 105", 60,
         "Analytical argumentation, research synthesis, and formal academic composition."),
    ]
    courses = []
    for code, title, d_code, inst_id, credits, sched, room, cap, desc in courses_data:
        c = Course(
            code=code,
            title=title,
            description=desc,
            department_id=dept_map[d_code].id,
            instructor_id=inst_id,
            credits=credits,
            semester="Fall 2026",
            schedule=sched,
            room=room,
            capacity=cap,
            is_open=True,
        )
        db.session.add(c)
        courses.append(c)
    db.session.flush()

    # 5. Students
    students_data = [
        ("liam.chen@northbridge.edu", "Liam Chen", "NU-2026-0101", "CS", "B.S. Computer Science", 3, "+1 (555) 234-8891", "420 Oakridge Ave, Apt 4B"),
        ("sophia.patel@northbridge.edu", "Sophia Patel", "NU-2026-0102", "CS", "B.S. Computer Science", 2, "+1 (555) 391-4420", "118 Maple Court"),
        ("marcus.reed@northbridge.edu", "Marcus Reed", "NU-2026-0103", "ECON", "B.A. Economics", 3, "+1 (555) 774-1902", "85 University Terrace"),
        ("amara.okafor@northbridge.edu", "Amara Okafor", "NU-2026-0104", "ENG", "B.S. Electrical Engineering", 4, "+1 (555) 612-3048", "309 Cedar Hall"),
        ("noah.lindqvist@northbridge.edu", "Noah Lindqvist", "NU-2026-0105", "MATH", "B.S. Applied Mathematics", 2, "+1 (555) 890-1123", "17 Elmwood Lane"),
    ]
    student_profiles = []
    for email, name, stu_no, d_code, prog, yr, phone, addr in students_data:
        u = User(email=email, full_name=name, role="student")
        u.set_password("student123")
        db.session.add(u)
        db.session.flush()
        sp = StudentProfile(
            user_id=u.id,
            student_number=stu_no,
            department_id=dept_map[d_code].id,
            program=prog,
            academic_year=yr,
            admission_date=date(2026 - yr + 1, 9, 1),
            status="Active",
            phone=phone,
            address=addr,
        )
        db.session.add(sp)
        student_profiles.append(sp)
    db.session.flush()

    # 6. Enrollments & Grades
    # Liam Chen (primary demo student) enrolled in 4 courses, 2 graded + 2 in progress
    enr_specs = [
        (student_profiles[0], courses[0], 91.0, 94.0),
        (student_profiles[0], courses[1], 88.0, 90.0),
        (student_profiles[0], courses[2], 84.0, None),
        (student_profiles[0], courses[3], None, None),
        (student_profiles[1], courses[0], 95.0, 96.0),
        (student_profiles[1], courses[2], 89.0, 91.0),
        (student_profiles[2], courses[3], 82.0, 86.0),
        (student_profiles[2], courses[5], 90.0, 92.0),
        (student_profiles[3], courses[4], 87.0, 89.0),
        (student_profiles[3], courses[0], 79.0, 83.0),
        (student_profiles[4], courses[2], 96.0, 97.0),
        (student_profiles[4], courses[1], 85.0, 88.0),
    ]
    for sp, course, mid, fin in enr_specs:
        e = Enrollment(student_id=sp.id, course_id=course.id, status="Enrolled")
        e.update_scores(midterm=mid, final=fin)
        db.session.add(e)

    # 7. Attendance Records for Liam Chen & others
    today = date.today()
    for day_offset, status in [(14, "Present"), (12, "Present"), (7, "Late"), (5, "Present"), (2, "Present")]:
        db.session.add(Attendance(
            student_id=student_profiles[0].id,
            course_id=courses[0].id,
            session_date=today - timedelta(days=day_offset),
            status=status,
        ))
    for day_offset, status in [(13, "Present"), (10, "Absent"), (6, "Present"), (3, "Present")]:
        db.session.add(Attendance(
            student_id=student_profiles[0].id,
            course_id=courses[1].id,
            session_date=today - timedelta(days=day_offset),
            status=status,
        ))
    for day_offset, status in [(14, "Present"), (7, "Present"), (2, "Present")]:
        db.session.add(Attendance(
            student_id=student_profiles[1].id,
            course_id=courses[0].id,
            session_date=today - timedelta(days=day_offset),
            status=status,
        ))

    # 8. Fee Invoices & Payments
    inv1 = FeeInvoice(
        invoice_number="INV-2026-8801",
        student_id=student_profiles[0].id,
        semester="Fall 2026",
        category="Tuition Fee",
        description="Fall 2026 Semester Tuition (14 Credits @ $450/credit)",
        amount=6300.00,
        due_date=today + timedelta(days=18),
        status="Partial",
    )
    inv2 = FeeInvoice(
        invoice_number="INV-2026-8802",
        student_id=student_profiles[0].id,
        semester="Fall 2026",
        category="Lab & Technology Fee",
        description="Computer Science Lab & Campus Network Access",
        amount=350.00,
        due_date=today + timedelta(days=18),
        status="Pending",
    )
    inv3 = FeeInvoice(
        invoice_number="INV-2026-8803",
        student_id=student_profiles[0].id,
        semester="Fall 2026",
        category="Library Fee",
        description="Annual Digital & Print Library Membership",
        amount=120.00,
        due_date=today - timedelta(days=10),
        status="Paid",
    )
    inv4 = FeeInvoice(
        invoice_number="INV-2026-8804",
        student_id=student_profiles[1].id,
        semester="Fall 2026",
        category="Tuition Fee",
        description="Fall 2026 Semester Tuition (8 Credits)",
        amount=3600.00,
        due_date=today + timedelta(days=20),
        status="Paid",
    )
    inv5 = FeeInvoice(
        invoice_number="INV-2026-8805",
        student_id=student_profiles[2].id,
        semester="Fall 2026",
        category="Tuition Fee",
        description="Fall 2026 Semester Tuition (5 Credits)",
        amount=2250.00,
        due_date=today + timedelta(days=15),
        status="Pending",
    )
    db.session.add_all([inv1, inv2, inv3, inv4, inv5])
    db.session.flush()

    db.session.add_all([
        FeePayment(
            receipt_number="RCPT-2026-4012",
            invoice_id=inv1.id,
            amount=3500.00,
            method="Bank Wire Transfer",
            reference="WIRE-994821",
        ),
        FeePayment(
            receipt_number="RCPT-2026-3980",
            invoice_id=inv3.id,
            amount=120.00,
            method="Debit/Credit Card",
            reference="CARD-4421",
        ),
        FeePayment(
            receipt_number="RCPT-2026-4055",
            invoice_id=inv4.id,
            amount=3600.00,
            method="Scholarship & Grant",
            reference="SCHOL-MERIT-2026",
        ),
    ])

    # 9. Campus Notices
    db.session.flush()
    notices = [
        Notice(
            title="Fall 2026 Course Add/Drop Deadline",
            body="Students may add or drop Fall 2026 courses through the Student Portal without academic penalty until Friday at 17:00. Please verify your credit load with your department advisor.",
            audience="students",
            category="Academic",
            author_id=admin.id,
        ),
        Notice(
            title="Tuition Installment & Fee Payment Window",
            body="Second-installment tuition invoices are now open for online settlement via the Fee & Billing Portal. Official receipts are generated immediately upon confirmation.",
            audience="students",
            category="Finance",
            author_id=admin.id,
        ),
        Notice(
            title="Midterm Grade Submission Schedule",
            body="Faculty members are requested to submit midterm assessments in the Faculty Gradebook by the end of Week 8.",
            audience="faculty",
            category="Exam",
            author_id=admin.id,
        ),
        Notice(
            title="Turing Hall Server Maintenance Window",
            body="Campus compute clusters will undergo scheduled maintenance this Sunday between 02:00 and 05:00. Portal services will remain online.",
            audience="all",
            category="Campus",
            author_id=admin.id,
        ),
    ]
    db.session.add_all(notices)
    db.session.commit()
