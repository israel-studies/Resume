"""
Exposes Candidate dashboard, open-Job discovery, current CV, and Application endpoints.
"""

import logging

from flask import Blueprint, jsonify, request, session

logger = logging.getLogger(__name__)

from backend.app.applications.errors import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationJobNotFoundError,
    ApplicationNotEditableError,
    ApplicationNotFoundError,
    ApplicationNotWithdrawableError,
)
from backend.app.applications.status import STATUS_WITHDRAWN
from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_CANDIDATE
from backend.app.commands.delete_cv import CvNotFoundError, DeleteCvCommand
from backend.app.commands.resubmit_application import ResubmitApplicationCommand
from backend.app.commands.save_cv import SaveCvCommand
from backend.app.commands.submit_application import SubmitApplicationCommand
from backend.app.commands.update_github_analysis_consent import (
    UpdateGithubAnalysisConsentCommand,
)
from backend.app.commands.update_application_cv import UpdateApplicationCvCommand
from backend.app.commands.withdraw_application import WithdrawApplicationCommand
from backend.app.cvs.extraction import CvValidationError
from backend.app.github.consent import parse_github_analysis_consent
from backend.app.cvs.object_storage import (
    SIGNED_URL_EXPIRES_IN,
    ObjectStorageError,
    get_cv_storage,
)
from backend.app.queries.get_available_jobs import GetAvailableJobsQuery
from backend.app.queries.get_candidate_job_application import GetCandidateJobApplicationQuery
from backend.app.queries.get_current_cv import GetCurrentCvQuery
from backend.app.queries.get_current_user import GetCurrentUserQuery
from backend.app.queries.get_job_details import GetJobDetailsQuery
from backend.app.queries.get_owned_application import GetOwnedApplicationQuery
from backend.app.queries.list_candidate_applications import ListCandidateApplicationsQuery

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


def _cv_payload(cv):
    return {
        "id": cv.id,
        "source": cv.source,
        "original_filename": cv.original_filename,
        "content_type": cv.content_type,
        "extracted_text": cv.extracted_text,
        "github_analysis_consent": bool(cv.github_analysis_consent),
        "created_at": cv.created_at.isoformat() if cv.created_at else None,
        "updated_at": cv.updated_at.isoformat() if cv.updated_at else None,
    }


def _application_payload(application):
    return {
        "id": application.id,
        "job_id": application.job_id,
        "status": application.status,
        "submitted_cv_source": application.submitted_cv_source,
        "submitted_cv_original_filename": application.submitted_cv_original_filename,
        "submitted_cv_content_type": application.submitted_cv_content_type,
        "submitted_cv_text": application.submitted_cv_text,
        "github_analysis_consent": bool(application.github_analysis_consent),
        "github_profile_url": application.github_profile_url,
        "submitted_cv_updated_at": (
            application.submitted_cv_updated_at.isoformat()
            if application.submitted_cv_updated_at
            else None
        ),
        "created_at": application.created_at.isoformat() if application.created_at else None,
        "updated_at": application.updated_at.isoformat() if application.updated_at else None,
    }


def _application_list_payload(application, job):
    return {
        "id": application.id,
        "job_id": application.job_id,
        "status": application.status,
        "created_at": application.created_at.isoformat() if application.created_at else None,
        "updated_at": application.updated_at.isoformat() if application.updated_at else None,
        "submitted_cv_updated_at": (
            application.submitted_cv_updated_at.isoformat()
            if application.submitted_cv_updated_at
            else None
        ),
        "job_title": job.title,
        "job_location": job.location,
        "job_status": job.status,
    }


def _write_application_errors(exc):
    if isinstance(exc, ApplicationCvRequiredError):
        return jsonify(error=str(exc)), 400
    if isinstance(exc, ApplicationJobNotFoundError):
        return jsonify(error=str(exc)), 404
    if isinstance(exc, ApplicationNotFoundError):
        return jsonify(error=str(exc)), 404
    if isinstance(
        exc,
        (
            ApplicationJobClosedError,
            ApplicationAlreadyExistsError,
            ApplicationNotEditableError,
            ApplicationNotWithdrawableError,
        ),
    ):
        return jsonify(error=str(exc)), 409
    raise exc


def _candidate_id():
    return session.get("user_id")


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


@bp.get("/cv")
@mode_required(MODE_CANDIDATE)
def get_cv():
    cv = GetCurrentCvQuery().execute(session.get("user_id"))
    if cv is None:
        return jsonify(error="cv not found"), 404
    return jsonify(_cv_payload(cv))


@bp.get("/cv/file")
@mode_required(MODE_CANDIDATE)
def get_cv_file():
    cv = GetCurrentCvQuery().execute(session.get("user_id"))
    if cv is None or not cv.storage_path:
        return jsonify(error="cv file not found"), 404
    try:
        url = get_cv_storage().create_signed_url(cv.storage_path)
    except ObjectStorageError:
        return jsonify(error="cv storage failed"), 503
    return jsonify(url=url, expires_in=SIGNED_URL_EXPIRES_IN)


@bp.put("/cv")
@mode_required(MODE_CANDIDATE)
def save_cv():
    uploaded = request.files.get("file")
    file_bytes = None
    filename = None
    text = None
    consent = False
    if uploaded is not None and uploaded.filename:
        file_bytes = uploaded.read()
        filename = uploaded.filename
        consent = parse_github_analysis_consent(request.form.get("github_analysis_consent"))
    elif request.is_json:
        payload = request.get_json(silent=True) or {}
        text = payload.get("text")
        consent = parse_github_analysis_consent(payload.get("github_analysis_consent"))
    else:
        return jsonify(error="file or text is required"), 400

    try:
        cv, replacing = SaveCvCommand().execute(
            session.get("user_id"),
            file_bytes=file_bytes,
            filename=filename,
            text=text,
            github_analysis_consent=consent,
        )
    except CvValidationError as exc:
        return jsonify(error=str(exc)), 400
    except ObjectStorageError:
        return jsonify(error="cv storage failed"), 503
    return jsonify(_cv_payload(cv)), 200 if replacing else 201


@bp.put("/cv/github-consent")
@mode_required(MODE_CANDIDATE)
def update_github_consent():
    payload = request.get_json(silent=True) or {}
    try:
        cv = UpdateGithubAnalysisConsentCommand().execute(
            session.get("user_id"),
            payload.get("github_analysis_consent"),
        )
    except CvNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    return jsonify(_cv_payload(cv))


@bp.delete("/cv")
@mode_required(MODE_CANDIDATE)
def delete_cv():
    try:
        DeleteCvCommand().execute(session.get("user_id"))
    except CvNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    return jsonify(status="ok")


@bp.post("/jobs/<int:job_id>/applications")
@mode_required(MODE_CANDIDATE)
def submit_application(job_id):
    existing = GetCandidateJobApplicationQuery().execute(_candidate_id(), job_id)
    try:
        if existing is not None and existing.status == STATUS_WITHDRAWN:
            application = ResubmitApplicationCommand().execute(_candidate_id(), job_id)
            return jsonify(_application_payload(application)), 200
        application = SubmitApplicationCommand().execute(_candidate_id(), job_id)
    except (
        ApplicationCvRequiredError,
        ApplicationJobNotFoundError,
        ApplicationJobClosedError,
        ApplicationAlreadyExistsError,
        ApplicationNotEditableError,
        ApplicationNotFoundError,
    ) as exc:
        return _write_application_errors(exc)
    except ObjectStorageError:
        logger.exception(
            "Application snapshot storage failed during submit job_id=%s", job_id
        )
        return jsonify(error="cv storage failed"), 503
    return jsonify(_application_payload(application)), 201


@bp.get("/jobs/<int:job_id>/application")
@mode_required(MODE_CANDIDATE)
def get_job_application(job_id):
    application = GetCandidateJobApplicationQuery().execute(_candidate_id(), job_id)
    if application is None:
        return jsonify(error="application not found"), 404
    return jsonify(_application_payload(application))


@bp.post("/jobs/<int:job_id>/application/cv")
@mode_required(MODE_CANDIDATE)
def update_application_cv(job_id):
    try:
        application = UpdateApplicationCvCommand().execute(_candidate_id(), job_id)
    except ApplicationNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    except ApplicationNotEditableError as exc:
        return jsonify(error=str(exc)), 409
    except ApplicationCvRequiredError as exc:
        return jsonify(error=str(exc)), 400
    except ObjectStorageError:
        logger.exception(
            "Application snapshot storage failed during update job_id=%s", job_id
        )
        return jsonify(error="cv storage failed"), 503
    return jsonify(_application_payload(application))


@bp.get("/applications")
@mode_required(MODE_CANDIDATE)
def list_applications():
    rows = ListCandidateApplicationsQuery().execute(_candidate_id())
    return jsonify([_application_list_payload(application, job) for application, job in rows])


@bp.get("/applications/<int:application_id>")
@mode_required(MODE_CANDIDATE)
def get_application(application_id):
    application = GetOwnedApplicationQuery().execute(_candidate_id(), application_id)
    if application is None:
        return jsonify(error="application not found"), 404
    return jsonify(_application_payload(application))


@bp.post("/applications/<int:application_id>/withdraw")
@mode_required(MODE_CANDIDATE)
def withdraw_application(application_id):
    try:
        application = WithdrawApplicationCommand().execute(
            _candidate_id(), application_id
        )
    except (ApplicationNotFoundError, ApplicationNotWithdrawableError) as exc:
        return _write_application_errors(exc)
    return jsonify(_application_payload(application))
