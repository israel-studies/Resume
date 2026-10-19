"""
Cancels open AI evaluations for an Application without deleting completed history.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.evaluations.status import OPEN_STATUSES, STATUS_CANCELLED
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.models.ai_evaluation import AiEvaluation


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
