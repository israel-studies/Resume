"""
Requests an advisory AI evaluation for the Application's current snapshot version.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.ai_evaluation_status_model import (
    STATUS_COMPLETED,
    STATUS_PENDING,
    STATUS_PROCESSING,
)
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application


class RequestAiEvaluationCommand(Command):
    def execute(self, application_id):
        application = db.session.get(Application, application_id)
        if application is None:
            return None
        content_hash = snapshot_content_hash(application.submitted_cv_text)
        existing = AiEvaluation.query.filter_by(
            application_id=application.id,
            snapshot_version=application.snapshot_version,
        ).first()
        if existing is not None:
            if existing.status in (STATUS_PENDING, STATUS_PROCESSING, STATUS_COMPLETED):
                return existing
            existing.status = STATUS_PENDING
            existing.snapshot_content_hash = content_hash
            existing.snapshot_text = application.submitted_cv_text
            existing.github_analysis_consent = bool(application.github_analysis_consent)
            existing.github_profile_url = application.github_profile_url
            existing.error_message = None
            existing.processing_started_at = None
            existing.updated_at = datetime.now(timezone.utc)
            append_event(
                event_type="EvaluationRequested",
                aggregate_type="AiEvaluation",
                aggregate_id=existing.id,
                payload={
                    "application_id": application.id,
                    "snapshot_version": existing.snapshot_version,
                },
            )
            db.session.commit()
            return existing

        now = datetime.now(timezone.utc)
        evaluation = AiEvaluation(
            application_id=application.id,
            snapshot_version=application.snapshot_version,
            snapshot_content_hash=content_hash,
            snapshot_text=application.submitted_cv_text,
            github_analysis_consent=bool(application.github_analysis_consent),
            github_profile_url=application.github_profile_url,
            status=STATUS_PENDING,
            created_at=now,
            updated_at=now,
        )
        db.session.add(evaluation)
        db.session.flush()
        append_event(
            event_type="EvaluationRequested",
            aggregate_type="AiEvaluation",
            aggregate_id=evaluation.id,
            payload={
                "application_id": application.id,
                "snapshot_version": evaluation.snapshot_version,
            },
        )
        db.session.commit()
        return evaluation
