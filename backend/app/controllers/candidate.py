"""
Exposes Candidate-mode dashboard data for an authenticated Candidate session.
"""

from flask import Blueprint, jsonify, session

from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_CANDIDATE
from backend.app.queries.get_current_user import GetCurrentUserQuery

bp = Blueprint("candidate", __name__, url_prefix="/candidate")


@bp.get("/dashboard")
@mode_required(MODE_CANDIDATE)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    return jsonify(
        title="Candidate Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_CANDIDATE,
    )
