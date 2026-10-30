"""
Reads Applications belonging to the authenticated Candidate, including closed Jobs.
"""

from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job
from backend.app.model.queries.query_base_model import Query


class ListCandidateApplicationsQuery(Query):
    def execute(self, candidate_user_id):
        return (
            db.session.query(Application, Job)
            .join(Job, Application.job_id == Job.id)
            .filter(Application.candidate_user_id == candidate_user_id)
            .order_by(Application.updated_at.desc(), Application.id.desc())
            .all()
        )
