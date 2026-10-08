from backend.app.commands.create_user import CreateUserCommand
from backend.app.extensions import db
from backend.app.models.domain_event import DomainEvent
from backend.app.models.user import ROLE_CANDIDATE, ROLE_HR_RECRUITER, User
from backend.app.queries.get_user import GetUserQuery


def test_create_user_command_persists_user_and_registered_event(app):
    user = CreateUserCommand().execute(
        email="candidate@example.com",
        password="secret-password",
        role=ROLE_CANDIDATE,
    )

    stored = db.session.get(User, user.id)
    assert stored is not None
    assert stored.email == "candidate@example.com"
    assert stored.role == ROLE_CANDIDATE
    assert stored.password_hash != "secret-password"

    events = DomainEvent.query.filter_by(
        event_type="UserRegistered",
        aggregate_type="User",
        aggregate_id=str(user.id),
    ).all()
    assert len(events) == 1
    assert events[0].aggregate_version == 1
    assert events[0].payload["email"] == "candidate@example.com"
    assert events[0].payload["role"] == ROLE_CANDIDATE


def test_create_user_command_increments_aggregate_version_per_user(app):
    first = CreateUserCommand().execute(
        email="one@example.com",
        password="secret-password",
        role=ROLE_CANDIDATE,
    )
    second = CreateUserCommand().execute(
        email="two@example.com",
        password="secret-password",
        role=ROLE_HR_RECRUITER,
    )

    first_event = DomainEvent.query.filter_by(aggregate_id=str(first.id)).one()
    second_event = DomainEvent.query.filter_by(aggregate_id=str(second.id)).one()
    assert first_event.aggregate_version == 1
    assert second_event.aggregate_version == 1


def test_get_user_query_returns_user_without_writing(app):
    created = CreateUserCommand().execute(
        email="reader@example.com",
        password="secret-password",
        role=ROLE_CANDIDATE,
    )
    event_count_before = DomainEvent.query.count()
    user_count_before = User.query.count()

    found = GetUserQuery().execute(created.id)

    assert found is not None
    assert found.id == created.id
    assert found.email == "reader@example.com"
    assert DomainEvent.query.count() == event_count_before
    assert User.query.count() == user_count_before
