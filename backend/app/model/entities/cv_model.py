"""
Defines the current Candidate CV persisted in PostgreSQL.
"""

from datetime import datetime, timezone

from backend.app.model.cvs.cv_text_extraction_model import SOURCE_FILE
from backend.app.extensions import db


class CV(db.Model):
    __tablename__ = "cvs"

    id = db.Column(db.Integer, primary_key=True)
    owner_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True
    )
    source = db.Column(db.String(16), nullable=False, default=SOURCE_FILE)
    original_filename = db.Column(db.String(255), nullable=True)
    content_type = db.Column(db.String(128), nullable=True)
    storage_path = db.Column(db.String(512), nullable=True)
    extracted_text = db.Column(db.Text, nullable=False)
    github_analysis_consent = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
