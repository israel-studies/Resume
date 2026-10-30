"""
Persists one advisory AI evaluation for a single Application snapshot version.
"""

from datetime import datetime, timezone

from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_PENDING
from backend.app.extensions import db


class AiEvaluation(db.Model):
    __tablename__ = "ai_evaluations"
    __table_args__ = (
        db.UniqueConstraint(
            "application_id",
            "snapshot_version",
            name="uq_ai_evaluations_application_version",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("applications.id"), nullable=False, index=True
    )
    snapshot_version = db.Column(db.Integer, nullable=False)
    snapshot_content_hash = db.Column(db.String(64), nullable=False)
    snapshot_text = db.Column(db.Text, nullable=False)
    github_analysis_consent = db.Column(db.Boolean, nullable=False, default=False)
    github_profile_url = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(32), nullable=False, default=STATUS_PENDING)
    score = db.Column(db.Float, nullable=True)
    summary = db.Column(db.Text, nullable=True)
    strengths = db.Column(db.JSON, nullable=True)
    gaps = db.Column(db.JSON, nullable=True)
    evidence = db.Column(db.JSON, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    processing_started_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
