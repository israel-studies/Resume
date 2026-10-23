"""
Resubmits a withdrawn Application on the same row with a fresh current-CV snapshot.
"""

from datetime import datetime, timezone

from backend.app.applications.errors import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationNotEditableError,
    ApplicationNotFoundError,
)
from backend.app.applications.snapshot import apply_current_cv_snapshot
from backend.app.applications.status import STATUS_SUBMITTED, STATUS_WITHDRAWN
from backend.app.commands.base import Command
from backend.app.commands.request_ai_evaluation import RequestAiEvaluationCommand
from backend.app.cvs.object_storage import best_effort_delete
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.jobs.status import STATUS_OPEN
from backend.app.queries.get_candidate_job_application import GetCandidateJobApplicationQuery
from backend.app.queries.get_current_cv import GetCurrentCvQuery
from backend.app.queries.get_job import GetJobQuery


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
