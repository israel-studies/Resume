"""
Reads pending AI evaluations oldest first without writing state.
"""

from backend.app.evaluations.status import STATUS_PENDING
from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.queries.base import Query


class ListPendingAiEvaluationsQuery(Query):
    def execute(self):
        return (
            AiEvaluation.query.filter_by(status=STATUS_PENDING)
            .order_by(AiEvaluation.created_at.asc(), AiEvaluation.id.asc())
            .all()
        )
