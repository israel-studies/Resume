"""
Verifies F-006 Candidate application list, withdraw, and resubmit.
"""

from io import BytesIO

from backend.app.model.applications.application_status_model import (
    STATUS_ACCEPTED,
    STATUS_REJECTED,
    STATUS_WITHDRAWN,
)
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.cv_model import CV
from backend.app.model.entities.domain_event_model import DomainEvent


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _pdf_bytes(text="Hello candidate"):
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 12 Tf 72 720 Td ({safe}) Tj ET\n"
    objects = [
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n",
        b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n",
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n",
        (
            f"4 0 obj<</Length {len(content)}>>stream\n{content}endstream\nendobj\n"
        ).encode("latin-1"),
        b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n",
    ]
    header = b"%PDF-1.4\n"
    body = header
    offsets = [0]
    for obj in objects:
        offsets.append(len(body))
        body += obj
    xref_pos = len(body)
    xref = [b"xref\n0 6\n0000000000 65535 f \n"]
    for offset in offsets[1:]:
        xref.append(f"{offset:010d} 00000 n \n".encode("ascii"))
    trailer = f"trailer<</Size 6/Root 1 0 R>>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
        "ascii"
    )
    return body + b"".join(xref) + trailer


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


def _logout(client):
    return client.post("/auth/logout")


def _candidate_session(client, email="candidate@example.com"):
    _register(client, email)
    return _login(client, email, MODE_CANDIDATE)


def _recruiter_session(client, email="recruiter@example.com"):
    _register(client, email)
    return _login(client, email, MODE_RECRUITER)


def _create_open_job(client, **overrides):
    payload = dict(JOB)
    payload.update(overrides)
    created = client.post("/recruiter/jobs", json=payload)
    assert created.status_code == 201
    return created.get_json()["id"]


def _open_job_for_candidate(client):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    _logout(client)
    return job_id


def _save_text_cv(client, text="Python developer resume"):
    response = client.put("/candidate/cv", json={"text": text})
    assert response.status_code in (200, 201)
    return response


def _save_file_cv(client, text="Python file resume", filename="cv.pdf"):
    response = client.put(
        "/candidate/cv",
        data={"file": (BytesIO(_pdf_bytes(text)), filename)},
        content_type="multipart/form-data",
    )
    assert response.status_code in (200, 201)
    return response


def _apply(client, job_id):
    return client.post(f"/candidate/jobs/{job_id}/applications")


def _withdraw(client, application_id):
    return client.post(f"/candidate/applications/{application_id}/withdraw")


def test_unauthenticated_tracking_access_is_rejected(client):
    assert client.get("/candidate/applications").status_code == 401
    assert client.post("/candidate/applications/1/withdraw").status_code == 401


def test_recruiter_cannot_list_or_withdraw_candidate_applications(client):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client)
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    assert client.get("/candidate/applications").status_code == 403
    assert _withdraw(client, application_id).status_code == 403


def test_candidate_lists_only_own_applications(client):
    _recruiter_session(client)
    first_job = _create_open_job(client, title="First role")
    second_job = _create_open_job(client, title="Second role")
    _logout(client)

    _candidate_session(client, "owner@example.com")
    _save_text_cv(client, "Owner resume")
    first = _apply(client, first_job)
    assert first.status_code == 201
    _logout(client)

    _candidate_session(client, "other@example.com")
    _save_text_cv(client, "Other resume")
    second = _apply(client, second_job)
    assert second.status_code == 201
    listed = client.get("/candidate/applications")

    assert listed.status_code == 200
    rows = listed.get_json()
    assert len(rows) == 1
    assert rows[0]["id"] == second.get_json()["id"]
    assert rows[0]["job_title"] == "Second role"
    assert rows[0]["job_location"] == "Tel Aviv"
    assert rows[0]["job_status"] == "open"
    assert rows[0]["status"] == "submitted"
    assert "submitted_cv_text" not in rows[0]
    assert "candidate_user_id" not in rows[0]
    assert "submitted_cv_storage_path" not in rows[0]


def test_candidate_list_includes_withdrawn_and_closed_job_applications(client):
    _recruiter_session(client)
    open_job = _create_open_job(client, title="Open role")
    later_closed = _create_open_job(client, title="Later closed")
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client)
    first = _apply(client, open_job)
    second = _apply(client, later_closed)
    assert first.status_code == 201
    assert second.status_code == 201
    withdrawn = _withdraw(client, first.get_json()["id"])
    assert withdrawn.status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{later_closed}/close").status_code == 200
    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    listed = client.get("/candidate/applications")

    assert listed.status_code == 200
    rows = {row["job_id"]: row for row in listed.get_json()}
    assert rows[open_job]["status"] == "withdrawn"
    assert rows[open_job]["job_status"] == "open"
    assert rows[later_closed]["status"] == "submitted"
    assert rows[later_closed]["job_status"] == "closed"


def test_list_displays_stored_accepted_or_rejected_status(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client)
    created = _apply(client, job_id)
    assert created.status_code == 201
    with app.app_context():
        application = Application.query.one()
        application.status = STATUS_ACCEPTED
        db.session.commit()

    listed = client.get("/candidate/applications")

    assert listed.status_code == 200
    assert listed.get_json()[0]["status"] == STATUS_ACCEPTED


def test_candidate_withdraws_submitted_application(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Keep this snapshot")
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]

    response = _withdraw(client, application_id)

    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == application_id
    assert body["status"] == "withdrawn"
    assert body["submitted_cv_text"] == "Keep this snapshot"
    with app.app_context():
        application = Application.query.one()
        assert application.id == application_id
        assert application.status == STATUS_WITHDRAWN
        assert application.submitted_cv_text == "Keep this snapshot"
        events = DomainEvent.query.filter_by(
            event_type="ApplicationWithdrawn",
            aggregate_type="Application",
            aggregate_id=str(application_id),
        ).all()
        assert len(events) == 1
        assert events[0].payload["job_id"] == job_id
        assert events[0].payload["previous_status"] == "submitted"
        assert "submitted_cv_text" not in events[0].payload


def test_cannot_withdraw_another_candidates_application(client):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client, "owner@example.com")
    _save_text_cv(client)
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]
    _logout(client)
    _candidate_session(client, "other@example.com")

    response = _withdraw(client, application_id)

    assert response.status_code == 404
    assert response.get_json()["error"] == "application not found"


def test_accepted_or_rejected_cannot_be_withdrawn(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client)
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]

    for status in (STATUS_ACCEPTED, STATUS_REJECTED):
        with app.app_context():
            application = Application.query.one()
            application.status = status
            db.session.commit()

        response = _withdraw(client, application_id)

        assert response.status_code == 409
        assert response.get_json()["error"] == "application is not withdrawable"
        with app.app_context():
            assert Application.query.one().status == status


def test_candidate_may_withdraw_after_job_is_closed(client, app):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client, "Still withdrawable")
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 200
    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    response = _withdraw(client, application_id)

    assert response.status_code == 200
    assert response.get_json()["status"] == "withdrawn"
    with app.app_context():
        assert Application.query.one().submitted_cv_text == "Still withdrawable"


def test_resubmit_reuses_same_row_and_current_cv(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "First snapshot")
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]
    first_created_at = created.get_json()["created_at"]
    assert _withdraw(client, application_id).status_code == 200
    _save_text_cv(client, "Fresh current CV")

    response = _apply(client, job_id)

    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == application_id
    assert body["status"] == "submitted"
    assert body["submitted_cv_text"] == "Fresh current CV"
    assert body["created_at"] == first_created_at
    with app.app_context():
        assert Application.query.count() == 1
        application = Application.query.one()
        assert application.id == application_id
        assert application.submitted_cv_text == "Fresh current CV"
        events = DomainEvent.query.filter_by(event_type="ApplicationResubmitted").all()
        assert len(events) == 1
        assert events[0].payload["job_id"] == job_id
        assert "submitted_cv_text" not in events[0].payload


def test_resubmit_without_current_cv_is_rejected(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Original")
    created = _apply(client, job_id)
    assert _withdraw(client, created.get_json()["id"]).status_code == 200
    assert client.delete("/candidate/cv").status_code == 200

    response = _apply(client, job_id)

    assert response.status_code == 400
    assert response.get_json()["error"] == "cv not found"
    with app.app_context():
        assert Application.query.one().status == STATUS_WITHDRAWN
        assert Application.query.one().submitted_cv_text == "Original"


def test_resubmit_to_closed_job_is_rejected(client, app):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client, "Before close")
    created = _apply(client, job_id)
    assert _withdraw(client, created.get_json()["id"]).status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 200
    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    _save_text_cv(client, "Should not copy")

    response = _apply(client, job_id)

    assert response.status_code == 409
    assert response.get_json()["error"] == "job is closed"
    with app.app_context():
        application = Application.query.one()
        assert application.status == STATUS_WITHDRAWN
        assert application.submitted_cv_text == "Before close"


def test_other_candidate_cannot_resubmit_application(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client, "owner@example.com")
    _save_text_cv(client, "Owner snapshot")
    created = _apply(client, job_id)
    assert _withdraw(client, created.get_json()["id"]).status_code == 200
    _logout(client)
    _candidate_session(client, "other@example.com")
    _save_text_cv(client, "Other CV")

    response = _apply(client, job_id)

    assert response.status_code == 201
    with app.app_context():
        assert Application.query.count() == 2
        owner = Application.query.filter_by(job_id=job_id).order_by(Application.id).first()
        assert owner.status == STATUS_WITHDRAWN
        assert owner.submitted_cv_text == "Owner snapshot"


def test_file_resubmit_replaces_application_owned_object(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_file_cv(client, "First file snapshot", "one.pdf")
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]
    with app.app_context():
        old_path = Application.query.one().submitted_cv_storage_path
        assert old_path
    assert _withdraw(client, application_id).status_code == 200
    _save_file_cv(client, "Second file snapshot", "two.pdf")

    response = _apply(client, job_id)

    assert response.status_code == 200
    with app.app_context():
        application = Application.query.one()
        assert application.id == application_id
        assert "Second file snapshot" in application.submitted_cv_text
        assert application.submitted_cv_storage_path != old_path
        assert application.submitted_cv_storage_path.startswith("applications/")
        storage = app.config["CV_OBJECT_STORAGE"]
        assert old_path not in storage.objects
        assert storage.objects[application.submitted_cv_storage_path]
        assert application.submitted_cv_storage_path != CV.query.one().storage_path
