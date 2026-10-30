"""
Marks one claimed AI evaluation as failed without changing Application status.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_FAILED, STATUS_PROCESSING
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation


class FailAiEvaluationCommand(Command):
    def execute(self, evaluation_id, error_message):
        evaluation = AiEvaluation.query.filter_by(
            id=evaluation_id, status=STATUS_PROCESSING
        ).first()
        if evaluation is None:
            return None
        evaluation.status = STATUS_FAILED
        evaluation.error_message = error_message
        evaluation.updated_at = datetime.now(timezone.utc)
        append_event(
            event_type="EvaluationFailed",
            aggregate_type="AiEvaluation",
            aggregate_id=evaluation.id,
            payload={
                "application_id": evaluation.application_id,
                "snapshot_version": evaluation.snapshot_version,
                "error": error_message,
            },
        )
        db.session.commit()
        return evaluation
