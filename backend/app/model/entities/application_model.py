"""
Defines the Application persistence model, snapshot version, and submitted CV snapshot.
"""

from datetime import datetime, timezone

from backend.app.model.applications.application_status_model import STATUS_SUBMITTED
from backend.app.extensions import db


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.UniqueConstraint(
            "candidate_user_id",
            "job_id",
            name="uq_applications_candidate_job",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    candidate_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False
    )
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False, index=True)
    status = db.Column(db.String(32), nullable=False, default=STATUS_SUBMITTED)
    snapshot_version = db.Column(db.Integer, nullable=False, default=1)
    submitted_cv_source = db.Column(db.String(16), nullable=False)
    submitted_cv_original_filename = db.Column(db.String(255), nullable=True)
    submitted_cv_content_type = db.Column(db.String(128), nullable=True)
    submitted_cv_storage_path = db.Column(db.String(512), nullable=True)
    submitted_cv_text = db.Column(db.Text, nullable=False)
    github_analysis_consent = db.Column(db.Boolean, nullable=False, default=False)
    github_profile_url = db.Column(db.String(255), nullable=True)
    submitted_cv_updated_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
