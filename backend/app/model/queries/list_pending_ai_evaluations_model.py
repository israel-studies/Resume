"""
Reads pending AI evaluations oldest first without writing state.
"""

from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_PENDING
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.queries.query_base_model import Query


class ListPendingAiEvaluationsQuery(Query):
    def execute(self):
        return (
            AiEvaluation.query.filter_by(status=STATUS_PENDING)
            .order_by(AiEvaluation.created_at.asc(), AiEvaluation.id.asc())
            .all()
        )
