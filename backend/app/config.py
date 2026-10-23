"""
Loads Flask configuration from environment variables and the approved-model file.
Does not expose secrets.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_APPROVED_AI_MODELS_PATH = Path("config") / "approved_ai_models.yaml"


def project_root():
    return Path(__file__).resolve().parents[2]


def default_approved_ai_models_path():
    return project_root() / DEFAULT_APPROVED_AI_MODELS_PATH


def approved_ai_models_path(raw=None):
    if raw is None:
        raw = os.environ.get("APPROVED_AI_MODELS_PATH")
    if raw is not None and str(raw).strip():
        return Path(raw)
    return default_approved_ai_models_path()


def load_approved_gemini_chat_models(path):
    """Load chat model ids from the restricted approved-models YAML file."""
    source = Path(path)
    if not source.is_file():
        raise RuntimeError(f"Approved AI models file is missing: {source}")
    models = []
    seen_header = False
    for line_number, raw_line in enumerate(
        source.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line == "chat_models:":
            if seen_header:
                raise RuntimeError(
                    "approved AI models file has a duplicate chat_models key"
                )
            seen_header = True
            continue
        if not seen_header:
            raise RuntimeError(
                f"approved AI models file line {line_number} is invalid"
            )
        if line.startswith("- "):
            model_id = line[2:].strip().strip("\"'")
            if not model_id:
                raise RuntimeError(
                    f"approved AI models file line {line_number} has an empty model id"
                )
            if model_id not in models:
                models.append(model_id)
            continue
        raise RuntimeError(f"approved AI models file line {line_number} is invalid")
    if not seen_header or not models:
        raise RuntimeError("approved AI models file must list chat_models")
    return tuple(models)


def require_approved_gemini_chat_model(model_id, approved=None):
    if not approved:
        raise RuntimeError("APPROVED_GEMINI_CHAT_MODELS is not configured")
    if model_id not in set(approved):
        raise RuntimeError(f"{model_id} is not an approved Gemini Chat model")
    return model_id


def load_config():
    load_dotenv()
    models_path = approved_ai_models_path()
    return {
        "SECRET_KEY": os.environ.get("SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": os.environ.get("DATABASE_URL"),
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "pool_pre_ping": True,
        },
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "PERMANENT_SESSION_LIFETIME": timedelta(days=30),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": False,
        "MAX_CONTENT_LENGTH": 6 * 1024 * 1024,
        "SUPABASE_URL": os.environ.get("SUPABASE_URL"),
        "SUPABASE_SERVICE_ROLE_KEY": os.environ.get("SUPABASE_SERVICE_ROLE_KEY"),
        "SUPABASE_RESUMES_BUCKET": os.environ.get("SUPABASE_RESUMES_BUCKET", "resumes"),
        "GOOGLE_API_KEY": os.environ.get("GOOGLE_API_KEY"),
        "GEMINI_CHAT_MODEL": os.environ.get("GEMINI_CHAT_MODEL"),
        "GEMINI_CHAT_FALLBACK_MODELS": os.environ.get("GEMINI_CHAT_FALLBACK_MODELS"),
        "APPROVED_AI_MODELS_PATH": str(models_path),
        "APPROVED_GEMINI_CHAT_MODELS": load_approved_gemini_chat_models(models_path),
        "GEMINI_CHAT_TIMEOUT_SECONDS": os.environ.get(
            "GEMINI_CHAT_TIMEOUT_SECONDS", "30"
        ),
        "GEMINI_EMBEDDING_MODEL": os.environ.get("GEMINI_EMBEDDING_MODEL"),
        "GEMINI_EMBEDDING_DIMENSIONS": os.environ.get("GEMINI_EMBEDDING_DIMENSIONS"),
        "GEMINI_EMBEDDING_TIMEOUT_SECONDS": os.environ.get(
            "GEMINI_EMBEDDING_TIMEOUT_SECONDS", "30"
        ),
        "TAVILY_API_KEY": os.environ.get("TAVILY_API_KEY"),
        "TAVILY_TIMEOUT_SECONDS": os.environ.get("TAVILY_TIMEOUT_SECONDS", "30"),
        "AI_WORKER_POLL_SECONDS": os.environ.get("AI_WORKER_POLL_SECONDS", "2"),
        "AI_WORKER_STALE_PROCESSING_SECONDS": os.environ.get(
            "AI_WORKER_STALE_PROCESSING_SECONDS", "600"
        ),
        # Graph steps. Keep equal to DEFAULT_AGENT_RECURSION_LIMIT.
        "AI_AGENT_RECURSION_LIMIT": os.environ.get("AI_AGENT_RECURSION_LIMIT", "11"),
        "AI_EVALUATION_MAX_GEMINI_CHAT": os.environ.get(
            "AI_EVALUATION_MAX_GEMINI_CHAT", "8"
        ),
        "AI_EVALUATION_MAX_GEMINI_EMBEDDINGS": os.environ.get(
            "AI_EVALUATION_MAX_GEMINI_EMBEDDINGS", "4"
        ),
        "AI_EVALUATION_MAX_TAVILY": os.environ.get("AI_EVALUATION_MAX_TAVILY", "2"),
        "AI_EVALUATION_MAX_GITHUB": os.environ.get("AI_EVALUATION_MAX_GITHUB", "8"),
        "AI_EVALUATION_MAX_MCP": os.environ.get("AI_EVALUATION_MAX_MCP", "4"),
        "GITHUB_API_TIMEOUT_SECONDS": os.environ.get("GITHUB_API_TIMEOUT_SECONDS", "10"),
        "AI_USE_FAKES": os.environ.get("AI_USE_FAKES", "").lower() in ("1", "true", "yes"),
    }
