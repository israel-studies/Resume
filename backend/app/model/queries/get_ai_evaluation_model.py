"""
Reads one AI evaluation by id without writing state.
"""

from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.queries.query_base_model import Query


class GetAiEvaluationQuery(Query):
    def execute(self, evaluation_id):
        return AiEvaluation.query.filter_by(id=evaluation_id).first()
