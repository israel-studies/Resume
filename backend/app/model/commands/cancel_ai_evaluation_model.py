"""
Cancels open AI evaluations for an Application without deleting completed history.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.ai_evaluation_status_model import OPEN_STATUSES, STATUS_CANCELLED
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation


class CancelAiEvaluationCommand(Command):
    def execute(self, application_id):
        now = datetime.now(timezone.utc)
        rows = AiEvaluation.query.filter(
            AiEvaluation.application_id == application_id,
            AiEvaluation.status.in_(OPEN_STATUSES),
        ).all()
        for evaluation in rows:
            evaluation.status = STATUS_CANCELLED
            evaluation.updated_at = now
            append_event(
                event_type="EvaluationCancelled",
                aggregate_type="AiEvaluation",
                aggregate_id=evaluation.id,
                payload={
                    "application_id": application_id,
                    "snapshot_version": evaluation.snapshot_version,
                },
            )
        if rows:
            db.session.commit()
        return rows
