"""
Reads the AI evaluation that matches the Application's current snapshot version.
"""

from backend.app.extensions import db
from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.models.application import Application
from backend.app.queries.base import Query


class GetCurrentAiEvaluationQuery(Query):
    def execute(self, application_id):
        return (
            db.session.query(AiEvaluation)
            .join(Application, Application.id == AiEvaluation.application_id)
            .filter(
                AiEvaluation.application_id == application_id,
                AiEvaluation.snapshot_version == Application.snapshot_version,
            )
            .first()
        )
