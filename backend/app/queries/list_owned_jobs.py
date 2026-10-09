"""
Reads Job postings owned by the authenticated recruiter without writing state.
"""

from backend.app.extensions import db
from backend.app.models.job import Job
from backend.app.queries.base import Query


class ListOwnedJobsQuery(Query):
    def execute(self, owner_user_id):
        return (
            db.session.query(Job)
            .filter_by(owner_user_id=owner_user_id)
            .order_by(Job.updated_at.desc(), Job.id.desc())
            .all()
        )
