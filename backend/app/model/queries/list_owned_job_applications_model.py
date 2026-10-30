"""
Reads Applications for one Recruiter-owned Job without writing state.
"""

from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.user_model import User
from backend.app.model.queries.query_base_model import Query


class ListOwnedJobApplicationsQuery(Query):
    def execute(self, job_id):
        return (
            db.session.query(Application, User)
            .join(User, Application.candidate_user_id == User.id)
            .filter(Application.job_id == job_id)
            .order_by(Application.created_at.desc(), Application.id.desc())
            .all()
        )
