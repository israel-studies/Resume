"""
Creates a Job owned by the authenticated recruiter and records JobCreated.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.jobs.job_fields_validation_model import validate_job_fields
from backend.app.model.jobs.job_status_model import STATUS_OPEN
from backend.app.model.entities.job_model import Job


class CreateJobCommand(Command):
    def execute(self, owner_user_id, data):
        fields = validate_job_fields(data)
        now = datetime.now(timezone.utc)
        job = Job(
            owner_user_id=owner_user_id,
            status=STATUS_OPEN,
            created_at=now,
            updated_at=now,
            **fields,
        )
        db.session.add(job)
        db.session.flush()
        append_event(
            event_type="JobCreated",
            aggregate_type="Job",
            aggregate_id=job.id,
            payload={"title": job.title, "owner_user_id": job.owner_user_id},
        )
        db.session.commit()
        return job
