"""
Returns stale processing evaluations to pending so a crashed worker can retry.
"""

from datetime import datetime, timedelta, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_PENDING, STATUS_PROCESSING
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from flask import current_app


class ReclaimStaleAiEvaluationsCommand(Command):
    def execute(self):
        seconds = int(current_app.config.get("AI_WORKER_STALE_PROCESSING_SECONDS") or 600)
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=seconds)
        now = datetime.now(timezone.utc)
        rows = AiEvaluation.query.filter(
            AiEvaluation.status == STATUS_PROCESSING,
            AiEvaluation.processing_started_at.isnot(None),
            AiEvaluation.processing_started_at < cutoff,
        ).all()
        for evaluation in rows:
            evaluation.status = STATUS_PENDING
            evaluation.processing_started_at = None
            evaluation.updated_at = now
        if rows:
            db.session.commit()
        return rows
