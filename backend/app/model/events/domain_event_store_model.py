"""Minimal Event Store / event log.

This persists immutable domain events. It is not a full Event Sourcing
implementation: mutable tables such as users remain the source of truth,
and no replay engine is provided here.
"""

from sqlalchemy import func

from backend.app.extensions import db
from backend.app.model.entities.domain_event_model import DomainEvent


def next_aggregate_version(aggregate_type, aggregate_id):
    current = (
        db.session.query(func.max(DomainEvent.aggregate_version))
        .filter_by(aggregate_type=aggregate_type, aggregate_id=str(aggregate_id))
        .scalar()
    )
    return 1 if current is None else current + 1


def append_event(event_type, aggregate_type, aggregate_id, payload):
    event = DomainEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=str(aggregate_id),
        payload=payload,
        aggregate_version=next_aggregate_version(aggregate_type, aggregate_id),
    )
    db.session.add(event)
    return event
