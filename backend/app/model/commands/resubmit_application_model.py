"""
Resubmits a withdrawn Application on the same row with a fresh current-CV snapshot.
"""

from datetime import datetime, timezone

from backend.app.model.applications.application_errors_model import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationNotEditableError,
    ApplicationNotFoundError,
)
from backend.app.model.applications.application_cv_snapshot_model import apply_current_cv_snapshot
from backend.app.model.applications.application_status_model import STATUS_SUBMITTED, STATUS_WITHDRAWN
from backend.app.model.commands.command_base_model import Command
from backend.app.model.commands.request_ai_evaluation_model import RequestAiEvaluationCommand
from backend.app.model.cvs.cv_object_storage_model import best_effort_delete
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.jobs.job_status_model import STATUS_OPEN
from backend.app.model.queries.get_candidate_job_application_model import GetCandidateJobApplicationQuery
from backend.app.model.queries.get_current_cv_model import GetCurrentCvQuery
from backend.app.model.queries.get_job_model import GetJobQuery


class ResubmitApplicationCommand(Command):
    def execute(self, candidate_user_id, job_id):
        application = GetCandidateJobApplicationQuery().execute(candidate_user_id, job_id)
        if application is None:
            raise ApplicationNotFoundError()
        if application.status == STATUS_SUBMITTED:
            raise ApplicationAlreadyExistsError()
        if application.status != STATUS_WITHDRAWN:
            raise ApplicationNotEditableError()

        job = GetJobQuery().execute(application.job_id)
        if job is None or job.status != STATUS_OPEN:
            raise ApplicationJobClosedError()

        cv = GetCurrentCvQuery().execute(candidate_user_id)
        if cv is None:
            raise ApplicationCvRequiredError()

        previous_path = None
        new_path = None
        try:
            previous_path = apply_current_cv_snapshot(application, cv)
            new_path = application.submitted_cv_storage_path
            application.status = STATUS_SUBMITTED
            application.snapshot_version = (application.snapshot_version or 1) + 1
            application.updated_at = datetime.now(timezone.utc)
            append_event(
                event_type="ApplicationResubmitted",
                aggregate_type="Application",
                aggregate_id=application.id,
                payload={
                    "candidate_user_id": candidate_user_id,
                    "job_id": job_id,
                    "source": cv.source,
                    "github_analysis_consent": bool(application.github_analysis_consent),
                    "github_profile_url": application.github_profile_url,
                },
            )
            db.session.commit()
        except Exception:
            db.session.rollback()
            if new_path and new_path != previous_path:
                best_effort_delete(new_path)
            raise

        if previous_path and previous_path != new_path:
            best_effort_delete(previous_path)
        RequestAiEvaluationCommand().execute(application.id)
        return application
