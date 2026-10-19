"""
Stores an advisory evaluation result for one claimed snapshot version.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.evaluations.status import STATUS_COMPLETED, STATUS_PROCESSING
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.models.ai_evaluation import AiEvaluation


class CompleteAiEvaluationCommand(Command):
    def execute(self, evaluation_id, score=None, summary=None, strengths=None, gaps=None, evidence=None):
        evaluation = AiEvaluation.query.filter_by(
            id=evaluation_id, status=STATUS_PROCESSING
        ).first()
        if evaluation is None:
            return None
        evaluation.status = STATUS_COMPLETED
        evaluation.score = score
        evaluation.summary = summary
        evaluation.strengths = strengths or []
        evaluation.gaps = gaps or []
        evaluation.evidence = evidence or []
        evaluation.error_message = None
        evaluation.updated_at = datetime.now(timezone.utc)
        append_event(
            event_type="AIEvaluationCompleted",
            aggregate_type="AiEvaluation",
            aggregate_id=evaluation.id,
            payload={
                "application_id": evaluation.application_id,
                "snapshot_version": evaluation.snapshot_version,
            },
        )
        db.session.commit()
        return evaluation
