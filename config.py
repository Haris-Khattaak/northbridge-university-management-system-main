import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "nb-ums-dev-secret-key-change-in-prod")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'university.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UNIVERSITY_NAME = "Northbridge University"
    UNIVERSITY_SHORT = "NU"
    CURRENT_SEMESTER = "Fall 2026"
    MAX_CREDITS_PER_SEMESTER = 21
    TUITION_PER_CREDIT = 450.00
