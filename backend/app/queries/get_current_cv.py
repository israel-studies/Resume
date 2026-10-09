"""
Reads the current CV for one Candidate without writing state.
"""

from backend.app.extensions import db
from backend.app.models.cv import CV
from backend.app.queries.base import Query


class GetCurrentCvQuery(Query):
    def execute(self, owner_user_id):
        return db.session.query(CV).filter_by(owner_user_id=owner_user_id).first()
