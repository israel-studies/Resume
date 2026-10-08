from datetime import datetime, timezone

from backend.app.extensions import db

ROLE_CANDIDATE = "candidate"
ROLE_HR_RECRUITER = "hr_recruiter"
VALID_ROLES = {ROLE_CANDIDATE, ROLE_HR_RECRUITER}


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
