"""
Verifies F-001 registration, login modes, session, and authorization seams.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.entities.domain_event_model import DomainEvent
from backend.app.model.entities.user_model import User


def _register(client, email="user@example.com", password="secret-password", **extra):
    payload = {"email": email, "password": password}
    payload.update(extra)
    return client.post("/auth/register", json=payload)


def _login(
    client,
    email="user@example.com",
    password="secret-password",
    mode=MODE_CANDIDATE,
    remember_me=False,
):
    return client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
            "mode": mode,
            "remember_me": remember_me,
        },
    )


def test_register_creates_one_user_without_permanent_role(client, app):
    response = _register(client)

    assert response.status_code == 201
    body = response.get_json()
    assert body["email"] == "user@example.com"
    assert "id" in body
    assert "password" not in body
    assert "password_hash" not in body
    assert "role" not in body

    with app.app_context():
        users = User.query.all()
        assert len(users) == 1
        assert users[0].email == "user@example.com"
        assert users[0].password_hash != "secret-password"
        assert "role" not in users[0].__table__.columns
        events = DomainEvent.query.filter_by(event_type="UserRegistered").all()
        assert len(events) == 1
        assert events[0].payload == {"email": "user@example.com"}


def test_register_rejects_duplicate_email(client):
    assert _register(client).status_code == 201

    response = _register(client)

    assert response.status_code == 409
    assert response.get_json()["error"] == "email already exists"


def test_register_rejects_short_password(client, app):
    response = _register(client, password="short")

    assert response.status_code == 400
    assert "8" in response.get_json()["error"]
    with app.app_context():
        assert User.query.count() == 0


def test_register_ignores_mode_and_stays_mode_neutral(client, app):
    response = _register(client, mode=MODE_RECRUITER)

    assert response.status_code == 201
    body = response.get_json()
    assert "mode" not in body
    assert "role" not in body
    with app.app_context():
        user = User.query.one()
        assert "role" not in user.__table__.columns


def test_same_credentials_login_as_candidate(client):
    _register(client)

    response = _login(client, mode=MODE_CANDIDATE)

    assert response.status_code == 200
    body = response.get_json()
    assert body["email"] == "user@example.com"
    assert body["mode"] == MODE_CANDIDATE
    assert "id" in body
    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.get_json()["mode"] == MODE_CANDIDATE
    dashboard = client.get("/candidate/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["mode"] == MODE_CANDIDATE


def test_same_credentials_login_as_recruiter(client):
    _register(client)

    response = _login(client, mode=MODE_RECRUITER)

    assert response.status_code == 200
    assert response.get_json()["mode"] == MODE_RECRUITER
    dashboard = client.get("/recruiter/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["mode"] == MODE_RECRUITER


def test_selected_mode_is_stored_in_server_session(client):
    _register(client)
    _login(client, mode=MODE_RECRUITER)

    with client.session_transaction() as session:
        assert session["user_id"] is not None
        assert session["mode"] == MODE_RECRUITER


def test_candidate_session_cannot_access_recruiter_dashboard(client):
    _register(client)
    _login(client, mode=MODE_CANDIDATE)

    response = client.get("/recruiter/dashboard")

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"


def test_recruiter_session_cannot_access_candidate_dashboard(client):
    _register(client)
    _login(client, mode=MODE_RECRUITER)

    response = client.get("/candidate/dashboard")

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"


def test_frontend_mode_header_cannot_bypass_authorization(client):
    _register(client)
    _login(client, mode=MODE_CANDIDATE)

    response = client.get(
        "/recruiter/dashboard",
        headers={"X-Login-Mode": MODE_RECRUITER},
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"
    me = client.get("/auth/me")
    assert me.get_json()["mode"] == MODE_CANDIDATE


def test_logout_invalidates_session(client):
    _register(client)
    _login(client, mode=MODE_CANDIDATE)

    response = client.post("/auth/logout")

    assert response.status_code == 200
    assert client.get("/auth/me").status_code == 401
    assert client.get("/candidate/dashboard").status_code == 401
    assert client.get("/recruiter/dashboard").status_code == 401
    with client.session_transaction() as session:
        assert session.get("user_id") is None
        assert session.get("mode") is None


def test_authenticated_user_switches_mode_without_new_login(client):
    _register(client)
    _login(client, mode=MODE_CANDIDATE)
    assert client.get("/recruiter/dashboard").status_code == 403

    switch = client.post("/auth/mode", json={"mode": MODE_RECRUITER})
    assert switch.status_code == 200
    assert switch.get_json()["mode"] == MODE_RECRUITER
    assert client.get("/auth/me").get_json()["mode"] == MODE_RECRUITER
    assert client.get("/recruiter/dashboard").status_code == 200
    assert client.get("/candidate/dashboard").status_code == 403

    back = client.post("/auth/mode", json={"mode": MODE_CANDIDATE})
    assert back.status_code == 200
    assert client.get("/candidate/dashboard").status_code == 200


def test_mode_switch_requires_login_and_valid_mode(client):
    assert client.post("/auth/mode", json={"mode": MODE_RECRUITER}).status_code == 401

    _register(client)
    _login(client, mode=MODE_CANDIDATE)
    assert client.post("/auth/mode", json={"mode": "admin"}).status_code == 400
    assert client.get("/auth/me").get_json()["mode"] == MODE_CANDIDATE


def test_candidate_and_recruiter_dashboards_differ(client):
    _register(client)

    _login(client, mode=MODE_CANDIDATE)
    candidate = client.get("/candidate/dashboard").get_json()
    client.post("/auth/logout")
    _login(client, mode=MODE_RECRUITER)
    recruiter = client.get("/recruiter/dashboard").get_json()

    assert candidate["mode"] == MODE_CANDIDATE
    assert recruiter["mode"] == MODE_RECRUITER
    assert candidate["title"] != recruiter["title"]


def test_invalid_login_is_rejected(client):
    _register(client)

    response = _login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.get_json()["error"] == "invalid credentials"
    assert client.get("/auth/me").status_code == 401
    assert client.get("/candidate/dashboard").status_code == 401


def test_remember_me_is_separate_from_session_mode(client):
    _register(client)

    remembered = _login(client, mode=MODE_CANDIDATE, remember_me=True)
    assert remembered.status_code == 200
    remembered_cookie = remembered.headers.get("Set-Cookie", "")
    assert "Expires=" in remembered_cookie or "Max-Age=" in remembered_cookie
    with client.session_transaction() as session:
        assert session.permanent is True
        assert session["mode"] == MODE_CANDIDATE

    client.post("/auth/logout")
    session_only = _login(client, mode=MODE_RECRUITER, remember_me=False)
    assert session_only.status_code == 200
    session_only_cookie = session_only.headers.get("Set-Cookie", "")
    assert "Expires=" not in session_only_cookie
    assert "Max-Age=" not in session_only_cookie
    with client.session_transaction() as session:
        assert session.permanent is False
        assert session["mode"] == MODE_RECRUITER
        assert "last_login_mode" not in session
