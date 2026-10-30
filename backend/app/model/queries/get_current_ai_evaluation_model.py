"""
Reads the AI evaluation that matches the Application's current snapshot version.
"""

from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.queries.query_base_model import Query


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
