"""
Verifies isolated-evaluation safety: request caps, timeouts, and Deep Agent tools.
Uses local fakes and mocks only. Makes no live API or Supabase calls.
"""

import asyncio
import inspect
import json
import threading
from unittest.mock import Mock

import httpx
import pytest
from langchain.tools.tool_node import ToolCallRequest, ToolRuntime
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import GoogleAPIError
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from tavily.errors import TimeoutError as TavilyTimeoutError

from agent.deep_agent_safety import (
    RECRUITMENT_EXCLUDED_DEEP_AGENT_TOOLS,
    ensure_recruitment_harness_profile,
    recruitment_backend,
    recruitment_filesystem_middleware,
    recruitment_filesystem_permissions,
)
from agent.evaluation_agent import (
    DEFAULT_AGENT_RECURSION_LIMIT,
    DeepEvaluationAgent,
    agent_recursion_limit,
)
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.config import load_config
from backend.app.model.evaluations.gemini_chat_model import (
    attach_gemini_chat_budget,
    build_gemini_chat_model,
    chat_timeout_seconds,
)
from backend.app.model.evaluations.evaluation_run_budget_model import (
    KIND_GEMINI_CHAT,
    KIND_GEMINI_EMBEDDINGS,
    KIND_TAVILY,
    EvaluationRunBudget,
    begin_evaluation_run,
    current_evaluation_run_budget,
    record_request,
    reset_evaluation_run,
)
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel
from backend.app.model.search.internet_search_model import TavilyInternetSearch
from deepagents.backends import StateBackend
from deepagents.profiles.harness.harness_profiles import _get_harness_profile


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


class _StubEmbedding:
    def __init__(self, values):
        self.values = values


class _StubResponse:
    def __init__(self, embeddings):
        self.embeddings = embeddings


class StubGeminiClient:
    """Returns predetermined vectors. Makes no network calls."""

    def __init__(self, vectors=None, error=None):
        self.vectors = vectors
        self.error = error
        self.calls = 0
        self.models = self

    def embed_content(self, model, contents, config=None):
        self.calls += 1
        if self.error is not None:
            raise self.error
        dimensions = int(config["output_dimensionality"])
        chosen = self.vectors or [[1.0] + [0.0] * (dimensions - 1) for _ in contents]
        return _StubResponse([_StubEmbedding(list(values)) for values in chosen])


def _prepare_application(client):
    client.post(
        "/auth/register",
        json={"email": "safety-recruiter@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "safety-recruiter@example.com",
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post(
        "/auth/register",
        json={"email": "safety-candidate@example.com", "password": "secret-password"},
    )
    client.post(
        "/auth/login",
        json={
            "email": "safety-candidate@example.com",
            "password": "secret-password",
            "mode": MODE_CANDIDATE,
            "remember_me": False,
        },
    )
    client.put("/candidate/cv", json={"text": "Python developer for safety test"})
    return client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]


def _budget(**overrides):
    values = {"gemini_chat": 8, "gemini_embeddings": 4, "tavily": 2}
    values.update(overrides)
    return EvaluationRunBudget(**values)


def test_load_config_defaults_safety_limits(monkeypatch):
    for name in (
        "GEMINI_CHAT_TIMEOUT_SECONDS",
        "TAVILY_TIMEOUT_SECONDS",
        "AI_AGENT_RECURSION_LIMIT",
        "AI_EVALUATION_MAX_GEMINI_CHAT",
        "AI_EVALUATION_MAX_GEMINI_EMBEDDINGS",
        "AI_EVALUATION_MAX_TAVILY",
        "AI_EVALUATION_MAX_GITHUB",
        "AI_EVALUATION_MAX_MCP",
        "GITHUB_API_TIMEOUT_SECONDS",
    ):
        monkeypatch.delenv(name, raising=False)
    config = load_config()
    assert config["GEMINI_CHAT_TIMEOUT_SECONDS"] == "30"
    assert config["TAVILY_TIMEOUT_SECONDS"] == "30"
    assert DEFAULT_AGENT_RECURSION_LIMIT == 11
    assert config["AI_AGENT_RECURSION_LIMIT"] == "11"
    assert config["AI_EVALUATION_MAX_GEMINI_CHAT"] == "8"
    assert config["AI_EVALUATION_MAX_GEMINI_EMBEDDINGS"] == "4"
    assert config["AI_EVALUATION_MAX_TAVILY"] == "2"
    assert config["AI_EVALUATION_MAX_GITHUB"] == "8"
    assert config["AI_EVALUATION_MAX_MCP"] == "4"
    assert config["GITHUB_API_TIMEOUT_SECONDS"] == "10"


def test_record_request_is_noop_without_active_budget():
    record_request(KIND_GEMINI_CHAT)
    assert current_evaluation_run_budget() is None


def test_gemini_embedding_cap_counts_failed_attempts(app):
    stub = StubGeminiClient(error=RuntimeError("forced embedding failure"))
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    before = GeminiEmbeddingModel.live_calls
    token = begin_evaluation_run(_budget(gemini_embeddings=1))
    try:
        with pytest.raises(RuntimeError, match="forced embedding failure"):
            GeminiEmbeddingModel(client=stub).embed(["Fictional CV"])
        assert stub.calls == 1
        with pytest.raises(RuntimeError, match="gemini_embeddings request limit exceeded"):
            GeminiEmbeddingModel(client=stub).embed(["Second attempt"])
        assert stub.calls == 1
    finally:
        reset_evaluation_run(token)
        GeminiEmbeddingModel.live_calls = before


def test_tavily_cap_counts_failed_attempts(app, monkeypatch):
    calls = {"count": 0}

    class FakeClient:
        def __init__(self, api_key=None):
            self.api_key = api_key

        def search(self, query, **kwargs):
            calls["count"] += 1
            raise RuntimeError("forced tavily failure")

    monkeypatch.setattr("tavily.TavilyClient", FakeClient)
    app.config["TAVILY_API_KEY"] = "test-key"
    before = TavilyInternetSearch.live_calls
    token = begin_evaluation_run(_budget(tavily=1))
    try:
        with pytest.raises(RuntimeError, match="forced tavily failure"):
            TavilyInternetSearch().search("Python")
        assert calls["count"] == 1
        with pytest.raises(RuntimeError, match="tavily request limit exceeded"):
            TavilyInternetSearch().search("Flask")
        assert calls["count"] == 1
    finally:
        reset_evaluation_run(token)
        TavilyInternetSearch.live_calls = before


def test_gemini_chat_cap_is_independent_of_recursion_limit(app):
    app.config["AI_AGENT_RECURSION_LIMIT"] = "100"
    assert agent_recursion_limit() == 100

    class Dummy:
        def _generate(self, *args, **kwargs):
            return "ok"

    token = begin_evaluation_run(_budget(gemini_chat=1))
    try:
        model = attach_gemini_chat_budget(Dummy())
        assert model._generate([]) == "ok"
        with pytest.raises(RuntimeError, match="gemini_chat request limit exceeded"):
            model._generate([])
    finally:
        reset_evaluation_run(token)


def test_gemini_chat_timeout_and_retries_are_configured(app, monkeypatch):
    captured = {}

    class FakeChat:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self._generate = lambda *args, **kwargs: None

    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeChat)
    app.config["GEMINI_CHAT_MODEL"] = "flash-test"
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("flash-test",)
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config.pop("GEMINI_CHAT_TIMEOUT_SECONDS", None)
    build_gemini_chat_model()
    assert captured["timeout"] == 30
    assert captured["max_retries"] == 1
    assert captured["model"] == "flash-test"
    assert chat_timeout_seconds() == 30


def _unavailable_503_response():
    body = json.dumps(
        {
            "error": {
                "code": 503,
                "message": "UNAVAILABLE",
                "status": "UNAVAILABLE",
            }
        }
    ).encode()
    return httpx.Response(
        status_code=503,
        headers={"content-type": "application/json"},
        content=body,
    )


def _mock_503_transport():
    transport = Mock(spec=httpx.BaseTransport)
    transport.handle_request.return_value = _unavailable_503_response()
    return transport


def _chat_with_mock_transport(transport, max_retries, timeout=30):
    return attach_gemini_chat_budget(
        ChatGoogleGenerativeAI(
            model="flash-test",
            google_api_key="test-key",
            timeout=timeout,
            max_retries=max_retries,
            client_args={"transport": transport},
        )
    )


def _disable_retry_wait(monkeypatch):
    import google.genai._api_client as api_client
    import tenacity

    original = api_client.retry_args

    def retry_args_without_wait(options):
        args = original(options)
        if "wait" in args:
            args["wait"] = tenacity.wait_none()
        return args

    monkeypatch.setattr(api_client, "retry_args", retry_args_without_wait)


def test_google_genai_retry_args_single_attempt_for_zero_and_one():
    from google.genai._api_client import retry_args
    from google.genai.types import HttpRetryOptions

    assert retry_args(None)["stop"].max_attempt_number == 1
    assert retry_args(HttpRetryOptions(attempts=0))["stop"].max_attempt_number == 1
    assert retry_args(HttpRetryOptions(attempts=1))["stop"].max_attempt_number == 1
    assert retry_args(HttpRetryOptions())["stop"].max_attempt_number == 5


def test_google_genai_retry_predicate_treats_503_as_retriable():
    from google.genai._api_client import retry_args
    from google.genai.errors import APIError
    from google.genai.types import HttpRetryOptions

    predicate = retry_args(HttpRetryOptions(attempts=5))["retry"].predicate
    try:
        APIError.raise_for_response(_unavailable_503_response())
        raise AssertionError("expected APIError")
    except APIError as exc:
        assert exc.code == 503
        assert predicate(exc) is True


def test_production_chat_builder_503_makes_exactly_one_http_attempt(app, monkeypatch):
    transport = _mock_503_transport()
    real_cls = ChatGoogleGenerativeAI

    def factory(**kwargs):
        kwargs["client_args"] = {"transport": transport}
        return real_cls(**kwargs)

    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", factory)
    app.config["GEMINI_CHAT_MODEL"] = "flash-test"
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("flash-test",)
    app.config["GOOGLE_API_KEY"] = "test-key"
    token = begin_evaluation_run(_budget(gemini_chat=8))
    try:
        model = build_gemini_chat_model()
        with pytest.raises(GoogleAPIError, match="503"):
            model.invoke([HumanMessage(content="fictional evaluation prompt")])
        assert transport.handle_request.call_count == 1
        assert current_evaluation_run_budget().counts[KIND_GEMINI_CHAT] == 1
    finally:
        reset_evaluation_run(token)


def test_inner_sdk_retries_do_not_increment_chat_budget(app, monkeypatch):
    _disable_retry_wait(monkeypatch)
    transport = _mock_503_transport()
    token = begin_evaluation_run(_budget(gemini_chat=8))
    try:
        model = _chat_with_mock_transport(transport, max_retries=2)
        with pytest.raises(GoogleAPIError, match="503"):
            model.invoke([HumanMessage(content="fictional evaluation prompt")])
        assert transport.handle_request.call_count == 2
        assert current_evaluation_run_budget().counts[KIND_GEMINI_CHAT] == 1
    finally:
        reset_evaluation_run(token)


def test_gemini_chat_wraps_http_timeout(app):
    class Dummy:
        def _generate(self, *args, **kwargs):
            raise httpx.ReadTimeout("chat timed out")

    token = begin_evaluation_run(_budget(gemini_chat=8))
    try:
        model = attach_gemini_chat_budget(Dummy())
        with pytest.raises(RuntimeError, match="Gemini chat request timed out"):
            model._generate([])
        assert current_evaluation_run_budget().counts[KIND_GEMINI_CHAT] == 1
    finally:
        reset_evaluation_run(token)


def test_tavily_search_passes_sdk_timeout_and_does_not_retry(app, monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, api_key=None):
            captured["api_key"] = api_key

        def search(self, query, **kwargs):
            captured["kwargs"] = kwargs
            return {"results": []}

    monkeypatch.setattr("tavily.TavilyClient", FakeClient)
    app.config["TAVILY_API_KEY"] = "test-key"
    app.config.pop("TAVILY_TIMEOUT_SECONDS", None)
    before = TavilyInternetSearch.live_calls
    try:
        TavilyInternetSearch().search("Python")
    finally:
        TavilyInternetSearch.live_calls = before
    assert captured["kwargs"]["timeout"] == 30
    assert "retries" not in captured["kwargs"]
    assert captured["kwargs"].get("max_retries") is None


def test_tavily_search_wraps_sdk_timeout(app, monkeypatch):
    class FakeClient:
        def __init__(self, api_key=None):
            pass

        def search(self, query, **kwargs):
            raise TavilyTimeoutError(30)

    monkeypatch.setattr("tavily.TavilyClient", FakeClient)
    app.config["TAVILY_API_KEY"] = "test-key"
    before = TavilyInternetSearch.live_calls
    try:
        with pytest.raises(RuntimeError, match="Tavily search request timed out"):
            TavilyInternetSearch().search("Python")
    finally:
        TavilyInternetSearch.live_calls = before


def test_recruitment_filesystem_middleware_removes_shell_and_write_tools():
    middleware = recruitment_filesystem_middleware()
    names = {tool.name for tool in middleware.tools}
    assert names == {"read_file"}
    assert "execute" not in names
    assert "write_file" not in names
    assert "task" not in names
    assert middleware._permissions
    assert middleware._permissions[0].mode == "deny"


def test_recruitment_backend_is_in_memory_state_backend():
    assert isinstance(recruitment_backend(), StateBackend)
    permissions = recruitment_filesystem_permissions()
    assert permissions[0].mode == "deny"


def test_recruitment_harness_excludes_builtin_tools():
    ensure_recruitment_harness_profile()
    profile = _get_harness_profile("google_genai")
    assert RECRUITMENT_EXCLUDED_DEEP_AGENT_TOOLS <= set(profile.excluded_tools)
    assert profile.general_purpose_subagent.enabled is False


def test_deep_evaluation_agent_uses_recursion_limit_and_restricted_tools(
    client, app, monkeypatch
):
    application_id = _prepare_application(client)
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    captured = {}

    class FakeGraph:
        def invoke(self, payload, config=None):
            captured["config"] = config
            captured["payload"] = payload

            class Message:
                content = "Advisory summary only"

            return {"messages": [Message()]}

    def fake_create_deep_agent(**kwargs):
        captured["kwargs"] = kwargs
        return FakeGraph()

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model",
        lambda model_spec=None: object(),
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config["AI_AGENT_RECURSION_LIMIT"] = "8"
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["score"] is None
    assert "Advisory" in result["summary"]
    assert captured["config"]["recursion_limit"] == 8
    tool_names = {tool.name for tool in captured["kwargs"]["middleware"][0].tools}
    assert tool_names == {"read_file"}
    assert isinstance(captured["kwargs"]["backend"], StateBackend)
    assert captured["kwargs"]["permissions"][0].mode == "deny"
    assert captured["kwargs"]["middleware"][0]._permissions[0].mode == "deny"
    tools = captured["kwargs"]["tools"]
    assert len(tools) == 2


class _DummyGoogleChat(BaseChatModel):
    """Local chat model that reports the google_genai provider. Makes no network calls."""

    model: str = "flash-test"

    @property
    def _llm_type(self):
        return "dummy"

    def _get_ls_params(self, **kwargs):
        return {"ls_provider": "google_genai", "ls_model_name": "flash-test"}

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="ok"))])


def _restricted_agent(retrieve=None, search=None):
    ensure_recruitment_harness_profile()

    @tool
    def retrieve_cv_evidence(query: str) -> str:
        """Retrieve CV evidence."""
        if retrieve is not None:
            return retrieve(query)
        return "rag:" + query

    @tool
    def search_professional_context(query: str) -> str:
        """Search professional context."""
        if search is not None:
            return search(query)
        return "search:" + query

    return create_deep_agent_for_audit(retrieve_cv_evidence, search_professional_context)


def create_deep_agent_for_audit(retrieve_tool, search_tool):
    from deepagents import create_deep_agent

    return create_deep_agent(
        model=_DummyGoogleChat(),
        tools=[retrieve_tool, search_tool],
        middleware=[recruitment_filesystem_middleware()],
        permissions=recruitment_filesystem_permissions(),
        backend=recruitment_backend(),
        system_prompt="advisory",
    )


def test_runtime_executor_only_registers_read_file_plus_recruitment_tools():
    agent = _restricted_agent()
    tool_names = set(agent.nodes["tools"].bound._tools_by_name)
    assert tool_names == {
        "read_file",
        "retrieve_cv_evidence",
        "search_professional_context",
    }
    for banned in ("execute", "write_file", "edit_file", "ls", "glob", "grep", "task", "delete"):
        assert banned not in tool_names


def test_excluded_builtin_tool_calls_are_rejected_before_side_effects():
    side_effects = []

    def retrieve(query):
        side_effects.append(("retrieve", query))
        return "rag:" + query

    def search(query):
        side_effects.append(("search", query))
        return "search:" + query

    agent = _restricted_agent(retrieve=retrieve, search=search)
    tools_runnable = agent.nodes["tools"].bound
    read_tool = tools_runnable._tools_by_name["read_file"]
    original_read = read_tool.func

    def spying_read(*args, **kwargs):
        side_effects.append("read_file_executed")
        return original_read(*args, **kwargs)

    read_tool.func = spying_read
    runtime = ToolRuntime(
        state={},
        context=None,
        config={},
        stream_writer=lambda *args, **kwargs: None,
        tool_call_id="x",
        store=None,
    )

    def handler(request):
        side_effects.append(("handler_ran", request.tool_call["name"]))
        name = request.tool_call["name"]
        tool = tools_runnable._tools_by_name.get(name)
        if tool is None:
            return ToolMessage(
                content="missing",
                tool_call_id=request.tool_call["id"],
                name=name,
                status="error",
            )
        return ToolMessage(
            content=str(tool.func(request.tool_call["args"]["query"])),
            tool_call_id=request.tool_call["id"],
            name=name,
        )

    def invoke(name, args):
        request = ToolCallRequest(
            tool_call={"name": name, "args": args, "id": "c-" + name, "type": "tool_call"},
            tool=tools_runnable._tools_by_name.get(name),
            state={},
            runtime=runtime,
        )
        return tools_runnable._wrap_tool_call(request, handler)

    for banned in ("execute", "read_file", "write_file", "task", "ls"):
        result = invoke(banned, {"file_path": "/secret.txt", "command": "echo pwned"})
        assert isinstance(result, ToolMessage)
        assert result.status == "error"
        assert f"{banned} is not available" in result.content

    allowed = invoke("retrieve_cv_evidence", {"query": "Python"})
    assert "rag:Python" in allowed.content
    assert "read_file_executed" not in side_effects
    assert ("handler_ran", "execute") not in side_effects
    assert ("handler_ran", "read_file") not in side_effects
    assert ("retrieve", "Python") in side_effects


def test_read_file_is_permission_denied_if_exclusion_is_bypassed():
    middleware = recruitment_filesystem_middleware()
    read_tool = next(tool for tool in middleware.tools if tool.name == "read_file")
    runtime = ToolRuntime(
        state={},
        context=None,
        config={},
        stream_writer=lambda *args, **kwargs: None,
        tool_call_id="read-1",
        store=None,
    )
    result = read_tool.func("/secret.txt", runtime)
    assert isinstance(result, ToolMessage)
    assert result.status == "error"
    assert "permission denied" in result.content


def test_chat_budget_counts_invoke_ainvoke_stream_and_astream_before_inner_call():
    class PathModel:
        def __init__(self):
            self.inner_calls = []

        def _generate(self, *args, **kwargs):
            self.inner_calls.append("generate")
            return "g"

        async def _agenerate(self, *args, **kwargs):
            self.inner_calls.append("agenerate")
            return "ag"

        def _stream(self, *args, **kwargs):
            self.inner_calls.append("stream")
            yield "s"

        async def _astream(self, *args, **kwargs):
            self.inner_calls.append("astream")
            yield "as"

    model = attach_gemini_chat_budget(PathModel())
    token = begin_evaluation_run(_budget(gemini_chat=4))
    try:
        assert model._generate([]) == "g"
        assert asyncio.run(model._agenerate([])) == "ag"
        assert list(model._stream([])) == ["s"]

        async def collect_astream():
            return [chunk async for chunk in model._astream([])]

        assert asyncio.run(collect_astream()) == ["as"]
        assert model.inner_calls == ["generate", "agenerate", "stream", "astream"]
        with pytest.raises(RuntimeError, match="gemini_chat request limit exceeded"):
            model._generate([])
        assert model.inner_calls == ["generate", "agenerate", "stream", "astream"]
    finally:
        reset_evaluation_run(token)


def test_chat_budget_wraps_langchain_invoke_path():
    class CountingChat(BaseChatModel):
        inner_calls: int = 0

        @property
        def _llm_type(self):
            return "counting"

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            type(self).inner_calls += 1
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="ok"))]
            )

    CountingChat.inner_calls = 0
    model = attach_gemini_chat_budget(CountingChat())
    token = begin_evaluation_run(_budget(gemini_chat=1))
    try:
        assert model.invoke([HumanMessage(content="hi")]).content == "ok"
        assert CountingChat.inner_calls == 1
        with pytest.raises(RuntimeError, match="gemini_chat request limit exceeded"):
            model.invoke([HumanMessage(content="again")])
        assert CountingChat.inner_calls == 1
    finally:
        reset_evaluation_run(token)


def test_budget_propagates_into_deep_agent_tool_execution(client, app, monkeypatch):
    application_id = _prepare_application(client)
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    embedding_calls = {"n": 0}
    tavily_calls = {"n": 0}

    class StubClient:
        def __init__(self):
            self.models = self

        def embed_content(self, model, contents, config=None):
            embedding_calls["n"] += 1
            dimensions = int(config["output_dimensionality"])
            vectors = [[1.0] + [0.0] * (dimensions - 1) for _ in contents]
            return _StubResponse([_StubEmbedding(list(values)) for values in vectors])

    class FakeTavily:
        def __init__(self, api_key=None):
            pass

        def search(self, query, **kwargs):
            tavily_calls["n"] += 1
            return {"results": []}

    monkeypatch.setattr("tavily.TavilyClient", FakeTavily)
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    app.config["AI_EMBEDDING_MODEL"] = GeminiEmbeddingModel(client=StubClient())
    app.config["INTERNET_SEARCH"] = TavilyInternetSearch()
    app.config["TAVILY_API_KEY"] = "test-key"
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config["AI_EVALUATION_MAX_TAVILY"] = "1"
    app.config["AI_EVALUATION_MAX_GEMINI_EMBEDDINGS"] = "20"
    before_gemini = GeminiEmbeddingModel.live_calls
    before_tavily = TavilyInternetSearch.live_calls

    def fake_create_deep_agent(**kwargs):
        retrieve, search = kwargs["tools"]

        class FakeGraph:
            def invoke(self, payload, config=None):
                retrieve("Python")
                search("Flask")
                search("Django")
                return {"messages": [AIMessage(content="should not complete")]}

        return FakeGraph()

    monkeypatch.setattr("deepagents.create_deep_agent", fake_create_deep_agent)
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model",
        lambda model_spec=None: object(),
    )
    try:
        with pytest.raises(RuntimeError, match="tavily request limit exceeded"):
            DeepEvaluationAgent().evaluate(evaluation)
        assert tavily_calls["n"] == 1
        assert embedding_calls["n"] >= 1
    finally:
        GeminiEmbeddingModel.live_calls = before_gemini
        TavilyInternetSearch.live_calls = before_tavily


def test_run_budgets_are_isolated_across_threads():
    results = {}
    errors = {}

    def worker(name, limit):
        token = begin_evaluation_run(_budget(gemini_chat=limit))
        try:
            record_request(KIND_GEMINI_CHAT)
            results[name] = current_evaluation_run_budget().counts[KIND_GEMINI_CHAT]
            if limit == 1:
                try:
                    record_request(KIND_GEMINI_CHAT)
                except RuntimeError as exc:
                    errors[name] = str(exc)
        finally:
            reset_evaluation_run(token)

    first = threading.Thread(target=worker, args=("strict", 1))
    second = threading.Thread(target=worker, args=("wide", 8))
    first.start()
    second.start()
    first.join()
    second.join()
    assert "request limit exceeded" in errors["strict"]
    assert results["wide"] == 1
    assert current_evaluation_run_budget() is None


def test_tavily_sdk_search_has_no_retry_loop_and_session_has_no_retries():
    from tavily import TavilyClient

    source = inspect.getsource(TavilyClient._search)
    assert "session.post" in source
    assert "for " not in source.split("session.post")[1]
    assert "while " not in source
    client = TavilyClient(api_key="local-audit-key")
    for adapter in client.session.adapters.values():
        retries = adapter.max_retries
        total = getattr(retries, "total", retries)
        assert total == 0
