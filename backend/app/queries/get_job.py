"""
Reads one Job by id without ownership or open-status filters.
"""

from backend.app.extensions import db
from backend.app.models.job import Job
from backend.app.queries.base import Query


class GetJobQuery(Query):
    def execute(self, job_id):
        return db.session.query(Job).filter_by(id=job_id).first()
