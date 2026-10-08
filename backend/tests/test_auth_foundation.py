from flask import Flask, jsonify

from backend.app.auth.decorators import login_required, role_required
from backend.app.auth.passwords import hash_password, verify_password
from backend.app.models.user import ROLE_CANDIDATE, ROLE_HR_RECRUITER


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

    @app.get("/hr")
    @role_required(ROLE_HR_RECRUITER)
    def hr_only():
        return jsonify(ok=True)

    return app


def test_login_required_rejects_anonymous_request():
    client = _app_with_protected_routes().test_client()

    response = client.get("/protected")

    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthenticated"


def test_role_required_rejects_candidate_for_hr_role():
    app = _app_with_protected_routes()
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = ROLE_CANDIDATE

    response = client.get("/hr")

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"


def test_role_required_allows_matching_hr_role():
    app = _app_with_protected_routes()
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = ROLE_HR_RECRUITER

    response = client.get("/hr")

    assert response.status_code == 200
    assert response.get_json() == {"ok": True}
