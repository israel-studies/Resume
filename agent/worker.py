"""
Polls pending AI evaluations in a process separate from the Flask HTTP server.

Normal runs reclaim stale work and claim the oldest pending evaluation.
Targeted --evaluation-id runs skip those global steps and fail closed.
"""

import argparse
import logging
import time

from backend.app import create_app
from backend.app.model.commands.claim_ai_evaluation_model import ClaimAiEvaluationCommand
from backend.app.model.commands.complete_ai_evaluation_model import CompleteAiEvaluationCommand
from backend.app.model.commands.fail_ai_evaluation_model import FailAiEvaluationCommand
from backend.app.model.commands.reclaim_stale_ai_evaluations_model import ReclaimStaleAiEvaluationsCommand
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_PENDING
from backend.app.model.entities.application_model import Application
from backend.app.model.queries.get_ai_evaluation_model import GetAiEvaluationQuery
from backend.app.model.queries.list_pending_ai_evaluations_model import ListPendingAiEvaluationsQuery
from agent.evaluation_agent import get_evaluation_agent

logger = logging.getLogger(__name__)


def process_one(evaluation_id=None):
    target_id = _select_evaluation_id(evaluation_id)
    if target_id is None:
        return None
    claimed = ClaimAiEvaluationCommand().execute(target_id)
    if claimed is None:
        if evaluation_id is not None:
            logger.warning(
                "Targeted evaluation_id=%s could not be claimed; not falling back",
                evaluation_id,
            )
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


def run(once=False, evaluation_id=None):
    if evaluation_id is not None and not once:
        raise ValueError("--evaluation-id requires --once")
    app = create_app()
    poll_seconds = float(app.config.get("AI_WORKER_POLL_SECONDS") or 2)
    with app.app_context():
        if once:
            return process_one(evaluation_id=evaluation_id)
        while True:
            process_one()
            time.sleep(poll_seconds)


def build_arg_parser():
    parser = argparse.ArgumentParser(description="Independent AI evaluation worker")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process at most one pending evaluation and exit",
    )
    parser.add_argument(
        "--evaluation-id",
        type=int,
        default=None,
        help="Process only this evaluation id. Requires --once. Never falls back.",
    )
    return parser


def parse_worker_args(argv=None):
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if args.evaluation_id is not None and not args.once:
        parser.error("--evaluation-id requires --once")
    return args


def main():
    args = parse_worker_args()
    logging.basicConfig(level=logging.INFO)
    run(once=args.once, evaluation_id=args.evaluation_id)


def _select_evaluation_id(evaluation_id):
    if evaluation_id is None:
        ReclaimStaleAiEvaluationsCommand().execute()
        pending = ListPendingAiEvaluationsQuery().execute()
        if not pending:
            return None
        return pending[0].id
    return _validate_targeted_evaluation(evaluation_id)


def _validate_targeted_evaluation(evaluation_id):
    try:
        evaluation_id = int(evaluation_id)
    except (TypeError, ValueError):
        logger.warning("Targeted evaluation_id=%r is not a valid id", evaluation_id)
        return None
    evaluation = GetAiEvaluationQuery().execute(evaluation_id)
    if evaluation is None:
        logger.warning("Targeted evaluation_id=%s is missing", evaluation_id)
        return None
    if evaluation.status != STATUS_PENDING:
        logger.warning(
            "Targeted evaluation_id=%s is not pending (status=%s)",
            evaluation_id,
            evaluation.status,
        )
        return None
    application = Application.query.filter_by(id=evaluation.application_id).first()
    if application is None:
        logger.warning(
            "Targeted evaluation_id=%s has no application_id=%s",
            evaluation_id,
            evaluation.application_id,
        )
        return None
    if evaluation.snapshot_version != application.snapshot_version:
        logger.warning(
            "Targeted evaluation_id=%s snapshot_version=%s does not match application %s",
            evaluation_id,
            evaluation.snapshot_version,
            application.snapshot_version,
        )
        return None
    if evaluation.snapshot_text != application.submitted_cv_text:
        logger.warning(
            "Targeted evaluation_id=%s snapshot text does not match the application",
            evaluation_id,
        )
        return None
    expected_hash = snapshot_content_hash(application.submitted_cv_text)
    if evaluation.snapshot_content_hash != expected_hash:
        logger.warning(
            "Targeted evaluation_id=%s snapshot hash does not match the application",
            evaluation_id,
        )
        return None
    if bool(evaluation.github_analysis_consent) != bool(application.github_analysis_consent):
        logger.warning(
            "Targeted evaluation_id=%s GitHub consent does not match the application",
            evaluation_id,
        )
        return None
    if (evaluation.github_profile_url or None) != (application.github_profile_url or None):
        logger.warning(
            "Targeted evaluation_id=%s GitHub profile does not match the application",
            evaluation_id,
        )
        return None
    return evaluation.id


if __name__ == "__main__":
    main()
