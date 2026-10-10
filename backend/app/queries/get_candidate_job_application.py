"""
Reads the authenticated Candidate's Application for one Job without writing state.
"""

from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.queries.base import Query


class GetCandidateJobApplicationQuery(Query):
    def execute(self, candidate_user_id, job_id):
        return (
            db.session.query(Application)
            .filter_by(candidate_user_id=candidate_user_id, job_id=job_id)
            .first()
        )
