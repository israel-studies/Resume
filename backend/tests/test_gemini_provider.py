"""
Verifies Gemini live adapters read env-only model config and normalize embeddings.
"""

import math

import pytest

from agent.evaluation_agent import resolve_gemini_chat_model
from backend.app.rag.embeddings import GeminiEmbeddingModel, l2_normalize
from backend.app.rag.retrieve import index_application_snapshot, retrieve_cv_evidence
from backend.app.rag.vector_store import InMemoryVectorStore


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
