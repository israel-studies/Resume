"""
Reads one Application only when it belongs to a Job owned by the Recruiter.
"""

from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.models.job import Job
from backend.app.models.user import User
from backend.app.queries.base import Query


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
