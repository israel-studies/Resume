"""
Polls pending AI evaluations in a process separate from the Flask HTTP server.
"""

import argparse
import logging
import time

from backend.app import create_app
from backend.app.commands.claim_ai_evaluation import ClaimAiEvaluationCommand
from backend.app.commands.complete_ai_evaluation import CompleteAiEvaluationCommand
from backend.app.commands.fail_ai_evaluation import FailAiEvaluationCommand
from backend.app.commands.reclaim_stale_ai_evaluations import ReclaimStaleAiEvaluationsCommand
from backend.app.queries.list_pending_ai_evaluations import ListPendingAiEvaluationsQuery
from agent.evaluation_agent import get_evaluation_agent

logger = logging.getLogger(__name__)


def process_one():
    ReclaimStaleAiEvaluationsCommand().execute()
    pending = ListPendingAiEvaluationsQuery().execute()
    if not pending:
        return None
    claimed = ClaimAiEvaluationCommand().execute(pending[0].id)
    if claimed is None:
        return None
    try:
        result = get_evaluation_agent().evaluate(claimed)
        return CompleteAiEvaluationCommand().execute(
            claimed.id,
            score=result.get("score"),
            summary=result.get("summary"),
            strengths=result.get("strengths"),
            gaps=result.get("gaps"),
            evidence=result.get("evidence"),
        )
    except Exception as exc:
        logger.exception("AI evaluation failed evaluation_id=%s", claimed.id)
        return FailAiEvaluationCommand().execute(claimed.id, str(exc))


def run(once=False):
    app = create_app()
    poll_seconds = float(app.config.get("AI_WORKER_POLL_SECONDS") or 2)
    with app.app_context():
        if once:
            return process_one()
        while True:
            process_one()
            time.sleep(poll_seconds)


def main():
    parser = argparse.ArgumentParser(description="Independent AI evaluation worker")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process at most one pending evaluation and exit",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run(once=args.once)


if __name__ == "__main__":
    main()
