"""
Verifies F-007 Recruiter applicant list, Application details, and CV-file access.
"""

from io import BytesIO

from backend.app.model.applications.application_status_model import STATUS_ACCEPTED, STATUS_REJECTED
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.extensions import db
from backend.app.model.entities.application_model import Application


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


def _create_open_job(client, **overrides):
    payload = dict(JOB)
    payload.update(overrides)
    created = client.post("/recruiter/jobs", json=payload)
    assert created.status_code == 201
    return created.get_json()["id"]


def _apply_as_candidate(client, job_id, email, text="Submitted snapshot", file=False):
    _register(client, email)
    _login(client, email, MODE_CANDIDATE)
    if file:
        uploaded = client.put(
            "/candidate/cv",
            data={"file": (BytesIO(_pdf_bytes(text)), "resume.pdf")},
            content_type="multipart/form-data",
        )
    else:
        uploaded = client.put("/candidate/cv", json={"text": text})
    assert uploaded.status_code in (200, 201)
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    assert applied.status_code == 201
    body = applied.get_json()
    _logout(client)
    return body


def _assert_no_cv_secrets(body):
    dumped = str(body)
    assert "submitted_cv_storage_path" not in dumped
    assert "storage_path" not in dumped
    assert "SUPABASE_SERVICE_ROLE_KEY" not in dumped
    assert "service_role" not in dumped


def test_anonymous_recruiter_applicant_access_is_rejected(client):
    assert client.get("/recruiter/jobs/1/applications").status_code == 401
    assert client.get("/recruiter/applications/1").status_code == 401
    assert client.get("/recruiter/applications/1/cv-file").status_code == 401


def test_candidate_cannot_access_recruiter_applicant_endpoints(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)

    assert client.get(f"/recruiter/jobs/{job_id}/applications").status_code == 403
    assert client.get(f"/recruiter/applications/{created['id']}").status_code == 403
    assert client.get(f"/recruiter/applications/{created['id']}/cv-file").status_code == 403


def test_recruiter_lists_applications_for_owned_job(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    other_job = _create_open_job(client, title="Other role")
    _logout(client)
    first = _apply_as_candidate(client, job_id, "one@example.com", "First snapshot")
    _apply_as_candidate(client, other_job, "two@example.com", "Other job snapshot")
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/jobs/{job_id}/applications")

    assert response.status_code == 200
    rows = response.get_json()
    assert len(rows) == 1
    assert rows[0]["id"] == first["id"]
    assert rows[0]["candidate_email"] == "one@example.com"
    assert rows[0]["status"] == "submitted"
    assert rows[0]["submitted_cv_source"] == "text"
    assert rows[0]["has_file"] is False
    assert "submitted_cv_text" not in rows[0]
    _assert_no_cv_secrets(rows)


def test_recruiter_list_includes_withdrawn_without_cv_contents(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com", "Secret snapshot")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{created['id']}/withdraw").status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    listed = client.get(f"/recruiter/jobs/{job_id}/applications")
    detail = client.get(f"/recruiter/applications/{created['id']}")

    assert listed.status_code == 200
    row = listed.get_json()[0]
    assert row["status"] == "withdrawn"
    assert row["candidate_email"] == "candidate@example.com"
    assert "submitted_cv_text" not in row
    assert "submitted_cv_source" not in row
    assert "has_file" not in row
    assert detail.status_code == 200
    body = detail.get_json()
    assert body["status"] == "withdrawn"
    assert body["candidate_email"] == "candidate@example.com"
    assert "submitted_cv_text" not in body
    assert "has_file" not in body
    _assert_no_cv_secrets(body)


def test_other_recruiter_cannot_list_or_view_applicants(client):
    _register(client, "owner@example.com")
    _login(client, "owner@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com")
    _register(client, "other@example.com")
    _login(client, "other@example.com", MODE_RECRUITER)

    assert client.get(f"/recruiter/jobs/{job_id}/applications").status_code == 404
    assert client.get(f"/recruiter/applications/{created['id']}").status_code == 404
    assert client.get(f"/recruiter/applications/{created['id']}/cv-file").status_code == 404


def test_recruiter_detail_uses_application_snapshot_not_profile_cv(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com", "Frozen snapshot")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.put("/candidate/cv", json={"text": "Replaced profile"}).status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/applications/{created['id']}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["candidate_email"] == "candidate@example.com"
    assert body["submitted_cv_text"] == "Frozen snapshot"
    assert body["job_title"] == "Backend Engineer"
    assert body["has_file"] is False
    _assert_no_cv_secrets(body)

    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.delete("/candidate/cv").status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    after_delete = client.get(f"/recruiter/applications/{created['id']}")
    assert after_delete.get_json()["submitted_cv_text"] == "Frozen snapshot"


def test_text_cv_has_no_file_access(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/applications/{created['id']}/cv-file")

    assert response.status_code == 404
    assert response.get_json()["error"] == "cv file not found"


def test_file_cv_returns_authorized_signed_url(client, app):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(
        client, job_id, "candidate@example.com", "File snapshot text", file=True
    )
    storage_path = None
    with app.app_context():
        storage_path = Application.query.one().submitted_cv_storage_path
        assert storage_path
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/applications/{created['id']}/cv-file")

    assert response.status_code == 200
    body = response.get_json()
    assert body["expires_in"] == 300
    assert body["url"]
    assert storage_path not in body["url"]
    assert "url" in body
    _assert_no_cv_secrets(body)
    detail = client.get(f"/recruiter/applications/{created['id']}")
    assert detail.get_json()["has_file"] is True
    assert "File snapshot text" in detail.get_json()["submitted_cv_text"]


def test_withdrawn_application_cannot_access_cv_file(client, app):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(
        client, job_id, "candidate@example.com", "Hidden after withdraw", file=True
    )
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{created['id']}/withdraw").status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/applications/{created['id']}/cv-file")

    assert response.status_code == 409
    assert response.get_json()["error"] == "application is withdrawn"
    with app.app_context():
        application = Application.query.one()
        assert application.status == "withdrawn"
        assert "Hidden after withdraw" in application.submitted_cv_text
        assert application.submitted_cv_storage_path


def test_resubmit_restores_recruiter_access_to_new_snapshot(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com", "Old snapshot")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{created['id']}/withdraw").status_code == 200
    assert client.put("/candidate/cv", json={"text": "New snapshot after resubmit"}).status_code == 200
    assert client.post(f"/candidate/jobs/{job_id}/applications").status_code == 200
    _logout(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    detail = client.get(f"/recruiter/applications/{created['id']}")

    assert detail.status_code == 200
    assert detail.get_json()["status"] == "submitted"
    assert detail.get_json()["submitted_cv_text"] == "New snapshot after resubmit"


def test_accepted_or_rejected_remain_readable_without_status_writes(client, app):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = _create_open_job(client)
    _logout(client)
    created = _apply_as_candidate(client, job_id, "candidate@example.com", "Decision snapshot")
    with app.app_context():
        Application.query.one().status = STATUS_ACCEPTED
        db.session.commit()
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    detail = client.get(f"/recruiter/applications/{created['id']}")

    assert detail.status_code == 200
    assert detail.get_json()["status"] == STATUS_ACCEPTED
    assert detail.get_json()["submitted_cv_text"] == "Decision snapshot"
    assert client.post(
        f"/recruiter/applications/{created['id']}/accept"
    ).status_code in (404, 405)
    with app.app_context():
        Application.query.one().status = STATUS_REJECTED
        db.session.commit()
    rejected = client.get(f"/recruiter/applications/{created['id']}")
    assert rejected.get_json()["status"] == STATUS_REJECTED
    assert rejected.get_json()["submitted_cv_text"] == "Decision snapshot"
