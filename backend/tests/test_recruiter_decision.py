"""
Verifies F-009 T-049 to T-052: the owning Recruiter's final accept/reject decision.
"""

from sqlalchemy import event
from sqlalchemy.dialects import postgresql

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands.claim_ai_evaluation_model import ClaimAiEvaluationCommand
from backend.app.model.commands.complete_ai_evaluation_model import CompleteAiEvaluationCommand
from backend.app.model.commands.update_application_status_model import owned_application_for_update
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
DECISION_EVENTS = ("ApplicationAccepted", "ApplicationRejected")


def _register(client, email, password="secret-password"):
    return client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    return client.post(
        "/auth/login",
        json={"email": email, "password": password, "mode": mode, "remember_me": False},
    )


def _logout(client):
    return client.post("/auth/logout")


def _setup_application(client, text="Python developer with SQL"):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    _logout(client)
    _register(client, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.put("/candidate/cv", json={"text": text}).status_code in (200, 201)
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    assert applied.status_code == 201
    _logout(client)
    return job_id, applied.get_json()["id"]


def _decide(client, application_id, status):
    return client.post(f"/recruiter/applications/{application_id}/status", json={"status": status})


def _decision_events(app):
    with app.app_context():
        return DomainEvent.query.filter(DomainEvent.event_type.in_(DECISION_EVENTS)).all()


def _snapshot_state(app):
    with app.app_context():
        application = Application.query.one()
        return {
            "snapshot_version": application.snapshot_version,
            "submitted_cv_text": application.submitted_cv_text,
            "submitted_cv_source": application.submitted_cv_source,
            "evaluations": [
                (e.id, e.snapshot_version, e.status, e.score, e.summary, e.snapshot_text)
                for e in AiEvaluation.query.order_by(AiEvaluation.id).all()
            ],
        }


def _complete_evaluation(app, score):
    with app.app_context():
        claimed = ClaimAiEvaluationCommand().execute(AiEvaluation.query.one().id)
        CompleteAiEvaluationCommand().execute(
            claimed.id, score=score, summary="Advisory", strengths=["Python"], gaps=[], evidence=[]
        )


def test_t049_owner_accepts_submitted_application(client, app):
    _job_id, application_id = _setup_application(client)
    before = _snapshot_state(app)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = _decide(client, application_id, "accepted")

    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "accepted"
    assert body["submitted_cv_text"] == before["submitted_cv_text"]
    assert body["ai_evaluation"]["status"] == "pending"
    events = _decision_events(app)
    assert [e.event_type for e in events] == ["ApplicationAccepted"]
    with app.app_context():
        recruiter_id = User.query.filter_by(email="recruiter@example.com").one().id
    assert events[0].aggregate_type == "Application"
    assert events[0].aggregate_id == str(application_id)
    assert events[0].payload["previous_status"] == "submitted"
    assert events[0].payload["status"] == "accepted"
    assert events[0].payload["snapshot_version"] == 1
    assert events[0].payload["recruiter_user_id"] == recruiter_id
    assert _snapshot_state(app) == before
    with app.app_context():
        assert Application.query.one().status == "accepted"


def test_t050_owner_rejects_submitted_application(client, app):
    _job_id, application_id = _setup_application(client)
    before = _snapshot_state(app)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = _decide(client, application_id, "rejected")

    assert response.status_code == 200
    assert response.get_json()["status"] == "rejected"
    assert [e.event_type for e in _decision_events(app)] == ["ApplicationRejected"]
    assert _snapshot_state(app) == before


def test_t051_candidate_and_anonymous_cannot_decide(client, app):
    _job_id, application_id = _setup_application(client)

    assert _decide(client, application_id, "accepted").status_code == 401
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert _decide(client, application_id, "accepted").status_code == 403
    assert _decide(client, application_id, "rejected").status_code == 403

    assert _decision_events(app) == []
    with app.app_context():
        assert Application.query.one().status == "submitted"


def test_candidate_cannot_decide_even_on_job_they_own(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_CANDIDATE)

    assert _decide(client, application_id, "accepted").status_code == 403
    assert _decision_events(app) == []


def test_other_recruiter_and_unknown_application_get_404(client, app):
    _job_id, application_id = _setup_application(client)
    _register(client, "other@example.com")
    _login(client, "other@example.com", MODE_RECRUITER)

    assert _decide(client, application_id, "accepted").status_code == 404
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert _decide(client, 9999, "accepted").status_code == 404

    assert _decision_events(app) == []
    with app.app_context():
        assert Application.query.one().status == "submitted"


def test_invalid_decision_values_return_400(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    url = f"/recruiter/applications/{application_id}/status"

    for payload in ({}, {"status": "submitted"}, {"status": "withdrawn"}, {"status": "ACCEPTED"},
                    {"status": ["accepted"]}, {"status": None}, ["accepted"]):
        response = client.post(url, json=payload)
        assert response.status_code == 400, payload
        assert response.get_json()["error"] == "invalid decision"
    assert client.post(url, data="not json", content_type="text/plain").status_code == 400

    assert _decision_events(app) == []
    with app.app_context():
        assert Application.query.one().status == "submitted"


def test_repeated_and_conflicting_decisions_return_409_without_new_events(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    assert _decide(client, application_id, "accepted").status_code == 200
    repeated = _decide(client, application_id, "accepted")
    conflicting = _decide(client, application_id, "rejected")

    assert repeated.status_code == 409
    assert repeated.get_json()["error"] == "application is not decidable"
    assert conflicting.status_code == 409
    assert [e.event_type for e in _decision_events(app)] == ["ApplicationAccepted"]
    with app.app_context():
        assert Application.query.one().status == "accepted"


def test_rejected_application_cannot_be_accepted_later(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    assert _decide(client, application_id, "rejected").status_code == 200
    assert _decide(client, application_id, "accepted").status_code == 409
    assert _decide(client, application_id, "rejected").status_code == 409
    assert [e.event_type for e in _decision_events(app)] == ["ApplicationRejected"]


def test_withdrawn_application_is_not_decidable(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{application_id}/withdraw").status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    assert _decide(client, application_id, "accepted").status_code == 409
    assert _decision_events(app) == []
    with app.app_context():
        assert Application.query.one().status == "withdrawn"


def test_t052_recruiter_may_disagree_with_high_ai_score(client, app):
    _job_id, application_id = _setup_application(client)
    _complete_evaluation(app, score=95.0)
    before = _snapshot_state(app)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = _decide(client, application_id, "rejected")

    assert response.status_code == 200
    assert response.get_json()["status"] == "rejected"
    assert response.get_json()["ai_evaluation"]["score"] == 95.0
    assert _snapshot_state(app) == before


def test_recruiter_may_accept_despite_low_ai_score(client, app):
    _job_id, application_id = _setup_application(client)
    _complete_evaluation(app, score=10.0)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = _decide(client, application_id, "accepted")

    assert response.status_code == 200
    assert response.get_json()["ai_evaluation"]["score"] == 10.0


def test_late_ai_completion_does_not_change_decision(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert _decide(client, application_id, "accepted").status_code == 200

    _complete_evaluation(app, score=5.0)

    with app.app_context():
        assert Application.query.one().status == "accepted"
        assert AiEvaluation.query.one().status == "completed"
    assert [e.event_type for e in _decision_events(app)] == ["ApplicationAccepted"]


def test_closed_job_application_is_still_decidable(client, app):
    job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 200

    assert _decide(client, application_id, "rejected").status_code == 200


def test_candidate_cannot_change_decided_application(client, app):
    job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert _decide(client, application_id, "accepted").status_code == 200
    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    assert client.post(f"/candidate/applications/{application_id}/withdraw").status_code == 409
    assert client.post(f"/candidate/jobs/{job_id}/application/cv").status_code == 409
    assert client.post(f"/candidate/jobs/{job_id}/applications").status_code != 200
    detail = client.get(f"/candidate/applications/{application_id}")
    assert detail.get_json()["status"] == "accepted"
    with app.app_context():
        assert Application.query.one().status == "accepted"
        assert Application.query.one().snapshot_version == 1


def test_status_write_is_conditional_when_a_concurrent_writer_wins(client, app):
    """Simulates another transaction changing status between the read and the write."""
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    def concurrent_withdraw(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("UPDATE APPLICATIONS"):
            cursor.execute("UPDATE applications SET status = 'withdrawn'")

    with app.app_context():
        engine = db.engine
    event.listen(engine, "before_cursor_execute", concurrent_withdraw)
    try:
        response = _decide(client, application_id, "accepted")
    finally:
        event.remove(engine, "before_cursor_execute", concurrent_withdraw)

    assert response.status_code == 409
    assert _decision_events(app) == []


def test_decision_lookup_locks_application_row_on_postgresql(app):
    with app.app_context():
        statement = owned_application_for_update(1, 1).statement
        sql = str(statement.compile(dialect=postgresql.dialect()))

    assert "FOR UPDATE OF applications" in sql
    assert "jobs.owner_user_id" in sql
