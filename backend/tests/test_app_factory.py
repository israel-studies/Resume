"""
Verifies Flask application factory startup and the health endpoint.
"""

from flask import Flask


def test_create_app_returns_flask_application():
    from backend.app import create_app

    app = create_app()

    assert isinstance(app, Flask)


def test_health_endpoint_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
