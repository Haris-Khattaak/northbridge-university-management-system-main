# Northbridge University Management System

A full-featured University Management System built with **Python (Flask)**, **SQLAlchemy**, **HTML/CSS**, and **Docker Compose** (PostgreSQL + Gunicorn).

## Core Modules

- **Student Portal (`/student`)**
  - Academic dashboard (cumulative GPA, active credits, attendance rate, fee balance)
  - Course Registration (browse/filter catalog, seat availability, add/drop with credit limits)
  - Grades & Printable Official Academic Transcript
  - Session-by-session Attendance Record
  - Fee & Billing Portal (itemized invoices, online payment settlement, printable Bursar receipts)
  - Campus Notices
- **Faculty Portal (`/faculty`)**
  - Assigned courses & enrollment rosters
  - Interactive Gradebook (Midterm 40% + Final 60% with automatic letter grade & GPA calculation)
  - Daily Attendance Marking (Present / Late / Absent + remarks)
  - Course & Student Announcements
- **Registrar / Admin Portal (`/admin`)**
  - Institutional overview & Bursar transaction ledger
  - Student Admissions & Status Management (auto-generated Student IDs & initial tuition invoices)
  - Faculty Directory & Course Catalog Management
  - Tuition Invoice Issuance & Cashier-Desk Payment Recording
  - University-Wide Notice Administration

## Demo Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| Student | `liam.chen@northbridge.edu` | `student123` |
| Faculty | `alan.mercer@northbridge.edu` | `faculty123` |
| Registrar (Admin) | `registrar@northbridge.edu` | `admin123` |

## Running with Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
```

Open `http://localhost:5000` in your browser.

## Running Locally (Development)

```bash
python -m venv venv
# Windows: venv\Scripts\activate | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python run.py
```
## Development Workflow

This project uses Git and GitHub for version control and collaboration.
New features are developed in separate branches
and merged into the main branch after review.

Automatic Jenkins build test
