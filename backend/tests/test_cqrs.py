"""
Verifies Command/Query separation and UserRegistered event persistence.
"""

from backend.app.model.commands.create_user_model import CreateUserCommand
from backend.app.extensions import db
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.entities.user_model import User
from backend.app.model.queries.get_user_model import GetUserQuery


def test_create_user_command_persists_user_and_registered_event(app):
    user = CreateUserCommand().execute(
        email="user@example.com",
        password="secret-password",
    )

    stored = db.session.get(User, user.id)
    assert stored is not None
    assert stored.email == "user@example.com"
    assert stored.password_hash != "secret-password"
    assert "role" not in stored.__table__.columns

    events = DomainEvent.query.filter_by(
        event_type="UserRegistered",
        aggregate_type="User",
        aggregate_id=str(user.id),
    ).all()
    assert len(events) == 1
    assert events[0].aggregate_version == 1
    assert events[0].payload == {"email": "user@example.com"}


def test_create_user_command_increments_aggregate_version_per_user(app):
    first = CreateUserCommand().execute(
        email="one@example.com",
        password="secret-password",
    )
    second = CreateUserCommand().execute(
        email="two@example.com",
        password="secret-password",
    )

    first_event = DomainEvent.query.filter_by(aggregate_id=str(first.id)).one()
    second_event = DomainEvent.query.filter_by(aggregate_id=str(second.id)).one()
    assert first_event.aggregate_version == 1
    assert second_event.aggregate_version == 1


def test_get_user_query_returns_user_without_writing(app):
    created = CreateUserCommand().execute(
        email="reader@example.com",
        password="secret-password",
    )
    event_count_before = DomainEvent.query.count()
    user_count_before = User.query.count()

    found = GetUserQuery().execute(created.id)

    assert found is not None
    assert found.id == created.id
    assert found.email == "reader@example.com"
    assert DomainEvent.query.count() == event_count_before
    assert User.query.count() == user_count_before
