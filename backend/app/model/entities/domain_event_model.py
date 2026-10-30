"""
Defines the immutable domain event record stored by the Event Store.
"""

from datetime import datetime, timezone

from backend.app.extensions import db


class DomainEvent(db.Model):
    __tablename__ = "domain_events"
    __table_args__ = (
        db.UniqueConstraint(
            "aggregate_type",
            "aggregate_id",
            "aggregate_version",
            name="uq_domain_events_aggregate_version",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(128), nullable=False)
    aggregate_type = db.Column(db.String(64), nullable=False)
    aggregate_id = db.Column(db.String(64), nullable=False)
    payload = db.Column(db.JSON, nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    aggregate_version = db.Column(db.Integer, nullable=False)
