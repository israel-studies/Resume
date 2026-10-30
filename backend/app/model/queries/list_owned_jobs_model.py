"""
Reads Job postings owned by the authenticated recruiter without writing state.
"""

from backend.app.extensions import db
from backend.app.model.entities.job_model import Job
from backend.app.model.queries.query_base_model import Query


class ListOwnedJobsQuery(Query):
    def execute(self, owner_user_id):
        return (
            db.session.query(Job)
            .filter_by(owner_user_id=owner_user_id)
            .order_by(Job.updated_at.desc(), Job.id.desc())
            .all()
        )
