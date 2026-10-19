"""
Withdraws an owned submitted Application without deleting its snapshot or row.
"""

from datetime import datetime, timezone

from backend.app.applications.errors import (
    ApplicationNotFoundError,
    ApplicationNotWithdrawableError,
)
from backend.app.applications.status import STATUS_WITHDRAWN, WITHDRAWABLE_STATUSES
from backend.app.commands.base import Command
from backend.app.commands.cancel_ai_evaluation import CancelAiEvaluationCommand
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.queries.get_owned_application import GetOwnedApplicationQuery


class WithdrawApplicationCommand(Command):
    def execute(self, candidate_user_id, application_id):
        application = GetOwnedApplicationQuery().execute(candidate_user_id, application_id)
        if application is None:
            raise ApplicationNotFoundError()
        if application.status not in WITHDRAWABLE_STATUSES:
            raise ApplicationNotWithdrawableError()

        previous_status = application.status
        application.status = STATUS_WITHDRAWN
        application.updated_at = datetime.now(timezone.utc)
        append_event(
            event_type="ApplicationWithdrawn",
            aggregate_type="Application",
            aggregate_id=application.id,
            payload={
                "candidate_user_id": candidate_user_id,
                "job_id": application.job_id,
                "previous_status": previous_status,
            },
        )
        db.session.commit()
        CancelAiEvaluationCommand().execute(application.id)
        return application
