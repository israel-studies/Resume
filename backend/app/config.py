"""
Loads Flask configuration from environment variables without exposing secrets.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv


def load_config():
    load_dotenv()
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
        "GEMINI_EMBEDDING_MODEL": os.environ.get("GEMINI_EMBEDDING_MODEL"),
        "GEMINI_EMBEDDING_DIMENSIONS": os.environ.get("GEMINI_EMBEDDING_DIMENSIONS"),
        "TAVILY_API_KEY": os.environ.get("TAVILY_API_KEY"),
        "AI_WORKER_POLL_SECONDS": os.environ.get("AI_WORKER_POLL_SECONDS", "2"),
        "AI_WORKER_STALE_PROCESSING_SECONDS": os.environ.get(
            "AI_WORKER_STALE_PROCESSING_SECONDS", "600"
        ),
        "AI_USE_FAKES": os.environ.get("AI_USE_FAKES", "").lower() in ("1", "true", "yes"),
    }
