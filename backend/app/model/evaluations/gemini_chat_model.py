"""
Builds the Gemini Chat model used by the independent evaluation worker.

Live chat requests use a configurable HTTP timeout and do not retry. Each
generation attempt is counted against the active evaluation run budget.
"""

from flask import current_app

from backend.app.config import require_approved_gemini_chat_model
from backend.app.model.evaluations.evaluation_run_budget_model import KIND_GEMINI_CHAT, record_request

DEFAULT_CHAT_TIMEOUT_SECONDS = 30


def resolve_gemini_chat_model(configured):
    if not configured:
        raise RuntimeError("GEMINI_CHAT_MODEL is not configured")
    if ":" not in configured:
        return f"google_genai:{configured}"
    return configured


def chat_timeout_seconds():
    raw = current_app.config.get("GEMINI_CHAT_TIMEOUT_SECONDS")
    if raw is None or raw == "":
        seconds = DEFAULT_CHAT_TIMEOUT_SECONDS
    else:
        seconds = float(raw)
    if seconds <= 0:
        raise RuntimeError("GEMINI_CHAT_TIMEOUT_SECONDS must be positive")
    return seconds


def build_gemini_chat_model(model_spec=None):
    from langchain_google_genai import ChatGoogleGenerativeAI

    spec = model_spec or resolve_gemini_chat_model(
        current_app.config.get("GEMINI_CHAT_MODEL")
    )
    model_name = spec.split(":", 1)[1] if ":" in spec else spec
    require_approved_gemini_chat_model(
        model_name, current_app.config.get("APPROVED_GEMINI_CHAT_MODELS")
    )
    api_key = current_app.config.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not configured")
    model = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        timeout=chat_timeout_seconds(),
        # langchain-google-genai documents max_retries=1 as "no retries".
        # max_retries=0 is documented as "use the Google default (5 retries)".
        max_retries=1,
    )
    return attach_gemini_chat_budget(model)


def attach_gemini_chat_budget(model):
    """Count every chat generation attempt, including failed and timed-out ones."""

    def _wrap(original):
        def wrapped(*args, **kwargs):
            record_request(KIND_GEMINI_CHAT)
            try:
                return original(*args, **kwargs)
            except Exception as exc:
                if _is_chat_timeout(exc):
                    raise RuntimeError("Gemini chat request timed out") from exc
                raise

        return wrapped

    for name in ("_generate", "_agenerate", "_stream", "_astream"):
        original = getattr(model, name, None)
        if original is not None:
            setattr(model, name, _wrap(original))
    return model


def _is_chat_timeout(exc):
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
    return requests is not None and isinstance(exc, requests.Timeout)
