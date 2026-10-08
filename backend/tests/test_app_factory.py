"""
Verifies Flask application factory startup and the health endpoint.
"""

from flask import Flask
from sqlalchemy.pool import QueuePool

from backend.app import create_app
from backend.app.config import load_config
from backend.app.extensions import db


def test_create_app_returns_flask_application():
    app = create_app()

    assert isinstance(app, Flask)


def test_health_endpoint_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_load_config_enables_pool_pre_ping():
    config = load_config()

    assert config["SQLALCHEMY_ENGINE_OPTIONS"]["pool_pre_ping"] is True
    assert "pool_recycle" not in config["SQLALCHEMY_ENGINE_OPTIONS"]


def test_postgres_engine_keeps_queue_pool_with_pre_ping():
    app = create_app(
        {
            "SECRET_KEY": "test-secret",
            "SQLALCHEMY_DATABASE_URI": "postgresql+psycopg://user:pass@localhost/db",
        }
    )

    with app.app_context():
        assert db.engine.pool._pre_ping is True
        assert isinstance(db.engine.pool, QueuePool)
