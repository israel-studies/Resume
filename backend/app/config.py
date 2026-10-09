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
    }
