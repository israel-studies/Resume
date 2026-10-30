"""
Verifies the two GitHub tools over MCP tools/list and tools/call.

HTTP is mocked. No live GitHub, Gemini, Tavily, or Supabase calls.
"""

import asyncio
import base64
import inspect

import httpx
import pytest

from agent.mcp.client import call_github_mcp_tool, list_github_mcp_tools
from agent.mcp.github_http import (
    FakeGithubHttp,
    GithubApiClient,
    GithubRejected,
    GithubUnavailable,
)
from agent.mcp.github_tools import inspect_payload, portfolio_payload
from backend.app.model.evaluations.evaluation_run_budget_model import begin_evaluation_run, reset_evaluation_run
from backend.app.model.evaluations.evaluation_run_budget_model import EvaluationRunBudget


def _readme(text):
    return {
        "type": "file",
        "name": "README.md",
        "size": len(text),
        "encoding": "base64",
        "content": base64.b64encode(text.encode()).decode(),
        "html_url": "https://github.com/octocat/hello/blob/main/README.md",
    }


def _portfolio_http():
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
            },
            {
                "name": "secret",
                "private": True,
                "owner": {"login": "octocat"},
            },
        ],
    }
    return http


def _repo_http():
    http = FakeGithubHttp("octocat")
    http.routes["/repos/octocat/hello"] = {
        "status": 200,
        "body": {"private": False, "name": "hello", "owner": {"login": "octocat"}},
    }
    http.routes["/repos/octocat/hello/languages"] = {
        "status": 200,
        "body": {"Python": 120},
    }
    http.routes["/repos/octocat/hello/contents"] = {
        "status": 200,
        "body": [
            {"type": "file", "name": "README.md"},
            {"type": "file", "name": "requirements.txt"},
            {"type": "dir", "name": "tests", "html_url": "https://github.com/octocat/hello/tree/main/tests"},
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


def test_tools_list_exposes_exactly_the_two_github_tools():
    names = asyncio.run(list_github_mcp_tools("octocat", FakeGithubHttp("octocat")))
    assert names == ["get_github_portfolio", "inspect_github_repository"]


def test_portfolio_and_inspect_work_through_mcp_tools_call():
    portfolio_http = _portfolio_http()
    portfolio = call_github_mcp_tool(
        "get_github_portfolio",
        {"username": "hubot", "profile_url": "https://github.com/hubot"},
        "https://github.com/octocat",
        portfolio_http,
    )
    assert portfolio["status"] == "ok"
    assert portfolio["source"] == "github_mcp"
    assert portfolio["profile_url"] == "https://github.com/octocat"
    assert [item["name"] for item in portfolio["repositories"]] == ["hello"]
    assert portfolio_http.calls == ["/users/octocat/repos"]
    assert "does not prove" in " ".join(portfolio["limitations"]).lower() or any(
        "authorship" in item.lower() for item in portfolio["limitations"]
    )

    repo_http = _repo_http()
    inspected = call_github_mcp_tool(
        "inspect_github_repository",
        {"repository": "hello", "technical_focus": "Flask", "owner": "hubot"},
        "https://github.com/octocat",
        repo_http,
    )
    assert inspected["status"] == "ok"
    assert inspected["repository_url"] == "https://github.com/octocat/hello"
    assert inspected["languages"][0]["language"] == "Python"
    assert inspected["readme_findings"][0]["source_url"].startswith("https://github.com/octocat/hello/")
    assert "Flask" in inspected["frameworks"][0]["declared"]
    assert inspected["test_evidence"]
    assert all(not path.startswith("/users/hubot") for path in repo_http.calls)


def test_scope_violations_and_ssrf_make_no_github_request():
    http = FakeGithubHttp("octocat")
    rejected = call_github_mcp_tool(
        "inspect_github_repository",
        {"repository": "https://github.com/hubot/hello"},
        "https://github.com/octocat",
        http,
    )
    assert rejected["status"] == "rejected"
    assert http.calls == []

    client = GithubApiClient("octocat")
    with pytest.raises(GithubRejected):
        client.get_json("https://127.0.0.1/latest/meta-data")
    with pytest.raises(GithubRejected):
        client.get_json("//evil.example/users/octocat")
    with pytest.raises(GithubRejected):
        client.get_json("/users/hubot/repos")
    with pytest.raises(GithubRejected):
        client.get_json("/repos/octocat/hello/contents/../secrets")
    assert client.calls == []


def test_api_client_stays_on_the_github_api_host(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 200
        content = b"[]"

        def json(self):
            return []

    class FakeClient:
        def __init__(self, *args, **kwargs):
            captured["kwargs"] = kwargs

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None, headers=None):
            captured["url"] = url
            captured["params"] = params
            captured["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    payload = GithubApiClient("octocat").get_json(
        "/users/octocat/repos",
        {"per_page": 10, "type": "public", "sort": "updated", "page": 1},
    )
    assert payload == []
    assert captured["url"] == "https://api.github.com/users/octocat/repos"
    assert captured["kwargs"]["follow_redirects"] is False
    assert "Authorization" not in captured["headers"]
    assert captured["params"]["type"] == "public"


def test_rate_limit_timeout_and_malformed_responses_are_unavailable():
    limited = FakeGithubHttp("octocat")
    limited.routes["/users/octocat/repos"] = {"status": 429, "body": {}}
    assert portfolio_payload(limited, "octocat")["status"] == "unavailable"

    timed_out = FakeGithubHttp("octocat")
    timed_out.error = GithubUnavailable("GitHub request timed out")
    assert portfolio_payload(timed_out, "octocat")["status"] == "unavailable"

    missing = FakeGithubHttp("octocat")
    missing.routes["/repos/octocat/hello"] = {"status": 404, "body": {}}
    assert inspect_payload(missing, "octocat", "hello")["status"] == "unavailable"

    malformed = FakeGithubHttp("octocat")
    malformed.routes["/users/octocat/repos"] = {"status": 200, "body": {"message": "nope"}}
    assert portfolio_payload(malformed, "octocat")["status"] == "unavailable"


def test_private_repository_is_not_inspected():
    http = FakeGithubHttp("octocat")
    http.routes["/repos/octocat/hello"] = {"status": 200, "body": {"private": True}}
    http.routes["/repos/octocat/hello/languages"] = {"status": 200, "body": {}}
    http.routes["/repos/octocat/hello/contents"] = {"status": 200, "body": []}
    result = inspect_payload(http, "octocat", "hello")
    assert result["status"] == "unavailable"
    assert "/repos/octocat/hello/contents/README.md" not in http.calls


def test_github_and_mcp_budgets_bound_the_call(app):
    http = _portfolio_http()
    token = begin_evaluation_run(
        EvaluationRunBudget(gemini_chat=8, gemini_embeddings=4, tavily=2, github=8, mcp=1)
    )
    try:
        with app.app_context():
            first = call_github_mcp_tool(
                "get_github_portfolio", {}, "https://github.com/octocat", http
            )
            second = call_github_mcp_tool(
                "get_github_portfolio", {}, "https://github.com/octocat", http
            )
    finally:
        reset_evaluation_run(token)
    assert first["status"] == "ok"
    assert second["status"] == "unavailable"
    assert http.calls == ["/users/octocat/repos"]


def test_github_modules_do_not_execute_code_or_touch_applications():
    sources = [
        inspect.getsource(portfolio_payload),
        inspect.getsource(inspect_payload),
        inspect.getsource(GithubApiClient.get_json),
    ]
    banned = (
        "subprocess",
        "os.system",
        "git clone",
        "db.session.commit",
        "Authorization",
        "AcceptApplication",
        "RejectApplication",
    )
    for source in sources:
        for token in banned:
            assert token not in source
