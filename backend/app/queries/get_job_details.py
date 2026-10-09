"""
Reads one open Job for Candidate details. Closed or missing Jobs are absent.
"""

from backend.app.extensions import db
from backend.app.jobs.status import STATUS_OPEN
from backend.app.models.job import Job
from backend.app.queries.base import Query


class GetJobDetailsQuery(Query):
    def execute(self, job_id):
        return (
            db.session.query(Job)
            .filter_by(id=job_id, status=STATUS_OPEN)
            .first()
        )
