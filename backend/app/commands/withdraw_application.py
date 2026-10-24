"""
Withdraws an owned submitted Application without deleting its snapshot or row.

The status write is conditional on the persisted status still being withdrawable,
so a concurrent Recruiter decision cannot be overwritten.
"""

from datetime import datetime, timezone

from sqlalchemy import update

from backend.app.applications.errors import (
    ApplicationNotFoundError,
    ApplicationNotWithdrawableError,
)
from backend.app.applications.status import STATUS_WITHDRAWN, WITHDRAWABLE_STATUSES
from backend.app.commands.base import Command
from backend.app.commands.cancel_ai_evaluation import CancelAiEvaluationCommand
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.queries.get_owned_application import GetOwnedApplicationQuery


class WithdrawApplicationCommand(Command):
    def execute(self, candidate_user_id, application_id):
        application = GetOwnedApplicationQuery().execute(candidate_user_id, application_id)
        if application is None:
            raise ApplicationNotFoundError()
        if application.status not in WITHDRAWABLE_STATUSES:
            raise ApplicationNotWithdrawableError()

        previous_status = application.status
        result = db.session.execute(
            update(Application)
            .where(
                Application.id == application.id,
                Application.candidate_user_id == candidate_user_id,
                Application.status.in_(WITHDRAWABLE_STATUSES),
            )
            .values(status=STATUS_WITHDRAWN, updated_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            db.session.rollback()
            raise ApplicationNotWithdrawableError()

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
