"""
Verifies GitHub MCP tools are offered only for an approved snapshot.

Uses the Deep Agent tool list and mocked GitHub HTTP. Does not call live APIs.
"""

import json

from agent.evaluation_agent import DeepEvaluationAgent
from agent.mcp.github_http import FakeGithubHttp
from agent.tools import github_mcp
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.evaluations.evaluation_result_normalization_model import normalize_evaluation_result
from agent.worker import _validate_targeted_evaluation

JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and Flask experience.",
    "location": "Tel Aviv",
}


def _register(client, email):
    client.post("/auth/register", json={"email": email, "password": "secret-password"})


def _login(client, email, mode):
    client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "secret-password",
            "mode": mode,
            "remember_me": False,
        },
    )


def _prepare(client, text, consent):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    _register(client, "candidate@example.com")
    _login(client, "candidate@example.com", MODE_CANDIDATE)
    client.put(
        "/candidate/cv",
        json={"text": text, "github_analysis_consent": consent},
    )
    application_id = client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]
    return application_id


def _tool_names(app, evaluation, monkeypatch):
    captured = {}

    class FakeGraph:
        def invoke(self, payload, config=None):
            captured["config"] = config

            class Message:
                content = (
                    '{"score": 81, "summary": "CV evidence supports Flask.", '
                    '"strengths": ["Flask"], "gaps": [], '
                    '"evidence": [{"source": "rag", "chunk_text": "Flask"}]}'
                )

            return {"messages": [Message()]}

    def fake_create_deep_agent(**kwargs):
        captured["tools"] = kwargs["tools"]
        return FakeGraph()

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model",
        lambda model_spec=None: object(),
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    app.config["GOOGLE_API_KEY"] = "test-key"
    result = DeepEvaluationAgent().evaluate(evaluation)
    return captured["tools"], result


def test_missing_consent_or_url_registers_no_github_tools(client, app, monkeypatch):
    _prepare(client, "Python developer\nhttps://github.com/octocat", False)
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        http = FakeGithubHttp()
        app.config["GITHUB_HTTP"] = http
        tools, result = _tool_names(app, evaluation, monkeypatch)
        application = db.session.get(Application, evaluation.application_id)
    assert {getattr(tool, "__name__", "") for tool in tools} == {
        "retrieve_cv_evidence",
        "search_professional_context",
    }
    assert http.calls == []
    assert result["score"] == 81
    assert application.status == "submitted"


def test_approved_snapshot_registers_mcp_wrappers_and_scopes_calls(client, app, monkeypatch):
    _prepare(client, "Python developer\nhttps://github.com/octocat", True)
    http = FakeGithubHttp("octocat")
    http.routes["/users/octocat/repos"] = {
        "status": 200,
        "body": [
            {
                "name": "hello",
                "private": False,
                "language": "Python",
                "description": "Demo",
                "owner": {"login": "octocat"},
                "html_url": "https://github.com/octocat/hello",
            }
        ],
    }
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        app.config["GITHUB_HTTP"] = http
        tools, _result = _tool_names(app, evaluation, monkeypatch)
        by_name = {tool.__name__: tool for tool in tools}
        assert set(by_name) == {
            "retrieve_cv_evidence",
            "search_professional_context",
            "get_github_portfolio",
            "inspect_github_repository",
        }
        portfolio = json.loads(by_name["get_github_portfolio"]())
        blocked = json.loads(
            by_name["inspect_github_repository"]("https://github.com/hubot/hello")
        )
    assert portfolio["status"] == "ok"
    assert portfolio["profile_url"] == "https://github.com/octocat"
    assert portfolio["source"] == "github_mcp"
    assert blocked["status"] == "rejected"
    assert http.calls == ["/users/octocat/repos"]
    source = open(github_mcp.__file__, encoding="utf-8").read()
    assert "call_github_mcp_tool" in source
    assert "portfolio_payload" not in source


def test_github_failure_does_not_change_application_status_or_score(client, app, monkeypatch):
    application_id = _prepare(
        client, "Python developer\nhttps://github.com/octocat", True
    )
    http = FakeGithubHttp("octocat")
    http.routes["/users/octocat/repos"] = {"status": 429, "body": {}}

    class FakeGraph:
        def invoke(self, payload, config=None):
            class Message:
                content = (
                    '{"score": 77, "summary": "Evaluated from CV evidence.", '
                    '"strengths": ["Python"], "gaps": [], '
                    '"evidence": [{"source": "rag", "chunk_text": "Python"}]}'
                )

            return {"messages": [Message()]}

    def fake_create_deep_agent(**kwargs):
        for tool in kwargs["tools"]:
            if getattr(tool, "__name__", "") == "get_github_portfolio":
                tool()
        return FakeGraph()

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model",
        lambda model_spec=None: object(),
    )
    with app.app_context():
        app.config["GITHUB_HTTP"] = http
        app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
        app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
        app.config["GOOGLE_API_KEY"] = "test-key"
        evaluation = AiEvaluation.query.one()
        result = DeepEvaluationAgent().evaluate(evaluation)
        application = db.session.get(Application, application_id)
    assert result["score"] == 77
    assert application.status == "submitted"
    assert http.calls == ["/users/octocat/repos"]


def test_github_evidence_stays_distinct_from_cv_evidence():
    result = normalize_evaluation_result(
        json.dumps(
            {
                "score": 70,
                "summary": "Advisory only.",
                "strengths": [],
                "gaps": [],
                "evidence": [
                    {"source": "rag", "chunk_text": "CV line"},
                    {
                        "source": "github_mcp",
                        "repository_url": "https://github.com/octocat/hello",
                        "uncertainty": "Ownership is not authorship.",
                    },
                ],
            }
        ),
        "test-model",
    )
    sources = [item["source"] for item in result["evidence"]]
    assert "rag" in sources
    assert "github_mcp" in sources
    assert "system" in sources
    rag = next(item for item in result["evidence"] if item["source"] == "rag")
    github = next(item for item in result["evidence"] if item["source"] == "github_mcp")
    assert rag["chunk_text"] == "CV line"
    assert "chunk_text" not in github
    assert "authorship" in github["uncertainty"]


def test_targeted_worker_rejects_github_snapshot_mismatch(client, app):
    _prepare(client, "Python developer\nhttps://github.com/octocat", True)
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        evaluation.github_profile_url = "https://github.com/hubot"
        assert _validate_targeted_evaluation(evaluation.id) is None
        assert Application.query.one().status == "submitted"
