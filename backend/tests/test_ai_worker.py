"""
Verifies the independent worker processes one evaluation with fakes only.
"""

import pytest

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands.reclaim_stale_ai_evaluations_model import ReclaimStaleAiEvaluationsCommand
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_COMPLETED, STATUS_PENDING, STATUS_PROCESSING
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel
from backend.app.model.search.internet_search_model import TavilyInternetSearch
from agent.worker import parse_worker_args, process_one, run


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _prepare_application(client, suffix=""):
    recruiter_email = f"recruiter{suffix}@example.com"
    candidate_email = f"candidate{suffix}@example.com"
    client.post(
        "/auth/register",
        json={"email": recruiter_email, "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": recruiter_email,
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post(
        "/auth/register",
        json={"email": candidate_email, "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": candidate_email,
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


def _assert_targeted_failure_is_isolated(client, app, error_message):
    other_application_id = _prepare_application(client, suffix="-other-safe")
    target_application_id = _prepare_application(client, suffix="-target-fail")
    other = GetCurrentAiEvaluationQuery().execute(other_application_id)
    target = GetCurrentAiEvaluationQuery().execute(target_application_id)

    class Boom:
        def evaluate(self, evaluation):
            raise RuntimeError(error_message)

    app.config["AI_EVALUATION_AGENT"] = Boom()
    failed = process_one(evaluation_id=target.id)
    assert failed.id == target.id
    assert failed.status == "failed"
    assert error_message in failed.error_message
    assert Application.query.get(target_application_id).status == "submitted"
    assert Application.query.get(other_application_id).status == "submitted"
    assert AiEvaluation.query.get(other.id).status == STATUS_PENDING


def test_targeted_timeout_fails_closed_without_changing_application(client, app):
    _assert_targeted_failure_is_isolated(client, app, "Gemini chat request timed out")


def test_targeted_budget_exhaustion_fails_closed_without_changing_application(client, app):
    _assert_targeted_failure_is_isolated(
        client, app, "gemini_chat request limit exceeded (8 per evaluation)"
    )


def test_targeted_tool_rejection_fails_closed_without_changing_application(client, app):
    _assert_targeted_failure_is_isolated(client, app, "Error: execute is not available.")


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


def test_fifo_process_one_still_reclaims_stale_evaluation(client, app):
    from datetime import datetime, timedelta, timezone

    application_id = _prepare_application(client, suffix="-fifo-stale")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    evaluation.status = STATUS_PROCESSING
    evaluation.processing_started_at = datetime.now(timezone.utc) - timedelta(seconds=900)
    db.session.commit()
    app.config["AI_WORKER_STALE_PROCESSING_SECONDS"] = 60
    completed = process_one()
    assert completed is not None
    assert completed.id == evaluation.id
    assert completed.status == STATUS_COMPLETED


def test_fifo_claims_oldest_pending_and_leaves_later_evaluation(client, app):
    first_application_id = _prepare_application(client, suffix="-fifo-a")
    second_application_id = _prepare_application(client, suffix="-fifo-b")
    first = GetCurrentAiEvaluationQuery().execute(first_application_id)
    second = GetCurrentAiEvaluationQuery().execute(second_application_id)
    assert first.id < second.id
    completed = process_one()
    assert completed.id == first.id
    assert completed.status == STATUS_COMPLETED
    remaining = AiEvaluation.query.get(second.id)
    assert remaining.status == STATUS_PENDING


def test_targeted_evaluation_id_claims_only_that_row(client, app):
    first_application_id = _prepare_application(client, suffix="-target-a")
    second_application_id = _prepare_application(client, suffix="-target-b")
    first = GetCurrentAiEvaluationQuery().execute(first_application_id)
    second = GetCurrentAiEvaluationQuery().execute(second_application_id)
    completed = process_one(evaluation_id=second.id)
    assert completed is not None
    assert completed.id == second.id
    assert completed.status == STATUS_COMPLETED
    older = AiEvaluation.query.get(first.id)
    assert older.status == STATUS_PENDING
    assert Application.query.get(second_application_id).status == "submitted"


def test_targeted_unknown_id_claims_nothing(client, app):
    first_application_id = _prepare_application(client, suffix="-unknown-a")
    second_application_id = _prepare_application(client, suffix="-unknown-b")
    first = GetCurrentAiEvaluationQuery().execute(first_application_id)
    second = GetCurrentAiEvaluationQuery().execute(second_application_id)
    assert process_one(evaluation_id=999999) is None
    assert AiEvaluation.query.get(first.id).status == STATUS_PENDING
    assert AiEvaluation.query.get(second.id).status == STATUS_PENDING


def test_targeted_non_pending_id_does_not_fall_back(client, app):
    first_application_id = _prepare_application(client, suffix="-nonpending-a")
    second_application_id = _prepare_application(client, suffix="-nonpending-b")
    first = GetCurrentAiEvaluationQuery().execute(first_application_id)
    second = GetCurrentAiEvaluationQuery().execute(second_application_id)
    first.status = STATUS_PROCESSING
    db.session.commit()
    assert process_one(evaluation_id=first.id) is None
    assert AiEvaluation.query.get(first.id).status == STATUS_PROCESSING
    assert AiEvaluation.query.get(second.id).status == STATUS_PENDING


def test_targeted_skips_global_stale_reclaim(client, app):
    from datetime import datetime, timedelta, timezone

    stale_application_id = _prepare_application(client, suffix="-skip-reclaim-a")
    target_application_id = _prepare_application(client, suffix="-skip-reclaim-b")
    stale = GetCurrentAiEvaluationQuery().execute(stale_application_id)
    target = GetCurrentAiEvaluationQuery().execute(target_application_id)
    stale.status = STATUS_PROCESSING
    stale.processing_started_at = datetime.now(timezone.utc) - timedelta(seconds=900)
    db.session.commit()
    app.config["AI_WORKER_STALE_PROCESSING_SECONDS"] = 60
    completed = process_one(evaluation_id=target.id)
    assert completed.id == target.id
    assert AiEvaluation.query.get(stale.id).status == STATUS_PROCESSING


def test_targeted_skips_pending_list_query(client, app, monkeypatch):
    application_id = _prepare_application(client, suffix="-skip-list")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    called = {"list": False, "reclaim": False}

    original_list = __import__(
        "backend.app.model.queries.list_pending_ai_evaluations_model",
        fromlist=["ListPendingAiEvaluationsQuery"],
    ).ListPendingAiEvaluationsQuery.execute
    original_reclaim = ReclaimStaleAiEvaluationsCommand.execute

    def list_execute(self):
        called["list"] = True
        return original_list(self)

    def reclaim_execute(self):
        called["reclaim"] = True
        return original_reclaim(self)

    monkeypatch.setattr(
        "agent.worker.ListPendingAiEvaluationsQuery.execute",
        list_execute,
    )
    monkeypatch.setattr(
        "agent.worker.ReclaimStaleAiEvaluationsCommand.execute",
        reclaim_execute,
    )
    completed = process_one(evaluation_id=evaluation.id)
    assert completed.id == evaluation.id
    assert called["list"] is False
    assert called["reclaim"] is False


def test_targeted_snapshot_mismatch_does_not_claim(client, app):
    application_id = _prepare_application(client, suffix="-snapshot")
    other_application_id = _prepare_application(client, suffix="-snapshot-other")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    other = GetCurrentAiEvaluationQuery().execute(other_application_id)
    evaluation.snapshot_text = "Tampered snapshot text"
    evaluation.snapshot_content_hash = snapshot_content_hash("Tampered snapshot text")
    db.session.commit()
    assert process_one(evaluation_id=evaluation.id) is None
    assert AiEvaluation.query.get(evaluation.id).status == STATUS_PENDING
    assert AiEvaluation.query.get(other.id).status == STATUS_PENDING


def test_targeted_snapshot_version_mismatch_does_not_claim(client, app):
    application_id = _prepare_application(client, suffix="-snapver")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    evaluation.snapshot_version = evaluation.snapshot_version + 1
    db.session.commit()
    assert process_one(evaluation_id=evaluation.id) is None
    assert AiEvaluation.query.get(evaluation.id).status == STATUS_PENDING


def test_evaluation_id_cli_requires_once():
    with pytest.raises(SystemExit):
        parse_worker_args(["--evaluation-id", "12"])
    args = parse_worker_args(["--once", "--evaluation-id", "12"])
    assert args.once is True
    assert args.evaluation_id == 12


def test_run_rejects_evaluation_id_without_once():
    with pytest.raises(ValueError, match="--evaluation-id requires --once"):
        run(once=False, evaluation_id=12)
