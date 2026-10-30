"""
Verifies version-aware RAG retrieval does not mix Application snapshot chunks.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.entities.application_model import Application
from backend.app.model.rag.cv_chunking_model import chunk_cv_text
from backend.app.model.rag.cv_evidence_retrieval_model import index_application_snapshot, retrieve_cv_evidence


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python Flask SQLAlchemy",
    "location": "Tel Aviv",
}


def _register(client, email, password="secret-password"):
    client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    client.post(
        "/auth/login",
        json={"email": email, "password": password, "mode": mode, "remember_me": False},
    )


def _logout(client):
    client.post("/auth/logout")


def test_chunking_does_not_return_the_whole_cv_as_one_blob_when_long():
    text = "Paragraph one about Python.\n\n" + ("Experience with Flask. " * 80)
    chunks = chunk_cv_text(text)
    assert len(chunks) > 1
    assert all(len(chunk) <= 800 for chunk in chunks[:-1])


def test_retrieve_is_filtered_by_snapshot_version(client, app):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    created = client.post("/recruiter/jobs", json=JOB)
    job_id = created.get_json()["id"]
    _logout(client)
    _register(client, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    client.put("/candidate/cv", json={"text": "UniqueAlphaKeyword and Python experience"})
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    application_id = applied.get_json()["id"]
    application = Application.query.get(application_id)
    index_application_snapshot(
        application,
        snapshot_content_hash(application.submitted_cv_text),
        snapshot_version=1,
        snapshot_text="UniqueAlphaKeyword and Python experience",
    )
    client.put("/candidate/cv", json={"text": "UniqueBetaKeyword and SQLAlchemy experience"})
    client.post(f"/candidate/jobs/{job_id}/application/cv")
    application = Application.query.get(application_id)
    index_application_snapshot(
        application,
        snapshot_content_hash(application.submitted_cv_text),
        snapshot_version=2,
        snapshot_text=application.submitted_cv_text,
    )

    v1 = retrieve_cv_evidence(application_id, 1, "Python Flask SQLAlchemy", top_k=5)
    v2 = retrieve_cv_evidence(application_id, 2, "Python Flask SQLAlchemy", top_k=5)
    v1_text = " ".join(item["chunk_text"] for item in v1)
    v2_text = " ".join(item["chunk_text"] for item in v2)
    assert "UniqueAlphaKeyword" in v1_text
    assert "UniqueBetaKeyword" not in v1_text
    assert "UniqueBetaKeyword" in v2_text
    assert "UniqueAlphaKeyword" not in v2_text
    assert all(item["snapshot_version"] == 1 for item in v1)
    assert all(item["snapshot_version"] == 2 for item in v2)
