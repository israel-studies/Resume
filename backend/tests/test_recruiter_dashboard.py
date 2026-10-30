"""
Verifies F-010 T-053 to T-055: owned Jobs with active-applicant counts on the Recruiter dashboard.
"""

from sqlalchemy import event

from backend.app.model.applications.application_status_model import STATUS_ACCEPTED, STATUS_REJECTED
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.entities.job_model import Job

JOB = {
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _register(client, email, password="secret-password"):
    return client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    return client.post(
        "/auth/login",
        json={"email": email, "password": password, "mode": mode, "remember_me": False},
    )


def _logout(client):
    return client.post("/auth/logout")


def _create_jobs(client, recruiter, titles):
    _register(client, recruiter)
    _login(client, recruiter, MODE_RECRUITER)
    ids = {}
    for title in titles:
        created = client.post("/recruiter/jobs", json=dict(JOB, title=title))
        assert created.status_code == 201
        ids[title] = created.get_json()["id"]
    _logout(client)
    return ids


def _apply(client, job_id, email):
    _register(client, email)
    _login(client, email, MODE_CANDIDATE)
    assert client.put("/candidate/cv", json={"text": f"CV of {email}"}).status_code in (200, 201)
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    assert applied.status_code in (200, 201)
    _logout(client)
    return applied.get_json()["id"]


def _withdraw(client, application_id, email):
    _login(client, email, MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{application_id}/withdraw").status_code == 200
    _logout(client)


def _dashboard(client, recruiter):
    _login(client, recruiter, MODE_RECRUITER)
    response = client.get("/recruiter/dashboard")
    assert response.status_code == 200
    _logout(client)
    return response.get_json()


def _counts(body):
    return {job["title"]: job["applicant_count"] for job in body["jobs"]}


def _set_status(app, application_id, status):
    with app.app_context():
        db.session.get(Application, application_id).status = status
        db.session.commit()


def test_existing_dashboard_fields_are_preserved(client):
    _create_jobs(client, "recruiter@example.com", [])

    body = _dashboard(client, "recruiter@example.com")

    assert body["title"] == "Recruiter Dashboard"
    assert body["email"] == "recruiter@example.com"
    assert body["mode"] == MODE_RECRUITER
    assert body["jobs"] == []
    assert body["summary"] == {"open_jobs": 0, "open_job_applicants": 0}


def test_t053_open_and_closed_jobs_are_listed_with_status(client):
    ids = _create_jobs(client, "recruiter@example.com", ["Open role", "Closed role"])
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{ids['Closed role']}/close").status_code == 200
    _logout(client)

    body = _dashboard(client, "recruiter@example.com")

    statuses = {job["title"]: job["status"] for job in body["jobs"]}
    assert statuses == {"Open role": "open", "Closed role": "closed"}
    assert body["summary"]["open_jobs"] == 1
    job = next(job for job in body["jobs"] if job["title"] == "Open role")
    assert set(job) == {
        "id", "owner_user_id", "title", "description", "requirements",
        "location", "status", "created_at", "updated_at", "applicant_count",
    }


def test_t054_counts_per_job_including_zero(client):
    ids = _create_jobs(client, "recruiter@example.com", ["A", "B", "C"])
    for index in range(3):
        _apply(client, ids["A"], f"a{index}@example.com")
    _apply(client, ids["B"], "b0@example.com")

    body = _dashboard(client, "recruiter@example.com")

    assert _counts(body) == {"A": 3, "B": 1, "C": 0}
    assert body["summary"] == {"open_jobs": 3, "open_job_applicants": 4}


def test_withdrawn_excluded_and_decided_included(client, app):
    ids = _create_jobs(client, "recruiter@example.com", ["Role"])
    withdrawn = _apply(client, ids["Role"], "withdrawn@example.com")
    accepted = _apply(client, ids["Role"], "accepted@example.com")
    rejected = _apply(client, ids["Role"], "rejected@example.com")
    _apply(client, ids["Role"], "submitted@example.com")
    _withdraw(client, withdrawn, "withdrawn@example.com")
    _set_status(app, accepted, STATUS_ACCEPTED)
    _set_status(app, rejected, STATUS_REJECTED)

    body = _dashboard(client, "recruiter@example.com")

    assert _counts(body) == {"Role": 3}
    assert body["summary"]["open_job_applicants"] == 3


def test_withdrawn_then_resubmitted_counts_once(client):
    ids = _create_jobs(client, "recruiter@example.com", ["Role"])
    application_id = _apply(client, ids["Role"], "candidate@example.com")
    _withdraw(client, application_id, "candidate@example.com")
    assert _counts(_dashboard(client, "recruiter@example.com")) == {"Role": 0}

    assert _apply(client, ids["Role"], "candidate@example.com") == application_id

    assert _counts(_dashboard(client, "recruiter@example.com")) == {"Role": 1}


def test_summary_excludes_closed_job_applicants(client):
    ids = _create_jobs(client, "recruiter@example.com", ["Open role", "Closed role"])
    _apply(client, ids["Open role"], "one@example.com")
    _apply(client, ids["Closed role"], "two@example.com")
    _apply(client, ids["Closed role"], "three@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{ids['Closed role']}/close").status_code == 200
    _logout(client)

    body = _dashboard(client, "recruiter@example.com")

    assert _counts(body) == {"Open role": 1, "Closed role": 2}
    assert body["summary"] == {"open_jobs": 1, "open_job_applicants": 1}


def test_recruiters_see_only_their_own_jobs_and_counts(client):
    mine = _create_jobs(client, "mine@example.com", ["Mine"])
    theirs = _create_jobs(client, "theirs@example.com", ["Theirs"])
    _apply(client, mine["Mine"], "one@example.com")
    _apply(client, theirs["Theirs"], "two@example.com")
    _apply(client, theirs["Theirs"], "three@example.com")
    _register(client, "empty@example.com")

    assert _counts(_dashboard(client, "mine@example.com")) == {"Mine": 1}
    assert _counts(_dashboard(client, "theirs@example.com")) == {"Theirs": 2}
    empty = _dashboard(client, "empty@example.com")
    assert empty["jobs"] == []
    assert empty["summary"] == {"open_jobs": 0, "open_job_applicants": 0}


def test_dashboard_exposes_no_candidate_data(client):
    ids = _create_jobs(client, "recruiter@example.com", ["Role"])
    application_id = _apply(client, ids["Role"], "private.candidate@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    raw = client.get("/recruiter/dashboard").get_data(as_text=True)

    for leaked in ("private.candidate@example.com", "CV of", "candidate_user_id", "submitted_cv"):
        assert leaked not in raw
    assert f'"application_id": {application_id}' not in raw


def test_t055_dashboard_is_read_only(client, app):
    ids = _create_jobs(client, "recruiter@example.com", ["Role"])
    _apply(client, ids["Role"], "candidate@example.com")
    with app.app_context():
        before = (
            DomainEvent.query.count(),
            [(a.id, a.status, a.updated_at) for a in Application.query.all()],
            [(j.id, j.status, j.updated_at) for j in Job.query.all()],
            [(e.id, e.status) for e in AiEvaluation.query.all()],
        )
        engine = db.engine
    writes = []

    def record_writes(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split(" ", 1)[0].upper() in ("INSERT", "UPDATE", "DELETE"):
            writes.append(statement)

    _login(client, "recruiter@example.com", MODE_RECRUITER)
    event.listen(engine, "before_cursor_execute", record_writes)
    try:
        assert client.get("/recruiter/dashboard").status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", record_writes)

    assert writes == []
    with app.app_context():
        after = (
            DomainEvent.query.count(),
            [(a.id, a.status, a.updated_at) for a in Application.query.all()],
            [(j.id, j.status, j.updated_at) for j in Job.query.all()],
            [(e.id, e.status) for e in AiEvaluation.query.all()],
        )
    assert after == before


def _dashboard_statement_count(client, app, recruiter):
    with app.app_context():
        engine = db.engine
    statements = []

    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    _login(client, recruiter, MODE_RECRUITER)
    event.listen(engine, "before_cursor_execute", record)
    try:
        assert client.get("/recruiter/dashboard").status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", record)
    _logout(client)
    return len(statements)


def test_dashboard_query_count_does_not_grow_with_jobs(client, app):
    small = _create_jobs(client, "small@example.com", ["Only"])
    large = _create_jobs(client, "large@example.com", [f"Job {n}" for n in range(5)])
    _apply(client, small["Only"], "s0@example.com")
    for index, job_id in enumerate(large.values()):
        _apply(client, job_id, f"l{index}@example.com")

    assert _dashboard_statement_count(client, app, "small@example.com") == _dashboard_statement_count(
        client, app, "large@example.com"
    )
