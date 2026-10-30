"""
Stores an advisory evaluation result for one claimed snapshot version.

Winning chat model provenance is copied from evidence JSON into the
AIEvaluationCompleted event payload. No dedicated column is added.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.gemini_chat_fallback_model import extract_chat_model
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_COMPLETED, STATUS_PROCESSING
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation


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
        payload = {
            "application_id": evaluation.application_id,
            "snapshot_version": evaluation.snapshot_version,
        }
        chat_model = extract_chat_model(evaluation.evidence)
        if chat_model:
            payload["chat_model"] = chat_model
        append_event(
            event_type="AIEvaluationCompleted",
            aggregate_type="AiEvaluation",
            aggregate_id=evaluation.id,
            payload=payload,
        )
        db.session.commit()
        return evaluation
