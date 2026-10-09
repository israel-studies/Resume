"""
Reopens an owned Job and records JobReopened.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.jobs.status import STATUS_CLOSED, STATUS_OPEN
from backend.app.queries.get_owned_job import GetOwnedJobQuery


class JobNotFoundError(ValueError):
    pass


class InvalidJobStatusError(ValueError):
    pass


class ReopenJobCommand(Command):
    def execute(self, owner_user_id, job_id):
        job = GetOwnedJobQuery().execute(owner_user_id, job_id)
        if job is None:
            raise JobNotFoundError("job not found")
        if job.status != STATUS_CLOSED:
            raise InvalidJobStatusError("job is already open")

        job.status = STATUS_OPEN
        job.updated_at = datetime.now(timezone.utc)
        append_event(
            event_type="JobReopened",
            aggregate_type="Job",
            aggregate_id=job.id,
            payload={"status": STATUS_OPEN},
        )
        db.session.commit()
        return job
