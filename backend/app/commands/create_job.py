"""
Creates a Job owned by the authenticated recruiter and records JobCreated.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.jobs.job_validation import validate_job_fields
from backend.app.jobs.status import STATUS_OPEN
from backend.app.models.job import Job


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
