"""
Reads one Job only when it belongs to the authenticated owner.
"""

from backend.app.extensions import db
from backend.app.models.job import Job
from backend.app.queries.base import Query


class GetOwnedJobQuery(Query):
    def execute(self, owner_user_id, job_id):
        return (
            db.session.query(Job)
            .filter_by(id=job_id, owner_user_id=owner_user_id)
            .first()
        )
