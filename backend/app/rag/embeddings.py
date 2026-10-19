"""
Creates embeddings for CV chunks and retrieval queries.
"""

import hashlib
import math

from flask import current_app


def l2_normalize(vector):
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


class FakeEmbeddingModel:
    """Deterministic vectors for automated tests. Makes no network calls."""

    def embed(self, texts):
        vectors = []
        for text in texts:
            digest = hashlib.sha256((text or "").encode("utf-8")).digest()
            values = [b / 255.0 for b in digest[:16]]
            vectors.append(l2_normalize(values))
        return vectors


class GeminiEmbeddingModel:
    """Gemini embeddings used only by the live worker, never by pytest."""

    live_calls = 0

    def __init__(self, client=None):
        self._client = client

    def embed(self, texts):
        type(self).live_calls += 1
        model = current_app.config.get("GEMINI_EMBEDDING_MODEL")
        dimensions = current_app.config.get("GEMINI_EMBEDDING_DIMENSIONS")
        if not model:
            raise RuntimeError("GEMINI_EMBEDDING_MODEL is not configured")
        if dimensions is None or dimensions == "":
            raise RuntimeError("GEMINI_EMBEDDING_DIMENSIONS is not configured")
        dimensions = int(dimensions)
        client = self._client if self._client is not None else _create_gemini_client()
        response = client.models.embed_content(
            model=model,
            contents=list(texts),
            config={"output_dimensionality": dimensions},
        )
        vectors = [list(item.values) for item in response.embeddings]
        for vector in vectors:
            if len(vector) != dimensions:
                raise RuntimeError(
                    "Embedding dimension "
                    f"{len(vector)} does not match GEMINI_EMBEDDING_DIMENSIONS={dimensions}"
                )
        if dimensions != 3072:
            vectors = [l2_normalize(vector) for vector in vectors]
        return vectors


def _create_gemini_client():
    from google import genai

    api_key = current_app.config.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not configured")
    return genai.Client(api_key=api_key)


def get_embedding_model():
    configured = current_app.config.get("AI_EMBEDDING_MODEL")
    if configured is not None:
        return configured
    return GeminiEmbeddingModel()
