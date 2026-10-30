"""
Verifies password hashing and session-mode authorization helpers in isolation.
"""

from flask import Flask, jsonify

from backend.app.controller.auth_decorators_controller import login_required, mode_required
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.auth.password_hashing_model import hash_password, verify_password


def test_password_hash_is_not_plaintext_and_can_be_verified():
    hashed = hash_password("secret-password")

    assert hashed != "secret-password"
    assert verify_password(hashed, "secret-password") is True
    assert verify_password(hashed, "wrong-password") is False


def _app_with_protected_routes():
    app = Flask(__name__)
    app.secret_key = "test-secret"

    @app.get("/protected")
    @login_required
    def protected():
        return jsonify(ok=True)

    @app.get("/recruiter")
    @mode_required(MODE_RECRUITER)
    def recruiter_only():
        return jsonify(ok=True)

    return app


def test_login_required_rejects_anonymous_request():
    client = _app_with_protected_routes().test_client()

    response = client.get("/protected")

    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthenticated"


def test_mode_required_rejects_candidate_mode_for_recruiter_operation():
    app = _app_with_protected_routes()
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["mode"] = MODE_CANDIDATE

    response = client.get("/recruiter")

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"


def test_mode_required_allows_matching_recruiter_mode():
    app = _app_with_protected_routes()
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["mode"] = MODE_RECRUITER

    response = client.get("/recruiter")

    assert response.status_code == 200
    assert response.get_json() == {"ok": True}
