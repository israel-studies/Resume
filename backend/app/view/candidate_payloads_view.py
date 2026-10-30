"""
Builds the JSON payloads returned by the Candidate endpoints.
"""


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
