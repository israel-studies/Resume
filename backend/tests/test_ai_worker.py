"""
Verifies the independent worker processes one evaluation with fakes only.
"""

from backend.app.auth.modes import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.commands.reclaim_stale_ai_evaluations import ReclaimStaleAiEvaluationsCommand
from backend.app.evaluations.status import STATUS_COMPLETED, STATUS_PENDING, STATUS_PROCESSING
from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.models.application import Application
from backend.app.queries.get_current_ai_evaluation import GetCurrentAiEvaluationQuery
from backend.app.rag.embeddings import GeminiEmbeddingModel
from backend.app.search.internet_search import TavilyInternetSearch
from agent.worker import process_one


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _prepare_application(client):
    client.post(
        "/auth/register",
        json={"email": "recruiter@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "recruiter@example.com",
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post(
        "/auth/register",
        json={"email": "candidate@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "candidate@example.com",
            "password": "secret-password",
            "mode": MODE_CANDIDATE,
            "remember_me": False,
        },
    )
    client.put("/candidate/cv", json={"text": "Python developer for worker test"})
    return client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]


def test_worker_completes_pending_evaluation_with_fakes(client, app):
    application_id = _prepare_application(client)
    before_gemini = GeminiEmbeddingModel.live_calls
    before_tavily = TavilyInternetSearch.live_calls
    completed = process_one()
    assert completed is not None
    assert completed.status == STATUS_COMPLETED
    assert completed.summary
    application = Application.query.get(application_id)
    assert application.status == "submitted"
    current = GetCurrentAiEvaluationQuery().execute(application_id)
    assert current.id == completed.id
    assert GeminiEmbeddingModel.live_calls == before_gemini
    assert TavilyInternetSearch.live_calls == before_tavily


def test_worker_does_nothing_when_queue_empty(app):
    assert process_one() is None


def test_failed_agent_does_not_change_application(client, app):
    application_id = _prepare_application(client)

    class Boom:
        def evaluate(self, evaluation):
            raise RuntimeError("forced evaluation failure")

    app.config["AI_EVALUATION_AGENT"] = Boom()
    failed = process_one()
    assert failed.status == "failed"
    assert "forced evaluation failure" in failed.error_message
    assert Application.query.get(application_id).status == "submitted"


def test_stale_processing_is_reclaimed(client, app):
    from datetime import datetime, timedelta, timezone

    application_id = _prepare_application(client)
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    evaluation.status = STATUS_PROCESSING
    evaluation.processing_started_at = datetime.now(timezone.utc) - timedelta(seconds=900)
    from backend.app.extensions import db

    db.session.commit()
    app.config["AI_WORKER_STALE_PROCESSING_SECONDS"] = 60
    ReclaimStaleAiEvaluationsCommand().execute()
    assert AiEvaluation.query.get(evaluation.id).status == STATUS_PENDING
