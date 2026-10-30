"""
Verifies Gemini live adapters read env-only model config and normalize embeddings.
"""

import math

import httpx
import pytest

from agent.evaluation_agent import resolve_gemini_chat_model
from backend.app.config import load_config
from backend.app.model.evaluations.gemini_chat_model import build_gemini_chat_model
from backend.app.model.evaluations.evaluation_run_budget_model import (
    EvaluationRunBudget,
    begin_evaluation_run,
    reset_evaluation_run,
)
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel, l2_normalize
from backend.app.model.rag.cv_evidence_retrieval_model import index_application_snapshot, retrieve_cv_evidence
from backend.app.model.rag.cv_vector_store_model import InMemoryVectorStore


class _StubEmbedding:
    def __init__(self, values):
        self.values = values


class _StubResponse:
    def __init__(self, embeddings):
        self.embeddings = embeddings


class StubGeminiClient:
    """Returns predetermined vectors. Makes no network calls."""

    def __init__(self, vectors=None):
        self.vectors = vectors
        self.last_call = None
        self.models = self

    def embed_content(self, model, contents, config=None):
        self.last_call = {"model": model, "contents": list(contents), "config": config}
        if self.vectors is not None:
            chosen = self.vectors
        else:
            dimensions = _config_dimensions(config)
            chosen = [[1.0] + [0.0] * (dimensions - 1) for _ in contents]
        return _StubResponse([_StubEmbedding(list(values)) for values in chosen])


def _config_dimensions(config):
    if isinstance(config, dict):
        return int(config["output_dimensionality"])
    return int(config.output_dimensionality)


def test_l2_normalize_uses_known_3_4_5_triangle():
    assert l2_normalize([3.0, 4.0]) == [0.6, 0.8]


def test_resolve_gemini_chat_model_prefixes_provider_from_env_value():
    assert resolve_gemini_chat_model("flash-available-in-project") == (
        "google_genai:flash-available-in-project"
    )


def test_resolve_gemini_chat_model_keeps_explicit_provider_prefix():
    assert (
        resolve_gemini_chat_model("google_genai:flash-available-in-project")
        == "google_genai:flash-available-in-project"
    )


def test_resolve_gemini_chat_model_requires_env_value():
    with pytest.raises(RuntimeError, match="GEMINI_CHAT_MODEL"):
        resolve_gemini_chat_model("")
    with pytest.raises(RuntimeError, match="GEMINI_CHAT_MODEL"):
        resolve_gemini_chat_model(None)


def test_gemini_embed_uses_configured_model_and_dimensions(app):
    stub = StubGeminiClient()
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    vectors = GeminiEmbeddingModel(client=stub).embed(["Fictional Python engineer"])
    assert stub.last_call["model"] == "gemini-embedding-001"
    assert _config_dimensions(stub.last_call["config"]) == 768
    assert stub.last_call["contents"] == ["Fictional Python engineer"]
    assert len(vectors) == 1
    assert len(vectors[0]) == 768


def test_gemini_embed_l2_normalizes_non_3072_vectors(app):
    raw = [3.0, 4.0] + [0.0] * 766
    stub = StubGeminiClient(vectors=[raw])
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    vector = GeminiEmbeddingModel(client=stub).embed(["Fictional SQL developer"])[0]
    assert len(vector) == 768
    assert vector[0] == pytest.approx(0.6)
    assert vector[1] == pytest.approx(0.8)
    assert math.isclose(math.sqrt(sum(value * value for value in vector)), 1.0)


def test_gemini_embed_does_not_normalize_3072_vectors(app):
    raw = [3.0, 4.0] + [0.0] * 3070
    stub = StubGeminiClient(vectors=[raw])
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "3072"
    vector = GeminiEmbeddingModel(client=stub).embed(["Fictional Java developer"])[0]
    assert vector == raw


def test_gemini_embed_requires_model_and_dimensions(app):
    stub = StubGeminiClient()
    adapter = GeminiEmbeddingModel(client=stub)
    app.config["GEMINI_EMBEDDING_MODEL"] = ""
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    with pytest.raises(RuntimeError, match="GEMINI_EMBEDDING_MODEL"):
        adapter.embed(["Fictional CV"])
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = ""
    with pytest.raises(RuntimeError, match="GEMINI_EMBEDDING_DIMENSIONS"):
        adapter.embed(["Fictional CV"])


def test_gemini_embed_rejects_mismatched_vector_length(app):
    stub = StubGeminiClient(vectors=[[1.0, 0.0]])
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    with pytest.raises(RuntimeError, match="GEMINI_EMBEDDING_DIMENSIONS"):
        GeminiEmbeddingModel(client=stub).embed(["Fictional CV"])


class TimeoutGeminiClient:
    """Raises an HTTP timeout. Makes no network calls."""

    def __init__(self):
        self.models = self

    def embed_content(self, model, contents, config=None):
        raise httpx.ReadTimeout("Gemini embedding request timed out")


def test_load_config_defaults_embedding_timeout_to_30_seconds(monkeypatch):
    monkeypatch.delenv("GEMINI_EMBEDDING_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("GEMINI_CHAT_TIMEOUT_SECONDS", raising=False)
    config = load_config()
    assert config["GEMINI_EMBEDDING_TIMEOUT_SECONDS"] == "30"
    assert config["GEMINI_CHAT_TIMEOUT_SECONDS"] == "30"


def test_gemini_client_uses_30s_http_timeout_and_disables_retries(app, monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, *, api_key=None, http_options=None, **kwargs):
            captured["api_key_present"] = bool(api_key)
            captured["http_options"] = http_options
            self.models = StubGeminiClient()

    monkeypatch.setattr("google.genai.Client", FakeClient)
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    app.config.pop("GEMINI_EMBEDDING_TIMEOUT_SECONDS", None)
    GeminiEmbeddingModel().embed(["Fictional CV"])
    options = captured["http_options"]
    assert captured["api_key_present"] is True
    assert options.timeout == 30000
    assert options.retry_options is not None
    assert options.retry_options.attempts == 1


def test_gemini_client_honors_configured_timeout_seconds(app, monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, *, api_key=None, http_options=None, **kwargs):
            captured["http_options"] = http_options
            self.models = StubGeminiClient()

    monkeypatch.setattr("google.genai.Client", FakeClient)
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    app.config["GEMINI_EMBEDDING_TIMEOUT_SECONDS"] = "12"
    GeminiEmbeddingModel().embed(["Fictional CV"])
    assert captured["http_options"].timeout == 12000
    assert captured["http_options"].retry_options.attempts == 1


def test_gemini_embed_raises_runtime_error_on_http_timeout(app):
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    with pytest.raises(RuntimeError, match="timed out"):
        GeminiEmbeddingModel(client=TimeoutGeminiClient()).embed(["Fictional CV"])


def test_gemini_embed_timeout_counts_toward_run_budget(app):
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    before = GeminiEmbeddingModel.live_calls
    token = begin_evaluation_run(
        EvaluationRunBudget(gemini_chat=8, gemini_embeddings=1, tavily=2)
    )
    try:
        with pytest.raises(RuntimeError, match="timed out"):
            GeminiEmbeddingModel(client=TimeoutGeminiClient()).embed(["Fictional CV"])
        with pytest.raises(RuntimeError, match="gemini_embeddings request limit exceeded"):
            GeminiEmbeddingModel(client=TimeoutGeminiClient()).embed(["Second"])
    finally:
        reset_evaluation_run(token)
        GeminiEmbeddingModel.live_calls = before


def test_gemini_chat_builder_uses_timeout_and_disables_retries(app, monkeypatch):
    captured = {}

    class FakeChat:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self._generate = lambda *args, **kwargs: None

    monkeypatch.setattr("langchain_google_genai.ChatGoogleGenerativeAI", FakeChat)
    app.config["GEMINI_CHAT_MODEL"] = "flash-available-in-project"
    app.config["APPROVED_GEMINI_CHAT_MODELS"] = ("flash-available-in-project",)
    app.config["GOOGLE_API_KEY"] = "test-key"
    app.config.pop("GEMINI_CHAT_TIMEOUT_SECONDS", None)
    build_gemini_chat_model()
    assert captured["timeout"] == 30.0 or captured["timeout"] == 30
    assert captured["max_retries"] == 1


def test_index_and_retrieve_use_the_same_configured_dimension(app):
    stub = StubGeminiClient()
    app.config["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-001"
    app.config["GEMINI_EMBEDDING_DIMENSIONS"] = "768"
    app.config["AI_EMBEDDING_MODEL"] = GeminiEmbeddingModel(client=stub)
    store = InMemoryVectorStore()
    app.config["CV_VECTOR_STORE"] = store
    application = type(
        "ApplicationStub",
        (),
        {
            "id": 91,
            "job_id": 7,
            "snapshot_version": 1,
            "submitted_cv_text": "Fictional Python engineer with Flask",
        },
    )()
    index_application_snapshot(
        application,
        "fictional-hash",
        snapshot_version=1,
        snapshot_text=application.submitted_cv_text,
    )
    results = retrieve_cv_evidence(91, 1, "Python Flask", top_k=3)
    assert store.chunks
    assert all(len(chunk["embedding"]) == 768 for chunk in store.chunks)
    assert results
    assert stub.last_call is not None
    assert _config_dimensions(stub.last_call["config"]) == 768
