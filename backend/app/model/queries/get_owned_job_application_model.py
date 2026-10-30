"""
Reads one Application only when it belongs to a Job owned by the Recruiter.
"""

from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job
from backend.app.model.entities.user_model import User
from backend.app.model.queries.query_base_model import Query


class GetOwnedJobApplicationQuery(Query):
    def execute(self, owner_user_id, application_id):
        return (
            db.session.query(Application, Job, User)
            .join(Job, Application.job_id == Job.id)
            .join(User, Application.candidate_user_id == User.id)
            .filter(
                Application.id == application_id,
                Job.owner_user_id == owner_user_id,
            )
            .first()
        )
