"""
Exposes Candidate dashboard, open-Job discovery, current CV, and Application endpoints.
"""

import logging

from flask import Blueprint, jsonify, request, session

logger = logging.getLogger(__name__)

from backend.app.model.applications.application_errors_model import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationJobNotFoundError,
    ApplicationNotEditableError,
    ApplicationNotFoundError,
    ApplicationNotWithdrawableError,
)
from backend.app.model.applications.application_status_model import STATUS_WITHDRAWN
from backend.app.controller.auth_decorators_controller import mode_required
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE
from backend.app.model.commands.delete_cv_model import CvNotFoundError, DeleteCvCommand
from backend.app.model.commands.resubmit_application_model import ResubmitApplicationCommand
from backend.app.model.commands.save_cv_model import SaveCvCommand
from backend.app.model.commands.submit_application_model import SubmitApplicationCommand
from backend.app.model.commands.update_github_analysis_consent_model import (
    UpdateGithubAnalysisConsentCommand,
)
from backend.app.model.commands.update_application_cv_model import UpdateApplicationCvCommand
from backend.app.model.commands.withdraw_application_model import WithdrawApplicationCommand
from backend.app.model.cvs.cv_text_extraction_model import CvValidationError
from backend.app.model.github.github_analysis_consent_model import parse_github_analysis_consent
from backend.app.model.cvs.cv_object_storage_model import (
    SIGNED_URL_EXPIRES_IN,
    ObjectStorageError,
    get_cv_storage,
)
from backend.app.model.queries.get_available_jobs_model import GetAvailableJobsQuery
from backend.app.model.queries.get_candidate_job_application_model import GetCandidateJobApplicationQuery
from backend.app.model.queries.get_current_cv_model import GetCurrentCvQuery
from backend.app.model.queries.get_current_user_model import GetCurrentUserQuery
from backend.app.model.queries.get_job_details_model import GetJobDetailsQuery
from backend.app.model.queries.get_owned_application_model import GetOwnedApplicationQuery
from backend.app.model.queries.list_candidate_applications_model import ListCandidateApplicationsQuery

from backend.app.view.candidate_payloads_view import (
    _application_list_payload,
    _application_payload,
    _cv_payload,
    _job_payload,
)

bp = Blueprint("candidate", __name__, url_prefix="/candidate")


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
