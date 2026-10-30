"""
Regression for the Deep Agent graph step bound.

A mocked model calls one tool per turn through the real graph and MCP
tools/call path. Gemini, Tavily, and GitHub HTTP stay local. The worker
queue is not polled.
"""

import ast
import base64
import json

import httpx
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from agent.evaluation_agent import DeepEvaluationAgent, agent_recursion_limit
from agent.mcp.github_http import FakeGithubHttp
from agent.worker import process_one
from backend.app.model.applications.application_status_model import STATUS_SUBMITTED
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.evaluations.gemini_chat_model import attach_gemini_chat_budget
from backend.app.model.evaluations.evaluation_run_budget_model import (
    KIND_GEMINI_CHAT,
    current_evaluation_run_budget,
)
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_COMPLETED, STATUS_FAILED
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel
from backend.app.model.search.internet_search_model import TavilyInternetSearch
from mcp.client.session import ClientSession

JOB = {
    "title": "Synthetic Flask Engineer",
    "description": "Course-project API work.",
    "requirements": "Python and Flask.",
    "location": "Tel Aviv",
}
CV = "Synthetic candidate.\nPython and Flask.\nhttps://github.com/octocat"
SEQUENTIAL_TOOLS = (
    "retrieve_cv_evidence",
    "search_professional_context",
    "get_github_portfolio",
    "inspect_github_repository",
)


def _bind_tools(model, tools, **kwargs):
    from langchain_core.utils.function_calling import convert_to_openai_tool

    formatted = [convert_to_openai_tool(tool) for tool in tools]
    return model.bind(tools=formatted, **kwargs)


def _message_text(message):
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("text"):
                parts.append(str(block["text"]))
        return "\n".join(parts)
    return str(content or "")


def _parse_tool_content(text):
    try:
        return json.loads(text)
    except (TypeError, json.JSONDecodeError):
        pass
    try:
        return ast.literal_eval(text)
    except (SyntaxError, ValueError):
        return None


def _tool_payload(messages, name):
    for message in messages:
        if isinstance(message, ToolMessage) and message.name == name:
            return _parse_tool_content(_message_text(message))
    return None


def _repository_name(messages):
    payload = _tool_payload(messages, "get_github_portfolio") or {}
    repositories = payload.get("repositories") if isinstance(payload, dict) else None
    if repositories and isinstance(repositories[0], dict):
        return str(repositories[0].get("name") or "")
    return ""


def _final_message(messages):
    evidence = []
    retrieved = _tool_payload(messages, "retrieve_cv_evidence")
    if isinstance(retrieved, list) and retrieved and isinstance(retrieved[0], dict):
        chunk = retrieved[0].get("chunk_text")
        if chunk:
            evidence.append({"source": "rag", "chunk_text": chunk})
    inspected = _tool_payload(messages, "inspect_github_repository") or {}
    if isinstance(inspected, dict) and inspected.get("source") == "github_mcp":
        evidence.append(
            {
                "source": "github_mcp",
                "repository_url": inspected.get("repository_url"),
                "uncertainty": inspected.get("uncertainty"),
            }
        )
    return AIMessage(
        content=json.dumps(
            {
                "score": 74,
                "summary": "Advisory CV match. GitHub evidence does not hire the candidate.",
                "strengths": ["Flask"],
                "gaps": [],
                "evidence": evidence,
            }
        )
    )


class ScriptedToolChat(BaseChatModel):
    """Local model. Calls one named tool per turn and makes no network requests."""

    requested: list = Field(default_factory=list)
    chat_counts: list = Field(default_factory=list)
    repeat_tool: str = ""

    @property
    def _llm_type(self):
        return "scripted-recursion"

    def _get_ls_params(self, **kwargs):
        return {"ls_provider": "google_genai", "ls_model_name": "scripted-recursion"}

    def bind_tools(self, tools, **kwargs):
        return _bind_tools(self, tools, **kwargs)

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        budget = current_evaluation_run_budget()
        if budget is not None:
            self.chat_counts.append(budget.counts[KIND_GEMINI_CHAT])
        message = self._next(messages)
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _next(self, messages):
        if self.repeat_tool:
            self.requested.append(self.repeat_tool)
            return _tool_call(self.repeat_tool, {}, len(self.requested))
        answered = [message.name for message in messages if isinstance(message, ToolMessage)]
        for name in SEQUENTIAL_TOOLS:
            if name not in answered:
                arguments = _arguments(name, messages)
                self.requested.append(name)
                return _tool_call(name, arguments, len(self.requested))
        self.requested.append("final")
        return _final_message(messages)


def _arguments(name, messages):
    if name == "retrieve_cv_evidence":
        return {"query": "Python and Flask"}
    if name == "search_professional_context":
        return {"query": "Flask"}
    if name == "inspect_github_repository":
        return {"repository": _repository_name(messages), "technical_focus": "Flask"}
    return {}


def _tool_call(name, arguments, number):
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": arguments,
                "id": f"call-{number}-{name}",
                "type": "tool_call",
            }
        ],
    )


def _readme(text):
    return {
        "type": "file",
        "name": "README.md",
        "size": len(text),
        "encoding": "base64",
        "content": base64.b64encode(text.encode()).decode(),
        "html_url": "https://github.com/octocat/hello/blob/main/README.md",
    }


def _github_http():
    http = FakeGithubHttp("octocat")
    http.routes["/users/octocat/repos"] = {
        "status": 200,
        "body": [
            {
                "name": "hello",
                "private": False,
                "fork": False,
                "language": "Python",
                "description": "Public demo",
                "owner": {"login": "octocat"},
                "html_url": "https://github.com/octocat/hello",
            }
        ],
    }
    http.routes["/repos/octocat/hello"] = {
        "status": 200,
        "body": {"private": False, "name": "hello", "owner": {"login": "octocat"}},
    }
    http.routes["/repos/octocat/hello/languages"] = {"status": 200, "body": {"Python": 120}}
    http.routes["/repos/octocat/hello/contents"] = {
        "status": 200,
        "body": [
            {"type": "file", "name": "README.md"},
            {"type": "file", "name": "requirements.txt"},
        ],
    }
    http.routes["/repos/octocat/hello/contents/README.md"] = {
        "status": 200,
        "body": _readme("Flask API demo"),
    }
    http.routes["/repos/octocat/hello/contents/requirements.txt"] = {
        "status": 200,
        "body": {
            "type": "file",
            "name": "requirements.txt",
            "size": 12,
            "encoding": "base64",
            "content": base64.b64encode(b"Flask==3.1.3\n").decode(),
            "html_url": "https://github.com/octocat/hello/blob/main/requirements.txt",
        },
    }
    return http


def _prepare(client):
    client.post(
        "/auth/register",
        json={"email": "recruiter-recursion@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "recruiter-recursion@example.com",
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post(
        "/auth/register",
        json={"email": "candidate-recursion@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "candidate-recursion@example.com",
            "password": "secret-password",
            "mode": MODE_CANDIDATE,
            "remember_me": False,
        },
    )
    client.put("/candidate/cv", json={"text": CV, "github_analysis_consent": True})
    application_id = client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]
    return application_id


def _forbid_live_http(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("live HTTP is forbidden in the recursion regression")

    monkeypatch.setattr(httpx.Client, "request", refuse)


def _trace_mcp(monkeypatch):
    original = ClientSession.call_tool
    trace = []

    async def traced(self, name, arguments=None, **kwargs):
        result = await original(self, name, arguments, **kwargs)
        trace.append({"tool": name, "arguments": dict(arguments or {})})
        return result

    monkeypatch.setattr(ClientSession, "call_tool", traced)
    return trace


def _install_model(app, monkeypatch, repeat_tool=""):
    holder = {}

    def build(model_spec=None):
        model = attach_gemini_chat_budget(ScriptedToolChat(repeat_tool=repeat_tool))
        holder["model"] = model
        return model

    monkeypatch.setattr("agent.evaluation_agent.build_gemini_chat_model", build)
    approved = app.config["APPROVED_GEMINI_CHAT_MODELS"]
    app.config["GEMINI_CHAT_MODEL"] = approved[0]
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    app.config["AI_EVALUATION_AGENT"] = DeepEvaluationAgent()
    return holder


def _search_calls(app):
    search = app.config["INTERNET_SEARCH"]
    calls = []
    original = search.search

    def wrapped(query):
        calls.append(query)
        return original(query)

    search.search = wrapped
    return calls


def test_sequential_tool_turns_finish_and_persist_github_evidence(client, app, monkeypatch):
    application_id = _prepare(client)
    http = _github_http()
    app.config["GITHUB_HTTP"] = http
    _forbid_live_http(monkeypatch)
    mcp_trace = _trace_mcp(monkeypatch)
    holder = _install_model(app, monkeypatch)
    search_calls = _search_calls(app)
    before_embeddings = GeminiEmbeddingModel.live_calls
    before_tavily = TavilyInternetSearch.live_calls
    assert agent_recursion_limit() == 11
    assert app.config["AI_EVALUATION_MAX_GEMINI_CHAT"] == "8"
    assert app.config["AI_EVALUATION_MAX_TAVILY"] == "2"
    assert app.config["AI_EVALUATION_MAX_GITHUB"] == "8"
    assert app.config["AI_EVALUATION_MAX_MCP"] == "4"

    with app.app_context():
        evaluation_id = AiEvaluation.query.one().id
        completed = process_one(evaluation_id=evaluation_id)
        db.session.expire_all()
        evaluation = db.session.get(AiEvaluation, evaluation_id)
        application = db.session.get(Application, application_id)

    model = holder["model"]
    assert model.requested == [*SEQUENTIAL_TOOLS, "final"]
    assert [item["tool"] for item in mcp_trace] == [
        "get_github_portfolio",
        "inspect_github_repository",
    ]
    assert mcp_trace[0]["arguments"] == {}
    assert mcp_trace[1]["arguments"]["repository"] == "hello"
    assert http.calls == [
        "/users/octocat/repos",
        "/repos/octocat/hello",
        "/repos/octocat/hello/languages",
        "/repos/octocat/hello/contents",
        "/repos/octocat/hello/contents/README.md",
        "/repos/octocat/hello/contents/requirements.txt",
    ]
    assert completed.status == STATUS_COMPLETED
    assert evaluation.status == STATUS_COMPLETED
    assert evaluation.score == 74
    assert evaluation.error_message is None
    github = next(item for item in evaluation.evidence if item.get("source") == "github_mcp")
    assert github["repository_url"] == "https://github.com/octocat/hello"
    assert any(item.get("source") == "rag" for item in evaluation.evidence)
    assert any(
        item.get("chat_model") == app.config["GEMINI_CHAT_MODEL"]
        for item in evaluation.evidence
    )
    assert application.status == STATUS_SUBMITTED
    assert application.github_analysis_consent is True
    assert application.github_profile_url == "https://github.com/octocat"
    assert search_calls == ["Flask"]
    assert model.chat_counts == [1, 2, 3, 4, 5]
    assert GeminiEmbeddingModel.live_calls == before_embeddings
    assert TavilyInternetSearch.live_calls == before_tavily


def test_repeated_tool_calls_stop_at_the_recursion_limit(client, app, monkeypatch):
    application_id = _prepare(client)
    http = _github_http()
    app.config["GITHUB_HTTP"] = http
    _forbid_live_http(monkeypatch)
    mcp_trace = _trace_mcp(monkeypatch)
    holder = _install_model(app, monkeypatch, repeat_tool="get_github_portfolio")

    with app.app_context():
        evaluation_id = AiEvaluation.query.one().id
        failed = process_one(evaluation_id=evaluation_id)
        db.session.expire_all()
        evaluation = db.session.get(AiEvaluation, evaluation_id)
        application = db.session.get(Application, application_id)

    model = holder["model"]
    assert failed.status == STATUS_FAILED
    assert evaluation.status == STATUS_FAILED
    assert "Recursion limit of 11" in evaluation.error_message
    assert application.status == STATUS_SUBMITTED
    assert 1 <= len(model.requested) <= 6
    assert all(name == "get_github_portfolio" for name in model.requested)
    assert len(mcp_trace) <= 4
    assert len(http.calls) <= 4
    assert all(path == "/users/octocat/repos" for path in http.calls)
    assert model.chat_counts
    assert max(model.chat_counts) <= 8
