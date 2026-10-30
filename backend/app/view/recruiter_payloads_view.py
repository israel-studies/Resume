"""
Builds the JSON payloads returned by the Recruiter endpoints.
"""

from backend.app.model.applications.application_status_model import STATUS_WITHDRAWN
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery
from backend.app.view.recruiter_evaluation_view import recruiter_evaluation_payload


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
