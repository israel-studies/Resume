"""
Verifies F-004 Candidate CV save, replace, delete, and authorization.
"""

from io import BytesIO

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.entities.cv_model import CV
from backend.app.model.entities.domain_event_model import DomainEvent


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


def _empty_pdf_bytes():
    return _pdf_bytes("   ")


def _docx_bytes(text="Word resume"):
    from docx import Document

    document = Document()
    document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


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


def _candidate_session(client, email="candidate@example.com"):
    _register(client, email)
    return _login(client, email, MODE_CANDIDATE)


def _put_file(client, data, filename, content_type):
    return client.put(
        "/candidate/cv",
        data={"file": (BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def test_unauthenticated_cv_access_is_rejected(client):
    assert client.get("/candidate/cv").status_code == 401
    assert client.put("/candidate/cv", json={"text": "Resume"}).status_code == 401
    assert client.delete("/candidate/cv").status_code == 401


def test_recruiter_cannot_manage_candidate_cv(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    assert client.get("/candidate/cv").status_code == 403
    assert client.put("/candidate/cv", json={"text": "Resume"}).status_code == 403
    assert client.delete("/candidate/cv").status_code == 403


def test_candidate_with_no_cv_gets_not_found(client):
    _candidate_session(client)

    response = client.get("/candidate/cv")

    assert response.status_code == 404
    assert response.get_json()["error"] == "cv not found"


def test_candidate_uploads_pdf_cv(client, app):
    _candidate_session(client)

    response = _put_file(client, _pdf_bytes("Python developer"), "cv.pdf", "application/pdf")

    assert response.status_code == 201
    body = response.get_json()
    assert body["source"] == "file"
    assert body["original_filename"] == "cv.pdf"
    assert "Python developer" in body["extracted_text"]
    assert "storage_path" not in body
    with app.app_context():
        cv = CV.query.one()
        assert cv.owner_user_id is not None
        assert cv.storage_path
        assert app.config["CV_OBJECT_STORAGE"].objects[cv.storage_path]
        assert DomainEvent.query.filter_by(event_type="CvStored").count() == 1


def test_candidate_uploads_docx_cv(client):
    _candidate_session(client)

    response = _put_file(
        client,
        _docx_bytes("Flask and SQLAlchemy"),
        "resume.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["source"] == "file"
    assert "Flask and SQLAlchemy" in body["extracted_text"]


def test_candidate_saves_pasted_text_cv(client, app):
    _candidate_session(client)

    response = client.put("/candidate/cv", json={"text": "Pasted resume content"})

    assert response.status_code == 201
    body = response.get_json()
    assert body["source"] == "text"
    assert body["extracted_text"] == "Pasted resume content"
    assert body["original_filename"] is None
    with app.app_context():
        cv = CV.query.one()
        assert cv.storage_path is None
        assert app.config["CV_OBJECT_STORAGE"].objects == {}


def test_unsupported_file_type_is_rejected(client, app):
    _candidate_session(client)

    response = _put_file(client, b"not a resume", "notes.txt", "text/plain")

    assert response.status_code == 400
    assert response.get_json()["error"] == "unsupported file type"
    with app.app_context():
        assert CV.query.count() == 0


def test_empty_pasted_text_is_rejected(client, app):
    _candidate_session(client)

    response = client.put("/candidate/cv", json={"text": "   "})

    assert response.status_code == 400
    assert response.get_json()["error"] == "cv text is empty"
    with app.app_context():
        assert CV.query.count() == 0


def test_unreadable_pdf_is_rejected(client, app):
    _candidate_session(client)

    response = _put_file(client, _empty_pdf_bytes(), "empty.pdf", "application/pdf")

    assert response.status_code == 400
    assert response.get_json()["error"] == "document cannot be processed"
    with app.app_context():
        assert CV.query.count() == 0
        assert app.config["CV_OBJECT_STORAGE"].objects == {}


def test_candidate_replaces_file_cv_and_removes_old_object(client, app):
    _candidate_session(client)
    first = _put_file(client, _pdf_bytes("First version"), "one.pdf", "application/pdf")
    old_path = None
    with app.app_context():
        old_path = CV.query.one().storage_path

    file_replace = _put_file(
        client, _pdf_bytes("Second file version"), "two.pdf", "application/pdf"
    )
    assert file_replace.status_code == 200
    assert "Second file version" in file_replace.get_json()["extracted_text"]
    with app.app_context():
        assert old_path not in app.config["CV_OBJECT_STORAGE"].objects
        old_path = CV.query.one().storage_path

    second = client.put("/candidate/cv", json={"text": "Replacement text"})

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.get_json()["extracted_text"] == "Replacement text"
    assert second.get_json()["source"] == "text"
    with app.app_context():
        assert CV.query.count() == 1
        assert CV.query.one().storage_path is None
        assert old_path not in app.config["CV_OBJECT_STORAGE"].objects
        assert DomainEvent.query.filter_by(event_type="CvReplaced").count() == 2


def test_successful_replace_survives_old_object_cleanup_failure(client, app):
    _candidate_session(client)
    _put_file(client, _pdf_bytes("Keep this save"), "keep.pdf", "application/pdf")
    with app.app_context():
        old_path = CV.query.one().storage_path
        app.config["CV_OBJECT_STORAGE"].fail_delete_paths.add(old_path)

    response = client.put("/candidate/cv", json={"text": "Saved anyway"})

    assert response.status_code == 200
    assert response.get_json()["extracted_text"] == "Saved anyway"
    with app.app_context():
        assert CV.query.one().extracted_text == "Saved anyway"


def test_candidate_deletes_current_cv(client, app):
    _candidate_session(client)
    _put_file(client, _pdf_bytes("To delete"), "gone.pdf", "application/pdf")
    with app.app_context():
        path = CV.query.one().storage_path

    response = client.delete("/candidate/cv")

    assert response.status_code == 200
    assert client.get("/candidate/cv").status_code == 404
    with app.app_context():
        assert CV.query.count() == 0
        assert path not in app.config["CV_OBJECT_STORAGE"].objects
        assert DomainEvent.query.filter_by(event_type="CvDeleted").count() == 1


def test_delete_succeeds_if_storage_cleanup_fails(client, app):
    _candidate_session(client)
    _put_file(client, _pdf_bytes("Orphan later"), "orphan.pdf", "application/pdf")
    with app.app_context():
        path = CV.query.one().storage_path
        app.config["CV_OBJECT_STORAGE"].fail_delete_paths.add(path)

    response = client.delete("/candidate/cv")

    assert response.status_code == 200
    assert client.get("/candidate/cv").status_code == 404
    with app.app_context():
        assert CV.query.count() == 0


def test_candidate_cannot_access_another_users_cv(client):
    _candidate_session(client, "owner@example.com")
    saved = client.put("/candidate/cv", json={"text": "Private resume"})
    assert saved.status_code == 201
    client.post("/auth/logout")

    _candidate_session(client, "other@example.com")
    missing = client.get("/candidate/cv")
    assert missing.status_code == 404
    assert client.delete("/candidate/cv").status_code == 404


def test_candidate_cannot_use_recruiter_job_writes(client):
    _candidate_session(client)

    created = client.post(
        "/recruiter/jobs",
        json={
            "title": "Should fail",
            "description": "Candidate must not create jobs.",
            "requirements": "None",
            "location": "Tel Aviv",
        },
    )

    assert created.status_code == 403


def test_candidate_gets_signed_url_for_own_cv_file(client):
    _candidate_session(client)
    assert client.get("/candidate/cv/file").status_code == 404

    _put_file(client, _pdf_bytes("My resume"), "resume.pdf", "application/pdf")
    response = client.get("/candidate/cv/file")

    assert response.status_code == 200
    body = response.get_json()
    assert body["url"].startswith("https://")
    assert body["expires_in"] == 300
    assert "storage_path" not in str(body)


def test_pasted_cv_has_no_file(client):
    _candidate_session(client)
    client.put("/candidate/cv", json={"text": "Pasted resume"})

    assert client.get("/candidate/cv/file").status_code == 404


def test_cv_file_requires_candidate_mode(client):
    assert client.get("/candidate/cv/file").status_code == 401
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.get("/candidate/cv/file").status_code == 403
