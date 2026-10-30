"""
Verifies F-002 recruiter job create, list, view, edit, close, and ownership.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.extensions import db
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.entities.job_model import Job


def _register(client, email, password="secret-password"):
    return client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    return client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
            "mode": mode,
            "remember_me": False,
        },
    )


def _job_payload(**overrides):
    payload = {
        "title": "Backend Engineer",
        "description": "Build the recruitment API.",
        "requirements": "Python and SQL experience.",
        "location": "Tel Aviv",
    }
    payload.update(overrides)
    return payload


def _recruiter_session(client, email="recruiter@example.com"):
    _register(client, email)
    _login(client, email, MODE_RECRUITER)


def _create_job(client, **overrides):
    return client.post("/recruiter/jobs", json=_job_payload(**overrides))


def test_recruiter_creates_valid_job(client, app):
    _recruiter_session(client)

    response = _create_job(client)

    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "Backend Engineer"
    assert body["description"] == "Build the recruitment API."
    assert body["requirements"] == "Python and SQL experience."
    assert body["location"] == "Tel Aviv"
    assert body["status"] == "open"
    assert "owner_user_id" in body

    with app.app_context():
        job = Job.query.one()
        assert job.owner_user_id == body["owner_user_id"]
        assert job.location == "Tel Aviv"
        events = DomainEvent.query.filter_by(
            event_type="JobCreated",
            aggregate_type="Job",
            aggregate_id=str(job.id),
        ).all()
        assert len(events) == 1
        assert events[0].payload["title"] == "Backend Engineer"
        assert events[0].payload["owner_user_id"] == job.owner_user_id


def test_create_job_ignores_client_owner_and_status(client, app):
    _recruiter_session(client)
    me = client.get("/auth/me").get_json()

    response = _create_job(
        client,
        owner_user_id=999,
        status="closed",
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["owner_user_id"] == me["id"]
    assert body["status"] == "open"
    with app.app_context():
        job = Job.query.one()
        assert job.owner_user_id == me["id"]
        assert job.status == "open"


def test_candidate_cannot_create_job(client, app):
    _register(client, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    response = _create_job(client)

    assert response.status_code == 403
    with app.app_context():
        assert Job.query.count() == 0


def test_missing_required_job_fields_are_rejected(client, app):
    _recruiter_session(client)

    response = client.post(
        "/recruiter/jobs",
        json={"title": "Only title"},
    )

    assert response.status_code == 400
    with app.app_context():
        assert Job.query.count() == 0


def test_unauthenticated_job_access_is_rejected(client):
    assert client.post("/recruiter/jobs", json=_job_payload()).status_code == 401
    assert client.get("/recruiter/jobs").status_code == 401


def test_recruiter_lists_own_jobs(client):
    _recruiter_session(client)
    _create_job(client, title="First role", location="Haifa")
    _create_job(client, title="Second role", location="Jerusalem")

    response = client.get("/recruiter/jobs")

    assert response.status_code == 200
    titles = {job["title"] for job in response.get_json()}
    assert titles == {"First role", "Second role"}


def test_recruiter_lists_only_own_jobs(client):
    _recruiter_session(client, "owner@example.com")
    created = _create_job(client, title="Owned job")
    assert created.status_code == 201
    client.post("/auth/logout")

    _recruiter_session(client, "other@example.com")
    _create_job(client, title="Other job")

    response = client.get("/recruiter/jobs")

    assert response.status_code == 200
    jobs = response.get_json()
    assert [job["title"] for job in jobs] == ["Other job"]


def test_recruiter_views_own_job(client):
    _recruiter_session(client)
    created = _create_job(client).get_json()

    response = client.get(f"/recruiter/jobs/{created['id']}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == created["id"]
    assert body["location"] == "Tel Aviv"
    assert body["requirements"] == "Python and SQL experience."


def test_recruiter_cannot_manage_another_users_job(client):
    _recruiter_session(client, "owner@example.com")
    job_id = _create_job(client).get_json()["id"]
    client.post("/auth/logout")

    _recruiter_session(client, "intruder@example.com")

    assert client.get(f"/recruiter/jobs/{job_id}").status_code == 404
    assert client.patch(
        f"/recruiter/jobs/{job_id}",
        json=_job_payload(title="Hijacked"),
    ).status_code == 404
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 404
    assert client.post(f"/recruiter/jobs/{job_id}/reopen").status_code == 404


def test_recruiter_edits_own_job(client, app):
    _recruiter_session(client)
    job_id = _create_job(client).get_json()["id"]

    response = client.patch(
        f"/recruiter/jobs/{job_id}",
        json=_job_payload(
            title="Updated title",
            description="Updated description",
            requirements="Updated requirements",
            location="Remote",
        ),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["title"] == "Updated title"
    assert body["location"] == "Remote"
    with app.app_context():
        job = db.session.get(Job, job_id)
        assert job.title == "Updated title"
        assert job.location == "Remote"
        events = DomainEvent.query.filter_by(event_type="JobUpdated").all()
        assert len(events) == 1
        assert "title" in events[0].payload["fields"]
        assert "location" in events[0].payload["fields"]


def test_recruiter_closes_own_job(client, app):
    _recruiter_session(client)
    job_id = _create_job(client).get_json()["id"]

    response = client.post(f"/recruiter/jobs/{job_id}/close")

    assert response.status_code == 200
    assert response.get_json()["status"] == "closed"
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 409
    with app.app_context():
        assert db.session.get(Job, job_id).status == "closed"
        assert DomainEvent.query.filter_by(event_type="JobClosed").count() == 1


def test_recruiter_reopens_own_job(client, app):
    _recruiter_session(client)
    job_id = _create_job(client).get_json()["id"]
    client.post(f"/recruiter/jobs/{job_id}/close")

    response = client.post(f"/recruiter/jobs/{job_id}/reopen")

    assert response.status_code == 200
    assert response.get_json()["status"] == "open"
    assert client.post(f"/recruiter/jobs/{job_id}/reopen").status_code == 409
    with app.app_context():
        assert db.session.get(Job, job_id).status == "open"
        assert DomainEvent.query.filter_by(event_type="JobReopened").count() == 1
