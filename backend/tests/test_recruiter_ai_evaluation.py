"""
Verifies T097: the owning Recruiter sees the current-snapshot advisory AI evaluation, read-only.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands.claim_ai_evaluation_model import ClaimAiEvaluationCommand
from backend.app.model.commands.complete_ai_evaluation_model import CompleteAiEvaluationCommand
from backend.app.model.evaluations.fake_evaluation_agent_model import FakeEvaluationAgent
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.domain_event_model import DomainEvent

JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}
LEAKY_ERROR = (
    "Traceback (most recent call last):\n  File \"agent/worker.py\"\n"
    "RuntimeError: GEMINI_API_KEY=sk-secret-value rejected"
)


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


def _set_evaluation(app, **fields):
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        for key, value in fields.items():
            setattr(evaluation, key, value)
        db.session.commit()


def _view_as_owner(client, application_id):
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    response = client.get(f"/recruiter/applications/{application_id}")
    assert response.status_code == 200
    return response.get_json()


def test_anonymous_and_candidate_cannot_read_evaluation(client):
    _job_id, application_id = _setup_application(client)

    assert client.get(f"/recruiter/applications/{application_id}").status_code == 401
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    response = client.get(f"/recruiter/applications/{application_id}")
    assert response.status_code == 403
    assert "ai_evaluation" not in response.get_json()


def test_other_recruiter_gets_404_without_evaluation(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="completed", score=90.0, summary="Private advisory text")
    _register(client, "other@example.com")
    _login(client, "other@example.com", MODE_RECRUITER)

    response = client.get(f"/recruiter/applications/{application_id}")

    assert response.status_code == 404
    assert "Private advisory text" not in response.get_data(as_text=True)


def test_pending_evaluation_shape(client):
    _job_id, application_id = _setup_application(client)

    evaluation = _view_as_owner(client, application_id)["ai_evaluation"]

    assert evaluation == {
        "status": "pending",
        "snapshot_version": 1,
        "score": None,
        "summary": None,
        "strengths": [],
        "gaps": [],
        "evidence": [],
        "github_analysis": None,
        "updated_at": evaluation["updated_at"],
        "advisory": True,
    }


def test_processing_and_cancelled_hide_result_fields(client, app):
    _job_id, application_id = _setup_application(client)
    for status in ("processing", "cancelled"):
        _set_evaluation(app, status=status, score=50.0, summary="Not final", strengths=["x"])
        evaluation = _view_as_owner(client, application_id)["ai_evaluation"]
        assert evaluation["status"] == status
        assert evaluation["score"] is None
        assert evaluation["summary"] is None
        assert evaluation["strengths"] == []
        _logout(client)


def test_completed_evaluation_maps_stored_evidence_formats(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(
        app,
        status="completed",
        score=78,
        summary="  Strong   Python match.  ",
        strengths=["Python", "", 5, "SQL"],
        gaps=["No Kubernetes"],
        evidence=[
            {
                "source": "rag",
                "chunk_text": "Led PostgreSQL migration",
                "chunk_index": 0,
                "snapshot_version": 1,
                "score": 0.91,
                "content_hash": "abc123",
            },
            {
                "source": "internet_search",
                "title": "Flask docs",
                "url": "https://example.test/flask",
                "content": "Flask is a WSGI framework.",
                "snapshot_version": 1,
            },
            {
                "source": "github_mcp",
                "repository_url": "https://github.com/octocat/hello",
                "uncertainty": "Ownership is not authorship.",
            },
            {
                "source": "github_mcp",
                "path": "requirements.txt",
                "source_url": "https://github.com/octocat/hello/blob/main/requirements.txt",
                "note": "Public file presence only.",
            },
            {"source": "model", "text": "Model observation"},
            {"source": "system", "chat_model": "gemini-internal-model"},
            {"source": "unknown_tool", "text": "Other note", "prompt": "SYSTEM PROMPT"},
            {"source": "rag", "chunk_index": 3},
            {"source": "internet_search", "url": "javascript:alert(1)", "title": "Bad link"},
            "loose string evidence",
            42,
        ],
    )

    evaluation = _view_as_owner(client, application_id)["ai_evaluation"]

    assert evaluation["status"] == "completed"
    assert evaluation["score"] == 78.0
    assert evaluation["summary"] == "Strong Python match."
    assert evaluation["strengths"] == ["Python", "SQL"]
    assert evaluation["gaps"] == ["No Kubernetes"]
    assert evaluation["advisory"] is True
    assert evaluation["evidence"] == [
        {"source": "cv", "title": None, "text": "Led PostgreSQL migration", "note": None, "url": None},
        {
            "source": "internet_search",
            "title": "Flask docs",
            "text": "Flask is a WSGI framework.",
            "note": None,
            "url": "https://example.test/flask",
        },
        {
            "source": "github_mcp",
            "title": None,
            "text": None,
            "note": "Ownership is not authorship.",
            "url": "https://github.com/octocat/hello",
        },
        {
            "source": "github_mcp",
            "title": "requirements.txt",
            "text": None,
            "note": "Public file presence only.",
            "url": "https://github.com/octocat/hello/blob/main/requirements.txt",
        },
        {"source": "model", "title": None, "text": "Model observation", "note": None, "url": None},
        {"source": "other", "title": None, "text": "Other note", "note": None, "url": None},
        {"source": "internet_search", "title": "Bad link", "text": None, "note": None, "url": None},
    ]
    dumped = str(evaluation)
    for leaked in ("gemini-internal-model", "SYSTEM PROMPT", "abc123", "chunk_index", "javascript:"):
        assert leaked not in dumped


def test_fake_agent_persisted_result_maps_to_recruiter_view(client, app):
    _job_id, application_id = _setup_application(client, "Python developer with SQL and Flask")
    with app.app_context():
        claimed = ClaimAiEvaluationCommand().execute(AiEvaluation.query.one().id)
        result = FakeEvaluationAgent().evaluate(claimed)
        CompleteAiEvaluationCommand().execute(claimed.id, **result)

    evaluation = _view_as_owner(client, application_id)["ai_evaluation"]

    assert evaluation["status"] == "completed"
    assert evaluation["score"] == 70.0
    sources = {item["source"] for item in evaluation["evidence"]}
    assert sources == {"cv", "internet_search"}
    cv_item = next(item for item in evaluation["evidence"] if item["source"] == "cv")
    assert "Python" in cv_item["text"]
    search_item = next(item for item in evaluation["evidence"] if item["source"] == "internet_search")
    assert search_item["title"] == "Technical context"
    assert search_item["url"] == "https://example.test/tech"
    with app.app_context():
        assert Application.query.one().status == "submitted"


def test_completed_partial_result_is_graceful(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(
        app,
        status="completed",
        score=None,
        summary=None,
        strengths=None,
        gaps="not a list",
        evidence={"source": "rag"},
    )

    evaluation = _view_as_owner(client, application_id)["ai_evaluation"]

    assert evaluation["status"] == "completed"
    assert evaluation["score"] is None
    assert evaluation["summary"] is None
    assert evaluation["strengths"] == []
    assert evaluation["gaps"] == []
    assert evaluation["evidence"] == []


def test_out_of_range_score_is_not_shown(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="completed", score=250.0, summary="Odd score")

    assert _view_as_owner(client, application_id)["ai_evaluation"]["score"] is None


def test_failed_evaluation_never_exposes_error_message(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="failed", error_message=LEAKY_ERROR, summary="partial")

    _login(client, "recruiter@example.com", MODE_RECRUITER)
    response = client.get(f"/recruiter/applications/{application_id}")
    body = response.get_json()

    assert body["ai_evaluation"]["status"] == "failed"
    assert body["ai_evaluation"]["summary"] is None
    raw = response.get_data(as_text=True)
    for leaked in ("Traceback", "sk-secret-value", "GEMINI_API_KEY", "error_message", "snapshot_text"):
        assert leaked not in raw


def test_missing_evaluation_returns_null(client, app):
    _job_id, application_id = _setup_application(client)
    with app.app_context():
        AiEvaluation.query.delete()
        db.session.commit()

    assert _view_as_owner(client, application_id)["ai_evaluation"] is None


def test_only_current_snapshot_evaluation_is_shown(client, app):
    job_id, application_id = _setup_application(client, "First snapshot CV")
    _set_evaluation(app, status="completed", score=88.0, summary="Stale advisory result")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.put("/candidate/cv", json={"text": "Second snapshot CV"}).status_code == 200
    assert client.post(f"/candidate/jobs/{job_id}/application/cv").status_code == 200
    _logout(client)

    evaluation = _view_as_owner(client, application_id)["ai_evaluation"]

    assert evaluation["snapshot_version"] == 2
    assert evaluation["status"] == "pending"
    assert evaluation["score"] is None
    with app.app_context():
        rows = AiEvaluation.query.order_by(AiEvaluation.snapshot_version).all()
        assert [(row.snapshot_version, row.status) for row in rows] == [
            (1, "completed"),
            (2, "pending"),
        ]
        assert rows[0].summary == "Stale advisory result"


def test_withdrawn_application_hides_evaluation(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="completed", score=66.0, summary="Hidden after withdraw")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/candidate/applications/{application_id}/withdraw").status_code == 200
    _logout(client)

    _login(client, "recruiter@example.com", MODE_RECRUITER)
    response = client.get(f"/recruiter/applications/{application_id}")

    assert response.get_json()["ai_evaluation"] is None
    assert "Hidden after withdraw" not in response.get_data(as_text=True)


def test_viewing_evaluation_is_read_only(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="completed", score=70.0, summary="Advisory")
    with app.app_context():
        before = {
            "evaluations": [(e.id, e.status, e.updated_at) for e in AiEvaluation.query.all()],
            "events": DomainEvent.query.count(),
            "application": (
                Application.query.one().status,
                Application.query.one().snapshot_version,
                Application.query.one().updated_at,
            ),
        }

    _view_as_owner(client, application_id)
    client.get(f"/recruiter/applications/{application_id}")

    with app.app_context():
        assert [(e.id, e.status, e.updated_at) for e in AiEvaluation.query.all()] == before["evaluations"]
        assert DomainEvent.query.count() == before["events"]
        application = Application.query.one()
        assert (application.status, application.snapshot_version, application.updated_at) == before["application"]


def test_completed_evaluation_explains_github_analysis(client, app):
    _job_id, application_id = _setup_application(client)
    cases = [
        ({"github_analysis_consent": False, "github_profile_url": None}, [], "not_consented"),
        ({"github_analysis_consent": True, "github_profile_url": None}, [], "no_profile"),
        (
            {"github_analysis_consent": True, "github_profile_url": "https://github.com/octo"},
            [{"source": "cv", "text": "Python"}],
            "no_findings",
        ),
        (
            {"github_analysis_consent": True, "github_profile_url": "https://github.com/octo"},
            [{"source": "github_mcp", "text": "Flask repository"}],
            "used",
        ),
    ]
    for fields, evidence, expected in cases:
        _set_evaluation(app, status="completed", score=60, evidence=evidence, **fields)
        evaluation = _view_as_owner(client, application_id)["ai_evaluation"]
        assert evaluation["github_analysis"] == expected
        _logout(client)


def test_owner_retries_failed_evaluation(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="failed", error_message="429 RESOURCE_EXHAUSTED")
    _login(client, "recruiter@example.com", MODE_RECRUITER)

    response = client.post(f"/recruiter/applications/{application_id}/evaluation/retry")

    assert response.status_code == 200
    assert response.get_json()["ai_evaluation"]["status"] == "pending"
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        assert evaluation.status == "pending"
        assert evaluation.error_message is None
        assert DomainEvent.query.filter_by(event_type="EvaluationRequested").count() == 2


def test_retry_rejected_unless_failed(client, app):
    _job_id, application_id = _setup_application(client)
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    for status in ("pending", "processing", "completed"):
        _set_evaluation(app, status=status)
        response = client.post(f"/recruiter/applications/{application_id}/evaluation/retry")
        assert response.status_code == 409


def test_only_owner_can_retry(client, app):
    _job_id, application_id = _setup_application(client)
    _set_evaluation(app, status="failed")
    _register(client, "other@example.com")
    _login(client, "other@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/applications/{application_id}/evaluation/retry").status_code == 404
    _logout(client)
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    assert client.post(f"/recruiter/applications/{application_id}/evaluation/retry").status_code == 403
    with app.app_context():
        assert AiEvaluation.query.one().status == "failed"
