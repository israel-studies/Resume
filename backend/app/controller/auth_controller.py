"""
Handles shared registration, login, mode switching, logout, and current-session reads.
"""

from flask import Blueprint, jsonify, request, session

from backend.app.model.auth.account_validation_model import normalize_email, validate_registration
from backend.app.controller.auth_decorators_controller import login_required
from backend.app.model.auth.session_modes_model import VALID_MODES
from backend.app.model.commands.create_user_model import CreateUserCommand
from backend.app.model.commands.login_user_model import (
    InvalidCredentialsError,
    InvalidModeError,
    LoginUserCommand,
)
from backend.app.model.queries.get_current_user_model import GetCurrentUserQuery

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        email = validate_registration(data.get("email"), data.get("password"))
        user = CreateUserCommand().execute(email, data.get("password"))
    except ValueError as exc:
        message = str(exc)
        status = 409 if message == "email already exists" else 400
        return jsonify(error=message), status
    return jsonify(id=user.id, email=user.email), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    try:
        user = LoginUserCommand().execute(
            email=normalize_email(data.get("email")),
            password=data.get("password"),
            mode=data.get("mode"),
        )
    except InvalidModeError as exc:
        return jsonify(error=str(exc)), 400
    except InvalidCredentialsError as exc:
        return jsonify(error=str(exc)), 401

    session.clear()
    session["user_id"] = user.id
    session["mode"] = data.get("mode")
    session.permanent = bool(data.get("remember_me"))
    session.modified = True
    return jsonify(id=user.id, email=user.email, mode=session["mode"])


@bp.post("/mode")
@login_required
def switch_mode():
    """Switch the authenticated session between Candidate and Recruiter for the same User."""
    mode = (request.get_json(silent=True) or {}).get("mode")
    if mode not in VALID_MODES:
        return jsonify(error="invalid mode"), 400
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    if user is None:
        session.clear()
        return jsonify(error="unauthenticated"), 401
    session["mode"] = mode
    session.modified = True
    return jsonify(id=user.id, email=user.email, mode=mode)


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(status="ok")


@bp.get("/me")
@login_required
def me():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    if user is None:
        session.clear()
        return jsonify(error="unauthenticated"), 401
    return jsonify(id=user.id, email=user.email, mode=session.get("mode"))
