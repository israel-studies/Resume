"""
Resolves Gemini Chat fallback models and classifies availability errors.

Fallback is only for transient HTTP 502/503/504. Quota, auth, invalid requests,
timeouts, and budget errors do not fall back. Selected model ids come from env;
approval comes from the version-controlled approved-models file.
"""

from flask import current_app

from backend.app.config import require_approved_gemini_chat_model
from backend.app.model.evaluations.gemini_chat_model import resolve_gemini_chat_model

TRANSIENT_AVAILABILITY_CODES = frozenset({502, 503, 504})
CHAT_MODEL_EVIDENCE_SOURCE = "system"


def configured_model_id(value):
    spec = resolve_gemini_chat_model(value)
    return spec.split(":", 1)[1] if ":" in spec else spec


def approved_chat_models():
    return current_app.config.get("APPROVED_GEMINI_CHAT_MODELS")


def require_approved_chat_model(model_id):
    return require_approved_gemini_chat_model(model_id, approved_chat_models())


def parse_fallback_models(raw):
    if raw is None or not str(raw).strip():
        return []
    models = []
    for part in str(raw).split(","):
        item = part.strip()
        if not item:
            continue
        models.append(require_approved_chat_model(configured_model_id(item)))
    return models


def resolve_chat_model_sequence(primary=None, fallbacks=None):
    if primary is None:
        primary = current_app.config.get("GEMINI_CHAT_MODEL")
    if fallbacks is None:
        fallbacks = current_app.config.get("GEMINI_CHAT_FALLBACK_MODELS")
    sequence = [require_approved_chat_model(configured_model_id(primary))]
    for model_id in parse_fallback_models(fallbacks):
        if model_id not in sequence:
            sequence.append(model_id)
    return sequence


def chat_model_evidence(model_id):
    return {"source": CHAT_MODEL_EVIDENCE_SOURCE, "chat_model": model_id}


def extract_chat_model(evidence):
    for item in evidence or []:
        if (
            isinstance(item, dict)
            and item.get("source") == CHAT_MODEL_EVIDENCE_SOURCE
            and item.get("chat_model")
        ):
            return item["chat_model"]
    return None


def is_transient_availability_error(exc):
    """True only when an exception chain has HTTP 502, 503, or 504."""
    seen = set()
    current = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if _is_budget_error(current):
            return False
        code = _http_status_code(current)
        if code in TRANSIENT_AVAILABILITY_CODES:
            return True
        if code is not None:
            return False
        if _is_timeout_error(current):
            return False
        current = current.__cause__ or current.__context__
    return False


def _http_status_code(exc):
    code = getattr(exc, "code", None)
    if isinstance(code, int):
        return code
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    if isinstance(status, int):
        return status
    return None


def _is_timeout_error(exc):
    if isinstance(exc, TimeoutError):
        return True
    try:
        import httpx
    except ImportError:
        httpx = None
    if httpx is not None and isinstance(exc, httpx.TimeoutException):
        return True
    try:
        import requests
    except ImportError:
        requests = None
    if requests is not None and isinstance(exc, requests.Timeout):
        return True
    message = str(exc).lower()
    return (
        "gemini chat request timed out" in message
        or "tavily search request timed out" in message
    )


def _is_budget_error(exc):
    return "request limit exceeded" in str(exc).lower()
