"""
Exposes Candidate dashboard data and open-Job discovery endpoints.
"""

from flask import Blueprint, jsonify, request, session

from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_CANDIDATE
from backend.app.queries.get_available_jobs import GetAvailableJobsQuery
from backend.app.queries.get_current_user import GetCurrentUserQuery
from backend.app.queries.get_job_details import GetJobDetailsQuery

bp = Blueprint("candidate", __name__, url_prefix="/candidate")


def _job_payload(job):
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "location": job.location,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


@bp.get("/dashboard")
@mode_required(MODE_CANDIDATE)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    return jsonify(
        title="Candidate Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_CANDIDATE,
    )


@bp.get("/jobs")
@mode_required(MODE_CANDIDATE)
def list_jobs():
    jobs = GetAvailableJobsQuery().execute(request.args.get("q"))
    return jsonify([_job_payload(job) for job in jobs])


@bp.get("/jobs/<int:job_id>")
@mode_required(MODE_CANDIDATE)
def get_job(job_id):
    job = GetJobDetailsQuery().execute(job_id)
    if job is None:
        return jsonify(error="job not found"), 404
    return jsonify(_job_payload(job))
