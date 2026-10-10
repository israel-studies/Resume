"""
Reads Applications belonging to the authenticated Candidate, including closed Jobs.
"""

from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.models.job import Job
from backend.app.queries.base import Query


class ListCandidateApplicationsQuery(Query):
    def execute(self, candidate_user_id):
        return (
            db.session.query(Application, Job)
            .join(Job, Application.job_id == Job.id)
            .filter(Application.candidate_user_id == candidate_user_id)
            .order_by(Application.updated_at.desc(), Application.id.desc())
            .all()
        )
