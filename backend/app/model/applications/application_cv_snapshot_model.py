"""
Copies the current CV onto an Application as an independent snapshot.

GitHub consent and at most one approved profile URL are frozen with that snapshot.
"""

from datetime import datetime, timezone

from backend.app.model.cvs.cv_object_storage_model import get_cv_storage, new_application_storage_path
from backend.app.model.cvs.cv_text_extraction_model import SOURCE_FILE
from backend.app.model.github.github_profile_url_extraction_model import extract_approved_github_profile


def apply_current_cv_snapshot(application, cv):
    previous_path = application.submitted_cv_storage_path
    application.submitted_cv_source = cv.source
    application.submitted_cv_original_filename = cv.original_filename
    application.submitted_cv_content_type = cv.content_type
    application.submitted_cv_text = cv.extracted_text
    application.submitted_cv_updated_at = datetime.now(timezone.utc)
    consent = bool(getattr(cv, "github_analysis_consent", False))
    application.github_analysis_consent = consent
    if consent:
        application.github_profile_url = extract_approved_github_profile(cv.extracted_text)
    else:
        application.github_profile_url = None

    new_path = None
    if cv.source == SOURCE_FILE and cv.storage_path:
        new_path = new_application_storage_path(application.id, cv.original_filename)
        get_cv_storage().copy(cv.storage_path, new_path)
    application.submitted_cv_storage_path = new_path
    return previous_path
