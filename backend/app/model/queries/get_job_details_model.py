"""
Reads one open Job for Candidate details. Closed or missing Jobs are absent.
"""

from backend.app.extensions import db
from backend.app.model.jobs.job_status_model import STATUS_OPEN
from backend.app.model.entities.job_model import Job
from backend.app.model.queries.query_base_model import Query


class GetJobDetailsQuery(Query):
    def execute(self, job_id):
        return (
            db.session.query(Job)
            .filter_by(id=job_id, status=STATUS_OPEN)
            .first()
        )
