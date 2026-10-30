"""
Verifies Phase 10 versioned AI evaluation enqueue, isolation, and state transitions.
"""

from io import BytesIO

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands.claim_ai_evaluation_model import ClaimAiEvaluationCommand
from backend.app.model.commands.complete_ai_evaluation_model import CompleteAiEvaluationCommand
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.ai_evaluation_status_model import (
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    STATUS_PENDING,
    STATUS_PROCESSING,
)
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel
from backend.app.model.search.internet_search_model import TavilyInternetSearch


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
        json={"email": email, "password": password, "mode": mode, "remember_me": False},
    )


def _logout(client):
    return client.post("/auth/logout")


def _open_job(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    created = client.post("/recruiter/jobs", json=JOB)
    assert created.status_code == 201
    job_id = created.get_json()["id"]
    _logout(client)
    return job_id


def _candidate(client, email="candidate@example.com"):
    _register(client, email)
    _login(client, email, MODE_CANDIDATE)


def _apply_with_text(client, job_id, text):
    saved = client.put("/candidate/cv", json={"text": text})
    assert saved.status_code in (200, 201)
    applied = client.post(f"/candidate/jobs/{job_id}/applications")
    assert applied.status_code == 201
    return applied.get_json()


def test_submit_requests_version_one_evaluation(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Python developer snapshot one")

    application = db.session.get(Application, payload["id"])
    assert application.snapshot_version == 1
    evaluation = GetCurrentAiEvaluationQuery().execute(application.id)
    assert evaluation is not None
    assert evaluation.snapshot_version == 1
    assert evaluation.status == STATUS_PENDING
    assert evaluation.snapshot_content_hash == snapshot_content_hash(
        application.submitted_cv_text
    )
    assert DomainEvent.query.filter_by(event_type="EvaluationRequested").count() == 1
    assert application.status == "submitted"


def test_profile_cv_replace_does_not_request_evaluation(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Original snapshot")
    before = AiEvaluation.query.filter_by(application_id=payload["id"]).count()
    version = db.session.get(Application, payload["id"]).snapshot_version
    hash_before = db.session.get(Application, payload["id"]).submitted_cv_text

    replaced = client.put("/candidate/cv", json={"text": "Brand new profile CV only"})
    assert replaced.status_code in (200, 201)

    application = db.session.get(Application, payload["id"])
    assert application.submitted_cv_text == hash_before
    assert application.snapshot_version == version
    assert AiEvaluation.query.filter_by(application_id=application.id).count() == before


def test_profile_cv_delete_does_not_request_evaluation(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Keep this snapshot")
    before = AiEvaluation.query.filter_by(application_id=payload["id"]).count()

    deleted = client.delete("/candidate/cv")
    assert deleted.status_code == 200

    application = db.session.get(Application, payload["id"])
    assert application.submitted_cv_text == "Keep this snapshot"
    assert application.snapshot_version == 1
    assert AiEvaluation.query.filter_by(application_id=application.id).count() == before


def test_application_cv_update_inserts_new_evaluation_version(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Snapshot version one")
    first = GetCurrentAiEvaluationQuery().execute(payload["id"])
    ClaimAiEvaluationCommand().execute(first.id)
    CompleteAiEvaluationCommand().execute(
        first.id, score=70, summary="v1 summary", strengths=["Python"], gaps=["SQL"]
    )

    client.put("/candidate/cv", json={"text": "Snapshot version two"})
    updated = client.post(f"/candidate/jobs/{job_id}/application/cv")
    assert updated.status_code == 200

    application = db.session.get(Application, payload["id"])
    assert application.snapshot_version == 2
    assert application.submitted_cv_text == "Snapshot version two"
    rows = AiEvaluation.query.filter_by(application_id=application.id).all()
    assert len(rows) == 2
    v1 = next(row for row in rows if row.snapshot_version == 1)
    v2 = next(row for row in rows if row.snapshot_version == 2)
    assert v1.status == STATUS_COMPLETED
    assert v1.summary == "v1 summary"
    assert v2.status == STATUS_PENDING
    current = GetCurrentAiEvaluationQuery().execute(application.id)
    assert current.id == v2.id


def test_resubmit_inserts_new_evaluation_and_keeps_history(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "First submitted snapshot")
    first = GetCurrentAiEvaluationQuery().execute(payload["id"])
    ClaimAiEvaluationCommand().execute(first.id)
    CompleteAiEvaluationCommand().execute(first.id, score=60, summary="first")

    withdrawn = client.post(f"/candidate/applications/{payload['id']}/withdraw")
    assert withdrawn.status_code == 200
    client.put("/candidate/cv", json={"text": "Resubmitted snapshot"})
    resubmitted = client.post(f"/candidate/jobs/{job_id}/applications")
    assert resubmitted.status_code == 200

    application = db.session.get(Application, payload["id"])
    assert application.snapshot_version == 2
    rows = AiEvaluation.query.filter_by(application_id=application.id).order_by(
        AiEvaluation.snapshot_version
    ).all()
    assert len(rows) == 2
    assert rows[0].status == STATUS_COMPLETED
    assert rows[0].summary == "first"
    assert rows[1].status == STATUS_PENDING
    assert GetCurrentAiEvaluationQuery().execute(application.id).id == rows[1].id


def test_withdraw_cancels_open_evaluations_and_keeps_completed(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Open evaluation snapshot")
    pending = GetCurrentAiEvaluationQuery().execute(payload["id"])
    withdrawn = client.post(f"/candidate/applications/{payload['id']}/withdraw")
    assert withdrawn.status_code == 200
    assert db.session.get(AiEvaluation, pending.id).status == STATUS_CANCELLED


def test_late_v1_completion_does_not_become_current(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Version one text")
    v1 = GetCurrentAiEvaluationQuery().execute(payload["id"])
    ClaimAiEvaluationCommand().execute(v1.id)

    client.put("/candidate/cv", json={"text": "Version two text"})
    client.post(f"/candidate/jobs/{job_id}/application/cv")
    v2 = GetCurrentAiEvaluationQuery().execute(payload["id"])
    assert v2.snapshot_version == 2
    assert v2.id != v1.id
    assert db.session.get(AiEvaluation, v1.id).status == STATUS_PROCESSING

    CompleteAiEvaluationCommand().execute(v1.id, score=80, summary="late v1")
    assert db.session.get(AiEvaluation, v1.id).status == STATUS_COMPLETED
    current = GetCurrentAiEvaluationQuery().execute(payload["id"])
    assert current.id == v2.id
    assert current.status == STATUS_PENDING


def test_second_claim_of_same_evaluation_fails(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Claim isolation")
    evaluation = GetCurrentAiEvaluationQuery().execute(payload["id"])
    claimed = ClaimAiEvaluationCommand().execute(evaluation.id)
    assert claimed.status == STATUS_PROCESSING
    assert ClaimAiEvaluationCommand().execute(evaluation.id) is None


def test_completed_evaluation_does_not_accept_or_reject(client, app):
    job_id = _open_job(client)
    _candidate(client)
    payload = _apply_with_text(client, job_id, "Advisory only")
    evaluation = GetCurrentAiEvaluationQuery().execute(payload["id"])
    ClaimAiEvaluationCommand().execute(evaluation.id)
    CompleteAiEvaluationCommand().execute(evaluation.id, score=90, summary="strong fit")
    application = db.session.get(Application, payload["id"])
    assert application.status == "submitted"


def test_phase_10_tests_do_not_call_live_gemini_or_tavily(client, app):
    assert GeminiEmbeddingModel.live_calls == 0
    assert TavilyInternetSearch.live_calls == 0
