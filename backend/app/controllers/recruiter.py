"""
Exposes Recruiter dashboard data and owned Job management endpoints.
"""

from flask import Blueprint, jsonify, request, session

from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_RECRUITER
from backend.app.commands.close_job import CloseJobCommand, InvalidJobStatusError
from backend.app.commands.close_job import JobNotFoundError as CloseJobNotFoundError
from backend.app.commands.create_job import CreateJobCommand
from backend.app.commands.reopen_job import ReopenJobCommand
from backend.app.commands.reopen_job import InvalidJobStatusError as ReopenInvalidStatusError
from backend.app.commands.reopen_job import JobNotFoundError as ReopenJobNotFoundError
from backend.app.commands.update_job import UpdateJobCommand
from backend.app.commands.update_job import JobNotFoundError as UpdateJobNotFoundError
from backend.app.queries.get_current_user import GetCurrentUserQuery
from backend.app.queries.get_owned_job import GetOwnedJobQuery
from backend.app.queries.list_owned_jobs import ListOwnedJobsQuery

bp = Blueprint("recruiter", __name__, url_prefix="/recruiter")


def _job_payload(job):
    return {
        "id": job.id,
        "owner_user_id": job.owner_user_id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "location": job.location,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


def _owner_id():
    return session.get("user_id")


@bp.get("/dashboard")
@mode_required(MODE_RECRUITER)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    return jsonify(
        title="Recruiter Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_RECRUITER,
    )


@bp.get("/jobs")
@mode_required(MODE_RECRUITER)
def list_jobs():
    jobs = ListOwnedJobsQuery().execute(_owner_id())
    return jsonify([_job_payload(job) for job in jobs])


@bp.post("/jobs")
@mode_required(MODE_RECRUITER)
def create_job():
    data = request.get_json(silent=True) or {}
    try:
        job = CreateJobCommand().execute(_owner_id(), data)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(_job_payload(job)), 201


@bp.get("/jobs/<int:job_id>")
@mode_required(MODE_RECRUITER)
def get_job(job_id):
    job = GetOwnedJobQuery().execute(_owner_id(), job_id)
    if job is None:
        return jsonify(error="job not found"), 404
    return jsonify(_job_payload(job))


@bp.patch("/jobs/<int:job_id>")
@mode_required(MODE_RECRUITER)
def update_job(job_id):
    data = request.get_json(silent=True) or {}
    try:
        job = UpdateJobCommand().execute(_owner_id(), job_id, data)
    except UpdateJobNotFoundError:
        return jsonify(error="job not found"), 404
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(_job_payload(job))


@bp.post("/jobs/<int:job_id>/close")
@mode_required(MODE_RECRUITER)
def close_job(job_id):
    try:
        job = CloseJobCommand().execute(_owner_id(), job_id)
    except CloseJobNotFoundError:
        return jsonify(error="job not found"), 404
    except InvalidJobStatusError as exc:
        return jsonify(error=str(exc)), 409
    return jsonify(_job_payload(job))


@bp.post("/jobs/<int:job_id>/reopen")
@mode_required(MODE_RECRUITER)
def reopen_job(job_id):
    try:
        job = ReopenJobCommand().execute(_owner_id(), job_id)
    except ReopenJobNotFoundError:
        return jsonify(error="job not found"), 404
    except ReopenInvalidStatusError as exc:
        return jsonify(error=str(exc)), 409
    return jsonify(_job_payload(job))
