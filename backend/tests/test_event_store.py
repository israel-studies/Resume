"""
Verifies Event Store versioning for a single aggregate.
"""

from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.domain_event_model import DomainEvent


def test_event_store_assigns_incrementing_version_for_same_aggregate(app):
    first = append_event(
        event_type="UserRegistered",
        aggregate_type="User",
        aggregate_id="42",
        payload={"step": 1},
    )
    second = append_event(
        event_type="UserRegistered",
        aggregate_type="User",
        aggregate_id="42",
        payload={"step": 2},
    )
    db.session.commit()

    assert first.aggregate_version == 1
    assert second.aggregate_version == 2
    assert DomainEvent.query.filter_by(aggregate_id="42").count() == 2
