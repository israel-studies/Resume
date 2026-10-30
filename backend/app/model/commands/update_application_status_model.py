"""
Records the owning Recruiter's final accept or reject decision for a submitted Application.

The row is locked (PostgreSQL FOR UPDATE) and the status write is conditional on
`submitted`, so concurrent requests produce at most one decision and one event.
CV snapshots and AI evaluations are never modified.
"""

from datetime import datetime, timezone

from sqlalchemy import update

from backend.app.model.applications.application_errors_model import (
    ApplicationNotDecidableError,
    ApplicationNotFoundError,
    InvalidApplicationDecisionError,
)
from backend.app.model.applications.application_status_model import (
    DECIDABLE_STATUSES,
    STATUS_ACCEPTED,
    STATUS_REJECTED,
    STATUS_SUBMITTED,
)
from backend.app.model.commands.command_base_model import Command
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job

DECISION_EVENTS = {
    STATUS_ACCEPTED: "ApplicationAccepted",
    STATUS_REJECTED: "ApplicationRejected",
}


def owned_application_for_update(recruiter_user_id, application_id):
    return (
        db.session.query(Application)
        .join(Job, Application.job_id == Job.id)
        .filter(
            Application.id == application_id,
            Job.owner_user_id == recruiter_user_id,
        )
        .with_for_update(of=Application)
        .populate_existing()
    )


class UpdateApplicationStatusCommand(Command):
    def execute(self, recruiter_user_id, application_id, new_status):
        application = owned_application_for_update(recruiter_user_id, application_id).first()
        if application is None:
            db.session.rollback()
            raise ApplicationNotFoundError()
        if not isinstance(new_status, str) or new_status not in DECISION_EVENTS:
            db.session.rollback()
            raise InvalidApplicationDecisionError()
        if application.status not in DECIDABLE_STATUSES:
            db.session.rollback()
            raise ApplicationNotDecidableError()

        previous_status = application.status
        result = db.session.execute(
            update(Application)
            .where(
                Application.id == application.id,
                Application.status == STATUS_SUBMITTED,
            )
            .values(status=new_status, updated_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            db.session.rollback()
            raise ApplicationNotDecidableError()

        append_event(
            event_type=DECISION_EVENTS[new_status],
            aggregate_type="Application",
            aggregate_id=application.id,
            payload={
                "recruiter_user_id": recruiter_user_id,
                "job_id": application.job_id,
                "previous_status": previous_status,
                "status": new_status,
                "snapshot_version": application.snapshot_version,
            },
        )
        db.session.commit()
        return application
