"""
Verifies Gemini Chat fallback: approved-model file, 502/503/504 classification,
fresh Deep Agent restart, shared budget, and read-only tools.
Uses local fakes and mocks only. Makes no live API or Supabase calls.
"""

import inspect

import httpx
import pytest
from langchain_core.messages import AIMessage
from langchain_google_genai.chat_models import (
    GoogleAPIError,
    GoogleAuthenticationError,
    GoogleInvalidRequestError,
    GoogleRateLimitError,
)

from agent.evaluation_agent import DeepEvaluationAgent
from agent.tools.search_professional_context import search_professional_context
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.commands.claim_ai_evaluation_model import ClaimAiEvaluationCommand
from backend.app.model.commands.complete_ai_evaluation_model import CompleteAiEvaluationCommand
from backend.app.config import (
    default_approved_ai_models_path,
    load_approved_gemini_chat_models,
    load_config,
    project_root,
)
from backend.app.model.evaluations.gemini_chat_fallback_model import (
    chat_model_evidence,
    extract_chat_model,
    is_transient_availability_error,
    resolve_chat_model_sequence,
)
from backend.app.model.evaluations.evaluation_run_budget_model import KIND_GEMINI_CHAT, record_request
from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery
from backend.app.model.rag.cv_evidence_retrieval_model import retrieve_cv_evidence
from backend.app.model.rag.cv_vector_store_model import PgVectorStore
from backend.app.model.search.internet_search_model import TavilyInternetSearch
from deepagents.backends import StateBackend


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _prepare_application(client, suffix="fallback"):
    recruiter = f"{suffix}-recruiter@example.com"
    candidate = f"{suffix}-candidate@example.com"
    client.post("/auth/register", json={"email": recruiter, "password": "secret-password"})
    client.post(
        "/auth/login",
        json={
            "email": recruiter,
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post("/auth/register", json={"email": candidate, "password": "secret-password"})
    client.post(
        "/auth/login",
        json={
            "email": candidate,
            "password": "secret-password",
            "mode": MODE_CANDIDATE,
            "remember_me": False,
        },
    )
    client.put("/candidate/cv", json={"text": "Python developer for fallback test"})
    return client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]


def _server_error(code, status="UNAVAILABLE"):
    return GoogleAPIError(
        code=code,
        response_json={"error": {"code": code, "status": status}},
        response=None,
    )


def _fake_graph(content="Advisory summary only", error=None, on_invoke=None):
    class FakeGraph:
        def invoke(self, payload, config=None):
            if on_invoke is not None:
                on_invoke()
            if error is not None:
                raise error
            return {"messages": [AIMessage(content=content)]}

    return FakeGraph()


def test_load_config_disables_fallback_when_env_missing_or_empty(monkeypatch):
    monkeypatch.setattr("backend.app.config.load_dotenv", lambda: None)
    monkeypatch.delenv("GEMINI_CHAT_FALLBACK_MODELS", raising=False)
    config = load_config()
    assert not config["GEMINI_CHAT_FALLBACK_MODELS"]
    monkeypatch.setenv("GEMINI_CHAT_FALLBACK_MODELS", "")
    config = load_config()
    assert config["GEMINI_CHAT_FALLBACK_MODELS"] == ""


def test_load_config_reads_approved_models_file(tmp_path, monkeypatch):
    path = tmp_path / "approved_ai_models.yaml"
    path.write_text(
        "chat_models:\n  - configured-chat-a\n  - configured-chat-b\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("APPROVED_AI_MODELS_PATH", str(path))
    config = load_config()
    assert config["APPROVED_GEMINI_CHAT_MODELS"] == (
        "configured-chat-a",
        "configured-chat-b",
    )


def test_approved_models_file_rejects_invalid_or_missing_content(tmp_path):
    missing = tmp_path / "missing.yaml"
    with pytest.raises(RuntimeError, match="missing"):
        load_approved_gemini_chat_models(missing)
    empty = tmp_path / "empty.yaml"
    empty.write_text("chat_models:\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="must list chat_models"):
        load_approved_gemini_chat_models(empty)


def test_model_sequence_follows_config_without_python_defaults(app):
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = (
        "studio-primary",
        "studio-alt",
        "studio-lite",
    )
    app.config["GEMINI_CHAT_MODEL"] = "studio-alt"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "studio-lite,studio-primary"
    assert resolve_chat_model_sequence() == [
        "studio-alt",
        "studio-lite",
        "studio-primary",
    ]


def test_missing_or_empty_fallback_config_disables_fallback(app):
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("studio-primary", "studio-alt")
    app.config["GEMINI_CHAT_MODEL"] = "google_genai:studio-primary"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = None
    assert resolve_chat_model_sequence() == ["studio-primary"]
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    assert resolve_chat_model_sequence() == ["studio-primary"]
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "studio-primary,"
    assert resolve_chat_model_sequence() == ["studio-primary"]


def test_chat_builder_rejects_unapproved_model_before_construction(app, monkeypatch):
    captured = {}

    class FakeChat:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeChat)
    app.config["GEMINI_CHAT_MODEL"] = "not-approved-chat"
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("approved-chat",)
    app.config["GOOGLE_API_KEY"] = "test-key"
    with pytest.raises(RuntimeError, match="not an approved Gemini Chat model"):
        from backend.app.model.evaluations.gemini_chat_model import build_gemini_chat_model

        build_gemini_chat_model()
    assert captured == {}


def test_unapproved_configured_models_are_rejected(app):
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("studio-primary",)
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    with pytest.raises(RuntimeError, match="not an approved Gemini Chat model"):
        resolve_chat_model_sequence()
    app.config["GEMINI_CHAT_MODEL"] = "studio-primary"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "gemini-2.5-pro"
    with pytest.raises(RuntimeError, match="not an approved Gemini Chat model"):
        resolve_chat_model_sequence()


def test_application_python_does_not_hardcode_approved_chat_model_ids():
    approved = load_approved_gemini_chat_models(default_approved_ai_models_path())
    roots = (project_root() / "backend" / "app", project_root() / "agent")
    for model_id in approved:
        for root in roots:
            for path in root.rglob("*.py"):
                text = path.read_text(encoding="utf-8")
                assert model_id not in text, f"{path} hard-codes {model_id}"


@pytest.mark.parametrize("code", [502, 503, 504])
def test_transient_classifier_accepts_availability_codes(code):
    assert is_transient_availability_error(_server_error(code)) is True
    wrapped = RuntimeError("agent failed")
    wrapped.__cause__ = _server_error(code)
    assert is_transient_availability_error(wrapped) is True


def test_transient_classifier_accepts_504_even_when_message_mentions_timeout():
    error = GoogleAPIError(
        code=504,
        response_json={
            "error": {
                "code": 504,
                "status": "GATEWAY_TIMEOUT",
                "message": "timeout",
            }
        },
    )
    assert is_transient_availability_error(error) is True


@pytest.mark.parametrize(
    "exc",
    [
        GoogleRateLimitError("429 RESOURCE_EXHAUSTED"),
        GoogleAPIError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}),
        GoogleAuthenticationError("401"),
        GoogleAPIError(401, {"error": {"code": 401, "status": "UNAUTHENTICATED"}}),
        GoogleInvalidRequestError("400"),
        GoogleAPIError(400, {"error": {"code": 400, "status": "INVALID_ARGUMENT"}}),
        RuntimeError("Gemini chat request timed out"),
        httpx.ReadTimeout("chat timed out"),
        RuntimeError("gemini_chat request limit exceeded (8 per evaluation)"),
        RuntimeError("execute is not available"),
        ValueError("snapshot mismatch"),
    ],
)
def test_transient_classifier_rejects_non_availability_errors(exc):
    assert is_transient_availability_error(exc) is False


def _stub_agent_stack(monkeypatch, errors_by_model, builds, invokes, indexes):
    original_index = __import__(
        "backend.app.model.rag.cv_evidence_retrieval_model", fromlist=["index_application_snapshot"]
    ).index_application_snapshot

    def counting_index(*args, **kwargs):
        indexes.append(1)
        return original_index(*args, **kwargs)

    monkeypatch.setattr(
        "agent.evaluation_agent.index_application_snapshot", counting_index
    )

    def fake_build(model_spec=None):
        model_id = (model_spec or "").split(":")[-1]
        builds.append(model_id)
        return object()

    monkeypatch.setattr("agent.evaluation_agent.build_gemini_chat_model", fake_build)

    def fake_create_deep_agent(**kwargs):
        model_id = builds[-1]
        invokes.append(model_id)
        error = errors_by_model.get(model_id)
        return _fake_graph(content=f"summary from {model_id}", error=error)

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)


def test_deep_agent_uses_configured_model_order_not_python_defaults(
    client, app, monkeypatch
):
    application_id = _prepare_application(client, "config-order")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch,
        {"alpha-chat": _server_error(503)},
        builds,
        invokes,
        indexes,
    )
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("alpha-chat", "beta-chat")
    app.config["GEMINI_CHAT_MODEL"] = "alpha-chat"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "beta-chat"
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["chat_model"] == "beta-chat"
    assert "summary from beta-chat" in result["summary"]
    assert builds == ["alpha-chat", "beta-chat"]
    assert invokes == ["alpha-chat", "beta-chat"]
    assert indexes == [1]


def test_primary_success_does_not_call_fallback(client, app, monkeypatch):
    application_id = _prepare_application(client, "primary")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(monkeypatch, {}, builds, invokes, indexes)
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = (
        "gemini-3.6-flash,gemini-3.5-flash-lite"
    )
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["chat_model"] == "gemini-3.8-flash"
    assert extract_chat_model(result["evidence"]) == "gemini-3.8-flash"
    assert builds == ["gemini-3.8-flash"]
    assert invokes == ["gemini-3.8-flash"]
    assert indexes == [1]


def test_primary_503_restarts_fresh_agent_on_fallback(client, app, monkeypatch):
    application_id = _prepare_application(client, "fallback-503")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch,
        {"gemini-3.8-flash": _server_error(503)},
        builds,
        invokes,
        indexes,
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = (
        "gemini-3.6-flash,gemini-3.5-flash-lite"
    )
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["chat_model"] == "gemini-3.6-flash"
    assert "summary from gemini-3.6-flash" in result["summary"]
    assert builds == ["gemini-3.8-flash", "gemini-3.6-flash"]
    assert invokes == ["gemini-3.8-flash", "gemini-3.6-flash"]
    assert indexes == [1]


def test_all_models_503_fails_without_changing_application(client, app, monkeypatch):
    application_id = _prepare_application(client, "all-fail")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch,
        {
            "gemini-3.8-flash": _server_error(503),
            "gemini-3.6-flash": _server_error(502),
            "gemini-3.5-flash-lite": _server_error(504),
        },
        builds,
        invokes,
        indexes,
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = (
        "gemini-3.6-flash,gemini-3.5-flash-lite"
    )
    with pytest.raises(RuntimeError, match="all configured Gemini Chat models failed"):
        DeepEvaluationAgent().evaluate(evaluation)
    assert db.session.get(Application, application_id).status == "submitted"
    assert builds == [
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
    ]
    assert indexes == [1]


def test_empty_fallback_list_does_not_try_another_model(client, app, monkeypatch):
    application_id = _prepare_application(client, "no-fallback")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch,
        {"gemini-3.8-flash": _server_error(503)},
        builds,
        invokes,
        indexes,
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    with pytest.raises(RuntimeError, match="all configured Gemini Chat models failed"):
        DeepEvaluationAgent().evaluate(evaluation)
    assert builds == ["gemini-3.8-flash"]
    assert invokes == ["gemini-3.8-flash"]


def test_quota_error_does_not_fallback(client, app, monkeypatch):
    application_id = _prepare_application(client, "quota")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    quota = GoogleRateLimitError("429 RESOURCE_EXHAUSTED")
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch, {"gemini-3.8-flash": quota}, builds, invokes, indexes
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "gemini-3.6-flash"
    with pytest.raises(GoogleRateLimitError):
        DeepEvaluationAgent().evaluate(evaluation)
    assert builds == ["gemini-3.8-flash"]


def test_timeout_does_not_fallback(client, app, monkeypatch):
    application_id = _prepare_application(client, "timeout")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []
    _stub_agent_stack(
        monkeypatch,
        {"gemini-3.8-flash": RuntimeError("Gemini chat request timed out")},
        builds,
        invokes,
        indexes,
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "gemini-3.6-flash"
    with pytest.raises(RuntimeError, match="timed out"):
        DeepEvaluationAgent().evaluate(evaluation)
    assert builds == ["gemini-3.8-flash"]


def test_shared_budget_blocks_fallback_when_cap_already_exhausted(
    client, app, monkeypatch
):
    application_id = _prepare_application(client, "budget")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    builds, invokes, indexes = [], [], []

    def fake_build(model_spec=None):
        model_id = (model_spec or "").split(":")[-1]
        builds.append(model_id)
        return object()

    monkeypatch.setattr("agent.evaluation_agent.build_gemini_chat_model", fake_build)
    monkeypatch.setattr(
        "agent.evaluation_agent.index_application_snapshot",
        lambda *args, **kwargs: indexes.append(1),
    )

    def fake_create_deep_agent(**kwargs):
        invokes.append(builds[-1])
        if builds[-1] == "gemini-3.8-flash":
            return _fake_graph(
                error=_server_error(503),
                on_invoke=lambda: record_request(KIND_GEMINI_CHAT),
            )
        return _fake_graph(content="should not run")

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "gemini-3.6-flash"
    app.config["AI_EVALUATION_MAX_GEMINI_CHAT"] = "1"
    with pytest.raises(RuntimeError, match="gemini_chat request limit exceeded"):
        DeepEvaluationAgent().evaluate(evaluation)
    assert builds == ["gemini-3.8-flash"]
    assert invokes == ["gemini-3.8-flash"]
    assert "gemini-3.6-flash" not in invokes


def test_fallback_uses_restricted_deep_agent_safety(client, app, monkeypatch):
    application_id = _prepare_application(client, "safety")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    captured = []

    def fake_create_deep_agent(**kwargs):
        captured.append(kwargs)
        if len(captured) == 1:
            return _fake_graph(error=_server_error(503))
        return _fake_graph()

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model", lambda model_spec=None: object()
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = "gemini-3.6-flash"
    DeepEvaluationAgent().evaluate(evaluation)
    assert len(captured) == 2
    for kwargs in captured:
        names = {tool.name for tool in kwargs["middleware"][0].tools}
        assert names == {"read_file"}
        assert kwargs["permissions"][0].mode == "deny"
        assert isinstance(kwargs["backend"], StateBackend)


def test_winning_model_is_persisted_in_evidence_and_event_payload(client, app):
    application_id = _prepare_application(client, "persist")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    ClaimAiEvaluationCommand().execute(evaluation.id)
    evidence = [chat_model_evidence("gemini-3.6-flash")]
    completed = CompleteAiEvaluationCommand().execute(
        evaluation.id,
        summary="Advisory only",
        evidence=evidence,
    )
    assert extract_chat_model(completed.evidence) == "gemini-3.6-flash"
    event = (
        DomainEvent.query.filter_by(
            event_type="AIEvaluationCompleted",
            aggregate_id=str(evaluation.id),
        )
        .order_by(DomainEvent.id.desc())
        .first()
    )
    assert event.payload["chat_model"] == "gemini-3.6-flash"
    assert db.session.get(Application, application_id).status == "submitted"


def test_recruitment_tools_are_read_only_queries():
    retrieve_src = inspect.getsource(retrieve_cv_evidence)
    search_src = inspect.getsource(search_professional_context)
    query_src = inspect.getsource(PgVectorStore.query)
    tavily_src = inspect.getsource(TavilyInternetSearch.search)
    banned = (
        "AcceptApplication",
        "RejectApplication",
        "CompleteAiEvaluation",
        "FailAiEvaluation",
        "status =",
        "db.session.commit",
        "DELETE FROM",
        "UPDATE applications",
    )
    for source in (retrieve_src, search_src, query_src, tavily_src):
        for token in banned:
            assert token not in source
    assert "query(" in retrieve_src
    assert ".search(" in search_src
