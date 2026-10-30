"""
Verifies Candidate withdrawal cannot overwrite a Recruiter decision, and both writes stay atomic with their events.
"""

import pytest
from sqlalchemy import event

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands import update_application_status_model as update_application_status
from backend.app.model.commands import withdraw_application_model as withdraw_application
from backend.app.model.commands.update_application_status_model import UpdateApplicationStatusCommand
from backend.app.model.commands.withdraw_application_model import WithdrawApplicationCommand
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.entities.user_model import User

JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}
STATUS_EVENTS = ("ApplicationWithdrawn", "ApplicationAccepted", "ApplicationRejected")


def _register(client, email, password="secret-password"):
    return client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    return client.post(
        "/auth/login",
        json={"email": email, "password": password, "mode": mode, "remember_me": False},
    )


def _logout(client):
    return client.post("/auth/logout")


def _setup_application(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    _logout(client)
    _register(client, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.put("/candidate/cv", json={"text": "Python developer"}).status_code in (200, 201)
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    assert applied.status_code == 201
    _logout(client)
    return applied.get_json()["id"]


def _withdraw(client, application_id):
    return client.post(f"/candidate/applications/{application_id}/withdraw")


def _status_events(app):
    with app.app_context():
        return [
            e.event_type
            for e in DomainEvent.query.filter(DomainEvent.event_type.in_(STATUS_EVENTS))
            .order_by(DomainEvent.id)
            .all()
        ]


def _state(app):
    with app.app_context():
        application = Application.query.one()
        return {
            "status": application.status,
            "snapshot_version": application.snapshot_version,
            "submitted_cv_text": application.submitted_cv_text,
            "evaluations": [(e.id, e.status) for e in AiEvaluation.query.order_by(AiEvaluation.id).all()],
            "events": DomainEvent.query.count(),
        }


def _user_id(app, email):
    with app.app_context():
        return User.query.filter_by(email=email).one().id


def test_normal_withdrawal_records_one_event_and_cancels_open_evaluation(client, app):
    application_id = _setup_application(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    response = _withdraw(client, application_id)

    assert response.status_code == 200
    assert response.get_json()["status"] == "withdrawn"
    assert _status_events(app) == ["ApplicationWithdrawn"]
    with app.app_context():
        withdrawn = DomainEvent.query.filter_by(event_type="ApplicationWithdrawn").one()
        assert withdrawn.payload == {
            "candidate_user_id": _user_id(app, "candidate@example.com"),
            "job_id": Application.query.one().job_id,
            "previous_status": "submitted",
        }
        assert Application.query.one().snapshot_version == 1
        assert AiEvaluation.query.one().status == "cancelled"


@pytest.mark.parametrize("decision", ["accepted", "rejected"])
def test_withdrawal_after_decision_returns_409_without_changes(client, app, decision):
    application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(
        f"/recruiter/applications/{application_id}/status", json={"status": decision}
    ).status_code == 200
    _logout(client)
    before = _state(app)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    response = _withdraw(client, application_id)

    assert response.status_code == 409
    assert response.get_json()["error"] == "application is not withdrawable"
    assert _state(app) == before
    assert before["status"] == decision


def test_concurrent_decision_before_withdraw_write_returns_409(client, app):
    """A decision lands after the withdraw status check but before its write.

    The injected write shares the request transaction, so the rollback also
    reverts it. The assertion is that withdrawal did not win and wrote no event.
    """
    application_id = _setup_application(client)
    before = _state(app)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    def concurrent_accept(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("UPDATE APPLICATIONS"):
            cursor.execute("UPDATE applications SET status = 'accepted'")

    with app.app_context():
        engine = db.engine
    event.listen(engine, "before_cursor_execute", concurrent_accept)
    try:
        response = _withdraw(client, application_id)
    finally:
        event.remove(engine, "before_cursor_execute", concurrent_accept)

    assert response.status_code == 409
    assert _status_events(app) == []
    assert _state(app) == before


def test_withdraw_authorization_is_unchanged(client, app):
    application_id = _setup_application(client)

    assert _withdraw(client, application_id).status_code == 401
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert _withdraw(client, application_id).status_code == 403
    _logout(client)
    _register(client, "other@example.com")
    _login(client, "other@example.com", MODE_CANDIDATE)
    assert _withdraw(client, application_id).status_code == 404

    assert _status_events(app) == []
    assert _state(app)["status"] == "submitted"


def test_decision_after_withdrawal_returns_409(client, app):
    application_id = _setup_application(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert _withdraw(client, application_id).status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.post(
        f"/recruiter/applications/{application_id}/status", json={"status": "accepted"}
    )

    assert response.status_code == 409
    assert _status_events(app) == ["ApplicationWithdrawn"]
    assert _state(app)["status"] == "withdrawn"


def _fail_event(*args, **kwargs):
    raise RuntimeError("event store unavailable")


def test_withdraw_status_rolls_back_when_event_append_fails(client, app, monkeypatch):
    application_id = _setup_application(client)
    before = _state(app)
    candidate_id = _user_id(app, "candidate@example.com")
    monkeypatch.setattr(withdraw_application, "append_event", _fail_event)

    with app.app_context():
        with pytest.raises(RuntimeError):
            WithdrawApplicationCommand().execute(candidate_id, application_id)
        db.session.rollback()

    assert _state(app) == before


def test_decision_status_rolls_back_when_event_append_fails(client, app, monkeypatch):
    application_id = _setup_application(client)
    before = _state(app)
    recruiter_id = _user_id(app, "recruiter@example.com")
    monkeypatch.setattr(update_application_status, "append_event", _fail_event)

    with app.app_context():
        with pytest.raises(RuntimeError):
            UpdateApplicationStatusCommand().execute(recruiter_id, application_id, "accepted")
        db.session.rollback()

    assert _state(app) == before
