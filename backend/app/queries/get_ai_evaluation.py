"""
Reads one AI evaluation by id without writing state.
"""

from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.queries.base import Query


class GetAiEvaluationQuery(Query):
    def execute(self, evaluation_id):
        return AiEvaluation.query.filter_by(id=evaluation_id).first()
