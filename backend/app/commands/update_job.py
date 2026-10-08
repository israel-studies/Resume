"""
Updates an owned Job's fields and records JobUpdated.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.jobs.job_validation import validate_job_fields
from backend.app.queries.get_owned_job import GetOwnedJobQuery


class JobNotFoundError(ValueError):
    pass


class UpdateJobCommand(Command):
    def execute(self, owner_user_id, job_id, data):
        job = GetOwnedJobQuery().execute(owner_user_id, job_id)
        if job is None:
            raise JobNotFoundError("job not found")

        fields = validate_job_fields(data)
        changed = [
            name
            for name, value in fields.items()
            if getattr(job, name) != value
        ]
        for name, value in fields.items():
            setattr(job, name, value)
        job.updated_at = datetime.now(timezone.utc)

        if changed:
            append_event(
                event_type="JobUpdated",
                aggregate_type="Job",
                aggregate_id=job.id,
                payload={"fields": changed},
            )
        db.session.commit()
        return job
