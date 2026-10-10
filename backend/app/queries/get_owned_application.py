"""
Reads one Application only when it belongs to the authenticated Candidate.
"""

from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.queries.base import Query


class GetOwnedApplicationQuery(Query):
    def execute(self, candidate_user_id, application_id):
        return (
            db.session.query(Application)
            .filter_by(id=application_id, candidate_user_id=candidate_user_id)
            .first()
        )
