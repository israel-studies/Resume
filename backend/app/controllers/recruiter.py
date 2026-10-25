"""
Exposes the Recruiter dashboard, Job management, and owned-Job applicant review
endpoints, including the advisory AI evaluation and the final accept/reject decision.
"""

from flask import Blueprint, jsonify, request, session

from backend.app.applications.errors import (
    ApplicationNotDecidableError,
    ApplicationNotFoundError,
    InvalidApplicationDecisionError,
)
from backend.app.applications.status import STATUS_WITHDRAWN
from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_RECRUITER
from backend.app.commands.close_job import CloseJobCommand, InvalidJobStatusError
from backend.app.commands.close_job import JobNotFoundError as CloseJobNotFoundError
from backend.app.commands.create_job import CreateJobCommand
from backend.app.commands.reopen_job import ReopenJobCommand
from backend.app.commands.reopen_job import InvalidJobStatusError as ReopenInvalidStatusError
from backend.app.commands.reopen_job import JobNotFoundError as ReopenJobNotFoundError
from backend.app.commands.request_ai_evaluation import RequestAiEvaluationCommand
from backend.app.commands.update_application_status import UpdateApplicationStatusCommand
from backend.app.commands.update_job import UpdateJobCommand
from backend.app.commands.update_job import JobNotFoundError as UpdateJobNotFoundError
from backend.app.cvs.object_storage import (
    ObjectStorageError,
    SIGNED_URL_EXPIRES_IN,
    get_cv_storage,
)
from backend.app.evaluations.recruiter_view import recruiter_evaluation_payload
from backend.app.evaluations.status import STATUS_FAILED as EVALUATION_STATUS_FAILED
from backend.app.jobs.status import STATUS_OPEN as JOB_STATUS_OPEN
from backend.app.queries.get_current_ai_evaluation import GetCurrentAiEvaluationQuery
from backend.app.queries.get_current_user import GetCurrentUserQuery
from backend.app.queries.get_owned_job import GetOwnedJobQuery
from backend.app.queries.get_owned_job_application import GetOwnedJobApplicationQuery
from backend.app.queries.get_recruitment_dashboard import GetRecruitmentDashboardQuery
from backend.app.queries.list_owned_job_applications import ListOwnedJobApplicationsQuery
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


def _iso(value):
    return value.isoformat() if value else None


def _has_file(application):
    return bool(application.submitted_cv_storage_path)


def _applicant_list_payload(application, candidate):
    payload = {
        "id": application.id,
        "job_id": application.job_id,
        "status": application.status,
        "created_at": _iso(application.created_at),
        "updated_at": _iso(application.updated_at),
        "submitted_cv_updated_at": _iso(application.submitted_cv_updated_at),
        "candidate_email": candidate.email,
    }
    if application.status != STATUS_WITHDRAWN:
        payload["submitted_cv_source"] = application.submitted_cv_source
        payload["submitted_cv_original_filename"] = application.submitted_cv_original_filename
        payload["has_file"] = _has_file(application)
    return payload


def _applicant_detail_payload(application, job, candidate):
    payload = _applicant_list_payload(application, candidate)
    payload["job_title"] = job.title
    payload["job_location"] = job.location
    payload["job_status"] = job.status
    payload["ai_evaluation"] = None
    if application.status != STATUS_WITHDRAWN:
        payload["submitted_cv_text"] = application.submitted_cv_text
        payload["ai_evaluation"] = recruiter_evaluation_payload(
            GetCurrentAiEvaluationQuery().execute(application.id)
        )
    return payload


@bp.get("/dashboard")
@mode_required(MODE_RECRUITER)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    rows = GetRecruitmentDashboardQuery().execute(_owner_id())
    jobs = [dict(_job_payload(job), applicant_count=count) for job, count in rows]
    open_jobs = [job for job in jobs if job["status"] == JOB_STATUS_OPEN]
    return jsonify(
        title="Recruiter Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_RECRUITER,
        summary={
            "open_jobs": len(open_jobs),
            "open_job_applicants": sum(job["applicant_count"] for job in open_jobs),
        },
        jobs=jobs,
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


@bp.get("/jobs/<int:job_id>/applications")
@mode_required(MODE_RECRUITER)
def list_job_applications(job_id):
    job = GetOwnedJobQuery().execute(_owner_id(), job_id)
    if job is None:
        return jsonify(error="job not found"), 404
    rows = ListOwnedJobApplicationsQuery().execute(job_id)
    return jsonify(
        [_applicant_list_payload(application, candidate) for application, candidate in rows]
    )


@bp.get("/applications/<int:application_id>")
@mode_required(MODE_RECRUITER)
def get_application(application_id):
    row = GetOwnedJobApplicationQuery().execute(_owner_id(), application_id)
    if row is None:
        return jsonify(error="application not found"), 404
    application, job, candidate = row
    return jsonify(_applicant_detail_payload(application, job, candidate))


@bp.post("/applications/<int:application_id>/status")
@mode_required(MODE_RECRUITER)
def update_application_status(application_id):
    data = request.get_json(silent=True)
    status = data.get("status") if isinstance(data, dict) else None
    try:
        UpdateApplicationStatusCommand().execute(_owner_id(), application_id, status)
    except ApplicationNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except InvalidApplicationDecisionError as exc:
        return jsonify(error=str(exc)), 400
    except ApplicationNotDecidableError as exc:
        return jsonify(error=str(exc)), 409
    application, job, candidate = GetOwnedJobApplicationQuery().execute(_owner_id(), application_id)
    return jsonify(_applicant_detail_payload(application, job, candidate))


@bp.post("/applications/<int:application_id>/evaluation/retry")
@mode_required(MODE_RECRUITER)
def retry_ai_evaluation(application_id):
    """Re-queue a failed AI evaluation for the current snapshot. The worker picks it up."""
    row = GetOwnedJobApplicationQuery().execute(_owner_id(), application_id)
    if row is None:
        return jsonify(error="application not found"), 404
    application, job, candidate = row
    if application.status == STATUS_WITHDRAWN:
        return jsonify(error="application is withdrawn"), 409
    evaluation = GetCurrentAiEvaluationQuery().execute(application.id)
    if evaluation is None or evaluation.status != EVALUATION_STATUS_FAILED:
        return jsonify(error="evaluation has not failed"), 409
    RequestAiEvaluationCommand().execute(application.id)
    return jsonify(_applicant_detail_payload(application, job, candidate))


@bp.get("/applications/<int:application_id>/cv-file")
@mode_required(MODE_RECRUITER)
def get_application_cv_file(application_id):
    row = GetOwnedJobApplicationQuery().execute(_owner_id(), application_id)
    if row is None:
        return jsonify(error="application not found"), 404
    application, _job, _candidate = row
    if application.status == STATUS_WITHDRAWN:
        return jsonify(error="application is withdrawn"), 409
    if not _has_file(application):
        return jsonify(error="cv file not found"), 404
    try:
        url = get_cv_storage().create_signed_url(application.submitted_cv_storage_path)
    except ObjectStorageError:
        return jsonify(error="cv storage failed"), 503
    return jsonify(url=url, expires_in=SIGNED_URL_EXPIRES_IN)
