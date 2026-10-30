"""
Claims one pending AI evaluation for the independent worker.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_PENDING, STATUS_PROCESSING
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation


class ClaimAiEvaluationCommand(Command):
    def execute(self, evaluation_id):
        now = datetime.now(timezone.utc)
        updated = (
            AiEvaluation.query.filter_by(id=evaluation_id, status=STATUS_PENDING)
            .update(
                {
                    "status": STATUS_PROCESSING,
                    "processing_started_at": now,
                    "updated_at": now,
                },
                synchronize_session="fetch",
            )
        )
        if updated != 1:
            db.session.rollback()
            return None
        evaluation = db.session.get(AiEvaluation, evaluation_id)
        append_event(
            event_type="EvaluationStarted",
            aggregate_type="AiEvaluation",
            aggregate_id=evaluation.id,
            payload={
                "application_id": evaluation.application_id,
                "snapshot_version": evaluation.snapshot_version,
            },
        )
        db.session.commit()
        return evaluation
