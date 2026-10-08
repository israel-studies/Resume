"""
Exposes Recruiter-mode dashboard data for an authenticated Recruiter session.
"""

from flask import Blueprint, jsonify, session

from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_RECRUITER
from backend.app.queries.get_current_user import GetCurrentUserQuery

bp = Blueprint("recruiter", __name__, url_prefix="/recruiter")


@bp.get("/dashboard")
@mode_required(MODE_RECRUITER)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    return jsonify(
        title="Recruiter Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_RECRUITER,
    )
