"""
Submits one Application for an open Job using the Candidate's current CV snapshot.
"""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from backend.app.model.applications.application_errors_model import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationJobNotFoundError,
)
from backend.app.model.applications.application_cv_snapshot_model import apply_current_cv_snapshot
from backend.app.model.applications.application_status_model import STATUS_SUBMITTED
from backend.app.model.commands.command_base_model import Command
from backend.app.model.commands.request_ai_evaluation_model import RequestAiEvaluationCommand
from backend.app.model.cvs.cv_object_storage_model import best_effort_delete
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.jobs.job_status_model import STATUS_OPEN
from backend.app.model.entities.application_model import Application
from backend.app.model.queries.get_candidate_job_application_model import GetCandidateJobApplicationQuery
from backend.app.model.queries.get_current_cv_model import GetCurrentCvQuery
from backend.app.model.queries.get_job_model import GetJobQuery


class SubmitApplicationCommand(Command):
    def execute(self, candidate_user_id, job_id):
        cv = GetCurrentCvQuery().execute(candidate_user_id)
        if cv is None:
            raise ApplicationCvRequiredError()

        job = GetJobQuery().execute(job_id)
        if job is None:
            raise ApplicationJobNotFoundError()
        if job.status != STATUS_OPEN:
            raise ApplicationJobClosedError()

        existing = GetCandidateJobApplicationQuery().execute(candidate_user_id, job_id)
        if existing is not None:
            raise ApplicationAlreadyExistsError()

        now = datetime.now(timezone.utc)
        application = Application(
            candidate_user_id=candidate_user_id,
            job_id=job_id,
            status=STATUS_SUBMITTED,
            snapshot_version=1,
            submitted_cv_source=cv.source,
            submitted_cv_text=cv.extracted_text,
            submitted_cv_updated_at=now,
            created_at=now,
            updated_at=now,
        )
        db.session.add(application)
        db.session.flush()

        new_path = None
        try:
            apply_current_cv_snapshot(application, cv)
            new_path = application.submitted_cv_storage_path
            append_event(
                event_type="ApplicationSubmitted",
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
        except IntegrityError:
            db.session.rollback()
            best_effort_delete(new_path)
            raise ApplicationAlreadyExistsError()
        except Exception:
            db.session.rollback()
            best_effort_delete(new_path)
            raise
        RequestAiEvaluationCommand().execute(application.id)
        return application
