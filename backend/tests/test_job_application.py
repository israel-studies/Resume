"""
Verifies F-005 Candidate job application submit, snapshot isolation, and updates.
"""

from io import BytesIO

import pytest
from sqlalchemy.exc import IntegrityError

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.applications.application_status_model import STATUS_ACCEPTED, STATUS_REJECTED
from backend.app.model.cvs.cv_object_storage_model import ObjectStorageError, SupabaseObjectStorage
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


def _update_cv(client, job_id):
    return client.post(f"/candidate/jobs/{job_id}/application/cv")


def test_unauthenticated_application_access_is_rejected(client):
    assert client.post("/candidate/jobs/1/applications").status_code == 401
    assert client.get("/candidate/jobs/1/application").status_code == 401
    assert client.post("/candidate/jobs/1/application/cv").status_code == 401
    assert client.get("/candidate/applications/1").status_code == 401


def test_recruiter_cannot_submit_or_read_candidate_applications(client):
    _recruiter_session(client)
    job_id = _create_open_job(client)

    assert client.post(f"/candidate/jobs/{job_id}/applications").status_code == 403
    assert client.get(f"/candidate/jobs/{job_id}/application").status_code == 403
    assert client.post(f"/candidate/jobs/{job_id}/application/cv").status_code == 403
    assert client.get("/candidate/applications/1").status_code == 403


def test_apply_without_current_cv_is_rejected(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)

    response = _apply(client, job_id)

    assert response.status_code == 400
    assert response.get_json()["error"] == "cv not found"
    with app.app_context():
        assert Application.query.count() == 0


def test_candidate_applies_to_open_job_with_current_cv(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Snapshot resume text")

    response = _apply(client, job_id)

    assert response.status_code == 201
    body = response.get_json()
    assert body["job_id"] == job_id
    assert body["status"] == "submitted"
    assert body["submitted_cv_source"] == "text"
    assert body["submitted_cv_text"] == "Snapshot resume text"
    assert "submitted_cv_updated_at" in body
    assert "candidate_user_id" not in body
    assert "submitted_cv_storage_path" not in body
    with app.app_context():
        application = Application.query.one()
        assert application.job_id == job_id
        assert application.submitted_cv_text == "Snapshot resume text"
        events = DomainEvent.query.filter_by(
            event_type="ApplicationSubmitted",
            aggregate_type="Application",
            aggregate_id=str(application.id),
        ).all()
        assert len(events) == 1
        assert events[0].payload["job_id"] == job_id
        assert "text" not in events[0].payload
        assert "submitted_cv_text" not in events[0].payload


def test_apply_to_missing_job_is_rejected(client, app):
    _candidate_session(client)
    _save_text_cv(client)

    response = _apply(client, 9999)

    assert response.status_code == 404
    assert response.get_json()["error"] == "job not found"
    with app.app_context():
        assert Application.query.count() == 0


def test_apply_to_closed_job_is_rejected(client, app):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    closed = client.post(f"/recruiter/jobs/{job_id}/close")
    assert closed.status_code == 200
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client)

    response = _apply(client, job_id)

    assert response.status_code == 409
    assert response.get_json()["error"] == "job is closed"
    with app.app_context():
        assert Application.query.count() == 0


def test_other_candidate_cannot_read_application(client):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client, "owner@example.com")
    _save_text_cv(client)
    created = _apply(client, job_id)
    assert created.status_code == 201
    application_id = created.get_json()["id"]
    _logout(client)

    _candidate_session(client, "other@example.com")
    response = client.get(f"/candidate/applications/{application_id}")

    assert response.status_code == 404
    assert response.get_json()["error"] == "application not found"


def test_owner_can_read_own_application(client):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Owned snapshot")
    created = _apply(client, job_id)
    application_id = created.get_json()["id"]

    by_id = client.get(f"/candidate/applications/{application_id}")
    by_job = client.get(f"/candidate/jobs/{job_id}/application")

    assert by_id.status_code == 200
    assert by_id.get_json()["id"] == application_id
    assert by_id.get_json()["submitted_cv_text"] == "Owned snapshot"
    assert by_job.status_code == 200
    assert by_job.get_json()["id"] == application_id


def test_second_apply_does_not_insert_another_row(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client)
    first = _apply(client, job_id)
    second = _apply(client, job_id)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.get_json()["error"] == "application already exists"
    with app.app_context():
        assert Application.query.count() == 1
        assert DomainEvent.query.filter_by(event_type="ApplicationSubmitted").count() == 1


def test_unique_constraint_rejects_duplicate_candidate_job_pair(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client)
    created = _apply(client, job_id)
    assert created.status_code == 201

    with app.app_context():
        existing = Application.query.one()
        db.session.add(
            Application(
                candidate_user_id=existing.candidate_user_id,
                job_id=existing.job_id,
                status="submitted",
                submitted_cv_source="text",
                submitted_cv_text="Duplicate",
                submitted_cv_updated_at=existing.submitted_cv_updated_at,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
        assert Application.query.count() == 1


def test_profile_cv_replace_does_not_change_application_snapshot(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Original snapshot")
    created = _apply(client, job_id)
    assert created.status_code == 201

    replaced = client.put("/candidate/cv", json={"text": "Replaced profile CV"})
    assert replaced.status_code == 200

    current = client.get(f"/candidate/jobs/{job_id}/application")
    assert current.status_code == 200
    assert current.get_json()["submitted_cv_text"] == "Original snapshot"
    with app.app_context():
        assert Application.query.one().submitted_cv_text == "Original snapshot"


def test_explicit_snapshot_update_copies_current_cv(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "First snapshot")
    created = _apply(client, job_id)
    first_updated_at = created.get_json()["submitted_cv_updated_at"]
    _save_text_cv(client, "Second snapshot")

    response = _update_cv(client, job_id)

    assert response.status_code == 200
    body = response.get_json()
    assert body["submitted_cv_text"] == "Second snapshot"
    assert body["submitted_cv_updated_at"] != first_updated_at
    with app.app_context():
        assert Application.query.one().submitted_cv_text == "Second snapshot"
        events = DomainEvent.query.filter_by(event_type="ApplicationCvUpdated").all()
        assert len(events) == 1
        assert "submitted_cv_text" not in events[0].payload


def test_updating_one_application_does_not_change_another(client, app):
    _recruiter_session(client)
    first_job = _create_open_job(client, title="First role")
    second_job = _create_open_job(client, title="Second role")
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client, "Shared first snapshot")
    assert _apply(client, first_job).status_code == 201
    assert _apply(client, second_job).status_code == 201
    _save_text_cv(client, "Updated only first")

    updated = _update_cv(client, first_job)

    assert updated.status_code == 200
    assert updated.get_json()["submitted_cv_text"] == "Updated only first"
    other = client.get(f"/candidate/jobs/{second_job}/application")
    assert other.get_json()["submitted_cv_text"] == "Shared first snapshot"


class _FakeStorageBucket:
    """Records Storage API calls without contacting Supabase."""

    def __init__(self):
        self.copy_calls = []
        self.download_calls = []
        self.upload_calls = []

    def copy(self, from_path, to_path):
        self.copy_calls.append((from_path, to_path))
        return {"Key": to_path}

    def download(self, path):
        self.download_calls.append(path)
        return b"%PDF-1.4"

    def upload(self, path, data, options=None):
        self.upload_calls.append((path, options))
        raise ObjectStorageError("mime type application/octet-stream is not supported")


class _FakeStorageClient:
    def __init__(self, bucket):
        self.storage = self
        self._bucket = bucket

    def from_(self, _bucket_name):
        return self._bucket


def test_supabase_storage_copy_uses_native_same_bucket_copy():
    bucket = _FakeStorageBucket()
    storage = SupabaseObjectStorage.__new__(SupabaseObjectStorage)
    storage._client = _FakeStorageClient(bucket)
    storage._bucket = "resumes"

    result = storage.copy("6/profile.docx", "applications/2/snapshot.docx")

    assert result == "applications/2/snapshot.docx"
    assert bucket.copy_calls == [("6/profile.docx", "applications/2/snapshot.docx")]
    assert bucket.download_calls == []
    assert bucket.upload_calls == []


def test_file_snapshot_copy_rejects_octet_stream_reupload(client, app):
    class MimeRestrictedStorage:
        def __init__(self):
            self.objects = {}
            self.fail_delete_paths = set()

        def put(self, path, data, content_type):
            if content_type == "application/octet-stream":
                raise ObjectStorageError(
                    "mime type application/octet-stream is not supported"
                )
            self.objects[path] = data
            return path

        def copy(self, from_path, to_path):
            if from_path not in self.objects:
                raise ObjectStorageError(f"missing object {from_path}")
            self.objects[to_path] = self.objects[from_path]
            return to_path

        def delete(self, path):
            self.objects.pop(path, None)

    app.config["CV_OBJECT_STORAGE"] = MimeRestrictedStorage()
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_file_cv(client, "Restricted mime snapshot", "resume.pdf")

    response = _apply(client, job_id)

    assert response.status_code == 201
    with app.app_context():
        application = Application.query.one()
        assert application.submitted_cv_storage_path.startswith("applications/")
        assert application.submitted_cv_storage_path in app.config["CV_OBJECT_STORAGE"].objects


def test_file_snapshot_uses_application_owned_storage_copy(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_file_cv(client, "File snapshot text", "one.pdf")
    with app.app_context():
        profile_path = CV.query.one().storage_path

    created = _apply(client, job_id)
    assert created.status_code == 201

    with app.app_context():
        application = Application.query.one()
        assert application.submitted_cv_storage_path
        assert application.submitted_cv_storage_path != profile_path
        assert application.submitted_cv_storage_path.startswith("applications/")
        storage = app.config["CV_OBJECT_STORAGE"]
        assert storage.objects[application.submitted_cv_storage_path]
        snapshot_path = application.submitted_cv_storage_path

    _save_file_cv(client, "Replacement file", "two.pdf")
    with app.app_context():
        storage = app.config["CV_OBJECT_STORAGE"]
        assert snapshot_path in storage.objects
        assert Application.query.one().submitted_cv_text != CV.query.one().extracted_text
        assert "File snapshot text" in Application.query.one().submitted_cv_text


def test_update_refuses_accepted_or_rejected_application(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Frozen snapshot")
    created = _apply(client, job_id)
    assert created.status_code == 201

    for status in (STATUS_ACCEPTED, STATUS_REJECTED):
        with app.app_context():
            application = Application.query.one()
            application.status = status
            db.session.commit()
        _save_text_cv(client, f"Should not copy for {status}")

        response = _update_cv(client, job_id)

        assert response.status_code == 409
        assert response.get_json()["error"] == "application is not editable"
        with app.app_context():
            assert Application.query.one().submitted_cv_text == "Frozen snapshot"
            assert DomainEvent.query.filter_by(event_type="ApplicationCvUpdated").count() == 0


def test_submitted_application_cannot_update_cv_after_job_closed(client, app):
    _recruiter_session(client)
    job_id = _create_open_job(client)
    _logout(client)
    _candidate_session(client)
    _save_text_cv(client, "Submitted before close")
    created = _apply(client, job_id)
    assert created.status_code == 201
    application_id = created.get_json()["id"]
    _logout(client)

    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{job_id}/close").status_code == 200
    _logout(client)

    _login(client, "candidate@example.com", MODE_CANDIDATE)
    _save_text_cv(client, "Attempted after close")
    response = _update_cv(client, job_id)

    assert response.status_code == 409
    assert response.get_json()["error"] == "application is not editable"
    current = client.get(f"/candidate/applications/{application_id}")
    assert current.status_code == 200
    assert current.get_json()["submitted_cv_text"] == "Submitted before close"
    with app.app_context():
        assert Application.query.one().submitted_cv_text == "Submitted before close"
        assert DomainEvent.query.filter_by(event_type="ApplicationCvUpdated").count() == 0


def test_update_without_application_is_not_found(client):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client)

    response = _update_cv(client, job_id)

    assert response.status_code == 404
    assert response.get_json()["error"] == "application not found"


def test_update_without_current_cv_is_rejected(client, app):
    job_id = _open_job_for_candidate(client)
    _candidate_session(client)
    _save_text_cv(client, "Has snapshot")
    assert _apply(client, job_id).status_code == 201
    assert client.delete("/candidate/cv").status_code == 200

    response = _update_cv(client, job_id)

    assert response.status_code == 400
    assert response.get_json()["error"] == "cv not found"
    with app.app_context():
        assert Application.query.one().submitted_cv_text == "Has snapshot"
