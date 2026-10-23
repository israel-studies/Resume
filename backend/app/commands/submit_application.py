"""
Submits one Application for an open Job using the Candidate's current CV snapshot.
"""

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from backend.app.applications.errors import (
    ApplicationAlreadyExistsError,
    ApplicationCvRequiredError,
    ApplicationJobClosedError,
    ApplicationJobNotFoundError,
)
from backend.app.applications.snapshot import apply_current_cv_snapshot
from backend.app.applications.status import STATUS_SUBMITTED
from backend.app.commands.base import Command
from backend.app.commands.request_ai_evaluation import RequestAiEvaluationCommand
from backend.app.cvs.object_storage import best_effort_delete
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.jobs.status import STATUS_OPEN
from backend.app.models.application import Application
from backend.app.queries.get_candidate_job_application import GetCandidateJobApplicationQuery
from backend.app.queries.get_current_cv import GetCurrentCvQuery
from backend.app.queries.get_job import GetJobQuery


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
