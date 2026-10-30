"""
Updates an owned Job's fields and records JobUpdated.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.jobs.job_fields_validation_model import validate_job_fields
from backend.app.model.queries.get_owned_job_model import GetOwnedJobQuery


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
